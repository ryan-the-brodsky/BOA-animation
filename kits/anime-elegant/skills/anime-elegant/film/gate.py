#!/usr/bin/env python3
"""gate.py: no shot leaves the studio that does not pass. The checker writes JSON, and programs hold back what it refuses.

  gate.py SHOT ... | 1 2 (whole scenes) | all [--kind proof]     checks the pieces of film and writes FILM/out/gate/SHOT.json for each; ends with 1 if one is refused
  gate.py film [--kind proof]                                    puts the JSON files together: FILM/out/gate/film.json, with the limits that hold for the whole film
  gate.py hints                                                  what lies near the end of a real range and has no answer yet: FILM/out/gate/hints.json, one place each
  gate.py later SHOT ... | all                                   a question is younger than the answer of a shot: it is put now, from the poses, and nothing is filmed for it. Until then the shot is refused
  gate.py answer SHOT "what was seen"                            somebody has looked at these places of exactly this piece of film, large; filmed anew it is open again
  gate.py eye SHOT "lady left arm" "what was seen"               the same for a part that no question can measure ("seams": for all arms that no program can ask). Whoever drew it does not say this. Then: gate.py later SHOT
  test_film.py                                                   the gate against itself: one planted fault for each question must be refused, one right shot must pass

Who asks: cut.py, before it films (a body in a pose that no person can take is not filmed at all) and while it films (the rulers look over the pen's shoulder); reel.py, which joins only what has passed; hand_over.py. There is no switch to go round it. Whoever thinks a ruler
is wrong repairs the ruler, with a planted fault in its proof. What is MEANT stands with its reason in FILM/meant.json, and stays in the answer under `meant`:
  {"theatre 104": "a duel", "walks 301": "a train leaves the station", "105>106": "the same picture a year later", "faces 207 lady": "he leans over her to shut the window", "seams 104 lady right shoulder": "the curtain behind her has the colour of her sleeve"}
  a question (hands, handform, gestures, faces, cards, seams), the shot, who, and words out of the sentence if only one of several faults is meant.

SHOT.json: {"cut", "kind", "pass", "piece": fingerprint of the film file, "why": [words], "checks": {NAME: {"pass": true, false or null (nothing there to check), "limit", "found": [...]}}}. `found` refuses, `near` lies outside the real frames, but not clearly.
  joints    the posable figure: every joint of every drawn picture of every posed body lies in the range of a person, at most 3 degrees beyond it
  movement  how much of the time a body moves: bodyshare.py of the main plugin over the finished piece (the ruler of the real series), and the exact count of the new drawings that were laid down; the smaller one counts
  necks, neckform, limbs, hands, shoulders      the rulers of real frames (rulers/README.md) on every drawing, while it is painted
  gestures  would.py: would anybody hold an arm like that? Asked of recorded people
  faces     facefree.py: nobody's arm lies across somebody else's mouth, nose or eyes for longer than half a second
  cards     cardfree.py: no name card, title or miniature lies across a face
  portraits neckfit.py: the neck of every portrait begins under the chin, is as wide as real ones and does not point backwards
  coverage  coverage.py: every piece of skin that one sees has been asked, or somebody has looked at it; and every arm and neck that is painted has really been MEASURED by a question that is made for it. Nothing to ask is not passed
  drawn     everything that the table asks for is drawn: no grey stand-in, no brown plate, no state that the drawing does not know
  cut       cutfit.py: the cut into this shot does not jump, and nobody slides as one piece
  handform  handform.py: has anybody such a hand? Every hand over 60 points against the measured hands of finished films: how long, how uneven, how narrow at the end its fingers are, no light on its knuckles
  seams     seamfilm.py: no line across a joint, no step in an outline where two parts meet
MORE holds further questions: a module with check(id, T, used, kind) that answers like these, and a planted fault in test_film.py.
film.json also asks manner.py: is the film as a whole still in this style, in time, print and loud moments? context.py: does every spoken line have a prompt and an answer or a consequence, and is everybody introduced by the time he is meant? And company.py: is somebody who stood here a moment ago gone, or suddenly there, and does left stay left?"""
import hashlib, importlib, json, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kit')); sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
FILM = where.film()
import numpy as np
import look
LIMIT = dict(joint=3., body=.50, theatre=.75, walk=1., stage=.24, walks=.05)      # degrees beyond the range of a person; share of the time in which a body moves: in a shot, in a shot of open theatre, in a shot of walkers; how much of the film may be such theatre, or walking. The film as a whole: manner.py
STANDS = 6                                                              # pictures: a drawing that stays so long can be looked at
ONE = 14                                                                # pictures: one movement is always allowed, however short the shot is (ordinary anime: 12 pictures a movement)
# Where the shares come from: 44 real shots of ordinary talk, 161 s. 76 % of the time lies in shots in which a body moves for at most half of it, 95 % in shots of at most .75. Of 4,000 episodes of ten minutes cut together at random from these shots 95 in 100 stay under .36 (half of them under .31).
# Theatre and walks: meant.json. Walkers and machines cannot stand still: together at most `walks` of the film, 5 % of the time in ordinary anime lies in shots that move for more than .75. A battle must not be refused because it moves more than a talk:
# style.json {"limits": {"6": {"body": .70, "film": .60}}} holds for one scene, measured on real scenes of its kind.
MOST = 14                                                               # so many drawings of a shot are looked at when it has to be drawn again for the rulers
WATCHED = ('joints', 'necks', 'neckform', 'limbs', 'hands', 'shoulders')      # these are asked of every drawing while a shot is filmed
MORE = {}                                                               # {name: module}: further questions
ASKED = ('joints', 'movement', 'necks', 'neckform', 'limbs', 'hands', 'shoulders', 'gestures', 'faces', 'cards', 'portraits', 'coverage', 'drawn', 'cut', 'handform', 'seams', *MORE)      # the questions a shot has to have been asked. In one film 71 shots counted as passed whose answers were older than the last two


def meant(kind, id): import cutfit; return cutfit.meant().get(f'{kind} {id}')


def let_through(id, c):
    """What is meant so refuses nothing."""
    import cutfit; said = lambda w: ' '.join(str(w.get(k, '')) for k in ('what', 'joint', 'kind'))
    for key, why in cutfit.meant().items():
        k, shot, who, *W = (key.split() + ['', ''])[:3] + key.split()[3:]
        for w in [w for w in c[k]['found'] if str(w['who']) == who and all(x in said(w) for x in W)] if shot == str(id) and k in ('hands', 'handform', 'gestures', 'faces', 'cards', 'seams') and c.get(k, {}).get('found') else ():
            c[k]['found'].remove(w); c[k].setdefault('meant', []).append(dict(w, why=why)); c[k]['pass'] = not c[k]['found']
    return c


def folder():
    d = FILM + '/out/gate'; os.makedirs(d + '/parts', exist_ok=True); return d


def mark(path):
    """Fingerprint of a film file."""
    return hashlib.md5(open(path, 'rb').read()).hexdigest()[:12] if os.path.exists(path) else None


def write(path, d):
    json.dump(d, open(path + '.part', 'w'), indent=1); os.replace(path + '.part', path); return d


# ---- the posable figure -------------------------------------------------------------------------------------------------------
HANGS = (('upper arm', ('shoulder', 'elbow', 'wrist')), ('elbow', ('elbow', 'wrist')), ('palm', ('wrist',)), ('hand', ('wrist',)), ('thumb', ('wrist',)), ('thigh', ('hip', 'knee', 'ankle')), ('knee', ('knee', 'ankle')), ('foot', ('ankle',)))      # what moves when this joint moves


def seen(f, rows):
    """The rows of `beyond` of which something is on the picture. The pose file knows every joint and the camera. Whatever is not sure counts as seen."""
    if not rows or not os.path.exists(f): return rows
    d = json.load(open(f)); c = {k: np.array(v, float) if isinstance(v, list) else v for k, v in d['camera'].items()}; keep = []
    def out(q):
        p = np.array(q, float) - c['at']; z = float(p @ c['fwd'])
        if z <= .05: return True
        x, y = c['W'] / 2 + c['f'] * float(p @ c['right']) / z, c['H'] / 2 - c['f'] * float(p @ c['up']) / z; return x < -look.MARGIN or x > c['W'] + look.MARGIN or y < -look.MARGIN or y > c['H'] + look.MARGIN
    for r in rows:
        who, pic, side, motion = r[:4]; side = side or motion.split(' ', 1)[0]; b = d['drawings'][min(d['drawings'], key=lambda k: abs(float(k) - float(pic)))]['people'].get(who); part = next((p for w, p in HANGS if w in motion), None)
        if b is None or part is None or side not in ('left', 'right'): keep.append(r); continue
        Q = [b['J'].get(f'{side} {j}') for j in part]; h = (b.get('hands') or {}).get(f'{side} hand')
        if 'wrist' in part and h: Q.append([w + a * h['length'] for w, a in zip(h['wrist'], h['fingers'])])
        if any(q is None for q in Q) or not all(out(q) for q in Q): keep.append(r)
    return keep


def joints(used):
    """used: body.USED, what the pose program said about every shot that was asked for. The worst picture of every joint, and in how many it is beyond."""
    worst, n = {}, 0
    for f, u in used.items():
        n += len(u['pictures'])
        for who, pic, side, motion, deg, limit, over in seen(f, [r for r in u.get('beyond') or () if r[6] > LIMIT['joint']]):
            k = (who, f'{side} {motion}'.strip()); w = worst.setdefault(k, dict(who=who, joint=k[1], picture=pic, degrees=round(deg, 1), limit=round(limit, 1), beyond=round(over, 1), pictures=0)); w['pictures'] += 1
            if over > w['beyond']: w.update(picture=pic, degrees=round(deg, 1), limit=round(limit, 1), beyond=round(over, 1))
    L = sorted(worst.values(), key=lambda w: -w['beyond']); return {'pass': (not L) if n else None, 'limit': LIMIT['joint'], 'asked': n, 'found': L}


# ---- the time sheet -----------------------------------------------------------------------------------------------------------
def sheets(laid):
    """laid: T.laid, the posed shots of this shot -> (pictures with a new drawing of a body, counted from 0; is everybody who moves on a sheet)"""
    at, seen, whole = set(), False, True
    for SHOTS, shot in laid:
        seen = True
        for p in SHOTS[shot]['people']: m = p.get('moves'); m = m() if callable(m) else m; whole &= not m or hasattr(m, 'times'); at |= {int(t) - 1 for t in getattr(m, 'times', ()) if t > 1}
    return (sorted(at) if seen else None), whole


FACES = {'mouth', 'open', 'look', 'brow', 'blush', 'wet', 'joy', 'glint', 'shut', 'wide', 'small', 'key', 'flash', 'near', 'focus', 'size'}      # states of a drawing that are no body: what a face does, a light, and how near the camera is


def layers(T):
    """The pictures (from 0) on which the film machine lays down a new drawing of a body in a layer that is not on a time sheet: exact, because it asks the layers themselves."""
    import cut as M; at = set()
    for L in T.layers:
        if L['kind'] != 'figure' or 'pic' in L['state']: continue
        was = None
        for t in range(L['start'], min(L['end'], T.n)):
            q = L['start'] + (t - L['start']) // L['hold'] * L['hold']; k = lambda k: k[:-6] if k.endswith('_mouth') else k
            now = (tuple((a, str(M._v(v, q))) for a, v in sorted(L['state'].items()) if a not in FACES and not a.endswith('_mouth')), tuple(round(float(x)) for x in M._v(L.get('move', (0, 0)), t)))
            if was is not None and now != was: at.add(t)
            was = now
    return at


def moments(T, most=8, way=True):
    """The pictures at which a shot is worth a look: near its beginning, its middle and its end, for the camera may have moved; and one in every stretch in which nobody comes, goes or is drawn anew, the longest first. A tenth, the middle and nine tenths alone had missed a hand that was in the picture for one second.
    Whoever is there at any time has a picture, however many stretches are longer. Drawings on the way from one pose to the next follow each other quickly: of them one picture for each second. way=False leaves them out: what is measured against drawings that stand would find a hand strange that turns towards us for two pictures."""
    n = T.n; at = {T.later(t) for t in sheets(T.laid)[0] or ()} | layers(T) | {q for L in T.layers for q in (L['start'], L['end'])}; at = sorted({0, *(t for t in at if 0 < t < n)}); S, W = [], []
    for a, b in zip(at, at[1:] + [n]):
        if b - a >= STANDS: S.append((a, b))
        elif W and W[-1][1] == a and b - W[-1][0] <= 24: W[-1] = (W[-1][0], b)
        else: W.append((a, b))
    S = sorted(S + (W if way or not S else []), key=lambda s: s[0] - s[1]); must = [s for L in T.layers if (s := next((s for s in S if s[0] < L['end'] and s[1] > L['start']), None))]
    return sorted({*(p for p in (n // 16, (n - 1) // 2, n - 1 - n // 16) if any(a <= p < b for a, b in S)), *((a + b - 1) // 2 for a, b in list(dict.fromkeys(must + S))[:max(most, len(set(must)))])})


def limit(id, n):
    """How much of its time a body may move in this shot."""
    import cut as M
    return min(1., max(LIMIT['walk' if meant('walks', id) else 'theatre' if meant('theatre', id) else 'body'], (M.STYLE.get('limits', {}).get(str(id)[0]) or {}).get('body', 0), ONE / n))


def movement(id, path, at, T, whole=True):
    """Two counts. film: the ruler of the real series over the finished piece; it cannot tell a body from rays, a change of light or a zoom. drawn: every new drawing of a body that was laid down, exactly. What is seen and comes from a body is the smaller of the two; when somebody moves who is not on a time sheet the second count is not complete, and the film decides alone."""
    B = where.general('stylekit/bodyshare'); n = T.n; s = B.piece(path) if os.path.exists(path) else None; at = sorted(set(at or ()) | layers(T)); plan = float(B.moves(at, n)[1].mean()); most = round(limit(id, n), 3); v = (min(plan, s['body']) if whole else s['body']) if s else plan; ok = round(v, 2) <= round(most, 2)           # the limit has two decimals
    return {'pass': ok, 'limit': most, 'body': round(v, 3), 'film': None if s is None else round(s['body'], 3), 'nothing': None if s is None else round(s['nothing'], 3), 'a_second': None if s is None else round(s['a_second'], 1), 'drawn': round(plan, 3) if whole else None, 'theatre': meant('theatre', id), 'walk': meant('walks', id), 'piece': s, 'found': [] if ok else [dict(body=round(v, 3), limit=most)]}


# ---- the rulers of real frames, on small drawings of the shot -----------------------------------------------------------------
def looked(T, at):
    """Every drawing that stands in this shot, at most MOST of them, the long ones first. Pictures counted from 0."""
    n = T.n
    if at is None: return list(range(min(1, n - 1), n, 12))
    a = sorted({0, *[t for t in at if 0 <= t < n]}); stand = {t: b - t for t, b in zip(a, a[1:] + [n])}; return sorted(sorted(a, key=lambda t: -stand[t])[:MOST])


class Eyes(look.Eyes):
    """The rulers look over the shoulder of whoever draws: every bare neck, every arm and every hand is noted while it is painted, and measured. with Eyes(camera) as E: draw picture p; E.look(p). It also writes down where on the picture every arm lies."""
    def __init__(s, cam, watch=True): super().__init__(); s.cam, s.arms, s.seams, s.p, s.watch = cam, [], None, 0, watch; look.BROAD.update(__import__('cut').STYLE.get('broad', {}))

    def __enter__(s):
        super().__enter__()
        if s.watch: import seamfilm; s.seams = seamfilm.Watch(s.cam); s.seams.on()                                       # every pose that stands, while it is painted
        return s

    def __exit__(s, *a): super().__exit__(*a); s.seams and s.seams.off()

    def picture(s, b, D):
        z, x, y, r = s.cam.cam(s.p); m = s.cam.matrix(z, x, y, r, 1.); return [(q.x() / s.cam.s, q.y() / s.cam.s) for q in (m.mapXY(*p) for p in super(Eyes, s).picture(b, D))]

    @property
    def zoom(s): return s.cam.cam(s.p)[0]

    def say(s, k, key, words, allowed, v=None):
        w = s.F[k].setdefault(key, dict(who=key[0], what=words, real=allowed, picture=s.p + 1, pictures=0, clear=False)); w['pictures'] += 1; far = look.clear(v, allowed)
        if far and not w['clear']: w.update(what=words, picture=s.p + 1, clear=True)

    def look(s, p):
        """Everything that was drawn since the last look belongs to picture p (counted from 0)."""
        s.p = p; done = set()
        for d in s.body.LIMBS:
            b, side = d['b'], d['side']; k = (d['who'], side)
            if k not in done: done.add(k); s.arms.append(dict(picture=p + 1, who=d['who'], side=side, what=d['what'], pose=float(b.pic or 0), at=[[round(x), round(y)] for x, y in s.picture(b, [b.J[side + e] for e in (' shoulder', ' elbow', ' wrist')])]))
        super().look()


def rulers(T, pics):
    """For a piece that was filmed without them: the drawings once more, as small as a stamp."""
    import cut as M; C = M.Camera(T, 1 / 8)
    with Eyes(C, watch=False) as E:
        for p in pics: C.shot(p); E.look(p)
        return E.result()


def seams(id, piece):
    """seamfilm.py leaves FILM/out/gate/parts/SHOT-seams.json while a shot is filmed. No file, or one that is older than the piece of film: nobody has looked."""
    f = f'{folder()}/parts/{id}-seams.json'; d = json.load(open(f)) if os.path.exists(f) and not (piece and os.path.exists(piece) and os.path.getmtime(f) < os.path.getmtime(piece) - 5) else {'pass': None, 'missing': 'NOT CHECKED: film it again', 'found': []}
    return {k: d[k] for k in ('pass', 'missing', 'limit', 'found', 'near', 'asked', 'how', 'nobody') if k in d}


# ---- one shot -----------------------------------------------------------------------------------------------------------------
OPEN = 'not looked at yet: '                                                                                              # a piece of skin that nobody has asked or seen: no fault is known, and it does not pass


def only_open(why): return bool(why) and all(w.startswith((OPEN, 'seams NOT CHECKED', 'filmed again', 'was never asked')) for w in why)


def words(checks):
    """Why it is refused, in words for people, the worst of each kind first."""
    W = []
    for k, c in checks.items():
        if k == 'seams' and c.get('missing'): W.append('seams ' + c['missing'])
        if c['pass'] is not False: continue
        for f in c['found'][:3]:
            if k == 'joints': W.append(f"{f['who'].capitalize()}, {f['joint']}: {f['degrees']:.0f} degrees, a person can {f['limit']:.0f} (picture {f['picture']:.0f})")
            elif k == 'movement': W.append(f"a body moves for {100 * f['body']:.0f} % of the time, at most {100 * f['limit']:.0f} %")
            elif k == 'coverage': W.append(f"{OPEN}{f['who']}, {f['what']} (picture {f['picture']})")
            elif k == 'seams': W.append(f"{str(f.get('who', '')).capitalize()}, {f.get('joint', '')}: a seam shows (picture {f.get('picture', 0)})")
            else: W.append(f"{f['who'].capitalize()}, {f['what']}" + (f"; real frames {f['real']}" if f['real'] else '') + f" (picture {f['picture']})")
    return W


def before(id, kind):
    """Called by cut.py when the first picture has been drawn: by then the pose program has worked out every pose of the shot. A shot with a joint beyond the range of a person is not filmed."""
    import body; j = joints(body.USED)
    if j['pass'] is not False: return None
    c = dict(joints=j); return write(f'{folder()}/{id}.json', {'cut': id, 'kind': kind, 'pass': False, 'piece': None, 'why': words(c), 'checks': c})


def stricter(c, old, piece):
    """Asked without filming, the gate sees only the poses that stand. What it refused while this same piece was filmed stays refused, and what it could ask then stays asked: a milder answer never takes the place of a stricter one. (An elbow broken by 36 degrees in a drawing on the way was refused, and "passed" after somebody had asked again.)"""
    if not old or not piece or old.get('piece') != piece or not old.get('filmed'): return c
    for k in WATCHED:
        o, n = old['checks'].get(k) or {}, c.get(k) or {}
        if o.get('pass') is False or n.get('pass') is None and o.get('pass') is not None: c[k] = o
    return c


def drawn(id, path, eyes=None):
    """Is everything in the picture that the table asks for? cut.py goes on when a drawing is missing or breaks (a grey figure, a brown plate) and when a drawing does not know a state; that is right for a draft and must never be in a film."""
    import cut as M; f = path[:-4] + '.json'; miss = sorted(M.MISSING) if eyes is not None else (json.load(open(f)).get('missing') or []) if os.path.exists(f) else []
    return {'pass': not miss, 'asked': 1, 'found': [dict(who='this shot', what=f'a stand-in is in the picture, or a state that the drawing does not know: {m[:70]}', picture=1, pictures=1, real='') for m in miss], 'near': []}


MUST = {'neck': ('necks',), 'left arm': ('limbs',), 'right arm': ('limbs',)}      # who has to have measured this part of a posed body. A hand: `hands`, or it is inked from its own joints


def unmeasured(id, c, T, eyes):
    """Nothing to ask is an answer only where nothing is. A question that runs and finds nobody by name has passed whole films. So whatever is painted and on the picture is held against the names of those whom the questions have really measured: skin out of coverage.py, sleeves out of the notes of the pen.
    What nobody has measured is open, with the reason, until it is drawn so that it can be measured, or somebody who did not draw it has looked at it large (gate.py eye, or the checkers of the line)."""
    import coverage as V; seen, arms, whole = V.looked(id), on_picture(id, eyes, True), on_picture(id, eyes)
    of = {k: {tuple(x) for x in c[k].get('of', ())} for k in ('necks', 'limbs', 'hands')}; of['hands'] |= {tuple(x) for x in c['hands'].get('built', ())}; dumb = {(k, w['who'], w['side']): w['what'].split(look.NOBODY)[-1] for k in (*of, 'gestures', 'handform') for w in c[k]['near'] if w.get('blind')}; F = []
    no = lambda who, part, what, p=1: F.append(dict(who=who, part=part, what=what, real='', picture=p, state='unmeasured', drawing='a posed body', box=None))
    want = {(who, part): p for who, part, by, p in c['coverage'].get('pieces', ()) if by == 'the posed body'}; want.update({(who, side + ' arm'): 1 for who, side in arms if (who, side + ' arm') not in want})
    for (who, part), p in sorted(want.items()):
        side = part.split()[0] if ' ' in part else ''; k = 'hands' if 'hand' in part else (MUST.get(part) or (None,))[0]
        if k and (who, side) not in of[k] and f'{who} {part}' not in seen: no(who, part, f"{part}: painted, and no question has measured it" + (f': {w}' if (w := dumb.get((k, who, side))) else ''), p)
    asked = {tuple(x) for k in ('of', 'straight') for x in c['gestures'].get(k, ())}                                    # would anybody hold an arm like that? Elbow and wrist are on the picture, so it has to be asked
    for who, side in sorted(whole - asked):
        if f'{who} {side} arm' not in seen and not any(f['who'] == who and f['part'] == f'{side} arm' for f in F): no(who, f'{side} arm', f"{side} arm: nobody can say whether a person holds it like that{': ' + w if (w := dumb.get(('gestures', who, side))) else ''}")
    form = {tuple(x) for k in ('of', 'small') for x in c['handform'].get(k, ())}                                       # has anybody such a hand? Of a small one nobody sees the fingers
    for (who, part), p in sorted(want.items()):
        if part.endswith('hand') and (who, part.split()[0]) not in form and f'{who} {part}' not in seen and not any(f['who'] == who and f['part'] == part for f in F): no(who, part, f"{part}: painted, and nobody has measured whether it is a hand{': ' + w if (w := dumb.get(('handform', who, part.split()[0]))) else ''}", p)
    import cardfree; faces = sorted({who for who, part, *_ in c['coverage'].get('pieces', ()) if part == 'face'} | {f['who'] for f in c['coverage']['near'] if f.get('part') == 'face'})
    if any(cardfree.is_sheet(L) for L in T.layers) and not c['cards']['asked'] and faces: no(faces[0], 'face', 'a card or a title lies on the picture, and nobody could ask whether it covers this face')
    old = [f for f in c['coverage']['found'] if f.get('state') != 'unmeasured']; c['coverage']['found'] = old + F; c['coverage']['pass'] = False if old or F else True if c['coverage']['asked'] or want else None; return c


def on_picture(id, eyes=None, half=False):
    """{(who, side)} of the arms that were painted while this shot was filmed, and of which elbow and wrist are on the picture; half: the upper or the lower half"""
    f = f'{folder()}/parts/{id}-arms.json'; R = eyes.arms if eyes is not None else json.load(open(f))['arms'] if os.path.exists(f) else []; on = lambda P: all(0 < x < 1920 and 0 < y < 1080 for x, y in P); return {(r['who'], r['side']) for r in R if on(r['at'][1:]) or half and on(r['at'][:2])}


def asks(id, T, path, eyes=None):
    """The questions that need the poses and the table, not the pen: {name: function}"""
    import body, would, facefree, cardfree, neckfit, coverage, cutfit, handform; arms = on_picture(id, eyes)
    return dict(gestures=lambda: would.check(id, body.USED, arms), faces=lambda: facefree.check(id, body.USED, T.n), cards=lambda: cardfree.check(T, body.USED), portraits=lambda: neckfit.check(T), coverage=lambda: coverage.check(id), cut=lambda: cutfit.check(id), handform=lambda: handform.check(id), **{k: (lambda m: lambda: importlib.import_module(m).check(id, T, body.USED, path))(m) for k, m in MORE.items()})


def check(id, kind='proof', eyes=None):
    """All checks of one shot; the file it writes is what reel.py reads. eyes: what the rulers saw while it was filmed."""
    import cut as M, body, company
    path = f'{M.OUT}/{"cuts" if kind == "make" else kind}/{id}.mp4'; there = drawn(id, path, eyes); eyes or body.USED.clear(); T = M.table(id); at, whole = sheets(T.laid); at = at and sorted({T.later(t) for t in at}); whole &= bool(T.laid) or not any('pic' in L['state'] for L in T.layers if L['kind'] == 'figure')
    if eyes and eyes.seams: eyes.seams.write(id)
    c = eyes.result() if eyes else rulers(T, looked(T, at)); c = dict(joints=joints(body.USED), movement=movement(id, path, at, T, whole), **c, **{k: f() for k, f in asks(id, T, path, eyes).items()}, drawn=there, seams=seams(id, path)); c = unmeasured(id, let_through(id, {k: c[k] for k in ASKED}), T, eyes)
    g = f'{folder()}/{id}.json'; was = json.load(open(g)) if eyes is None and os.path.exists(g) else None; c = stricter(c, was, mark(path))
    if eyes is not None: write(f'{folder()}/parts/{id}-arms.json', dict(cut=id, kind=kind, piece=mark(path), arms=eyes.arms))
    ok = all(v['pass'] is not False for v in c.values()) and not c['seams'].get('missing') and os.path.exists(path); W = words(c) + ([] if os.path.exists(path) else ['not filmed yet'])
    d = write(g, {'cut': id, 'kind': kind, 'pass': ok, 'piece': mark(path), 'filmed': eyes is not None or bool(was and was.get('filmed') and was.get('piece') == mark(path)), 'why': W, 'open': [k for k, v in c.items() if v.get('missing')], 'checks': c}); company.fresh(id, path); return d      # who stands where in this shot, for the question about its neighbours


def later(id, kind='proof'):
    """The questions that are younger than the answer of this shot. They need the poses only: three pictures as small as a stamp work out which of them it uses. Which arms were painted, the eyes have noted while it was filmed."""
    import cut as M, body
    f = f'{folder()}/{id}.json'; d = json.load(open(f)); path = f'{M.OUT}/{"cuts" if kind == "make" else kind}/{id}.mp4'; new = set(ASKED) - set(d['checks'])
    if not new and d['pass']: return d
    assert d['piece'] == mark(path) and not new & set(WATCHED), f'{id}: filmed again, or never asked at all: gate.py {id}'
    T = M.table(id); body.USED.clear(); C = M.Camera(T, 1 / 16); [C.shot(k) for k in sorted({0, T.n // 2, T.n - 1})]; Q = asks(id, T, path); c = dict(d['checks'], drawn=drawn(id, path), seams=seams(id, path))
    c.update({k: q() for k, q in Q.items() if not new or k in new}); c = unmeasured(id, let_through(id, {k: c[k] for k in ASKED}), T, None); return write(f, dict(d, checks=c, why=words(c), **{'pass': all(v['pass'] is not False for v in c.values()) and not c['seams'].get('missing')}))      # a question that has an answer is not asked again; if all have one and the shot is refused, all are


def hints(kind='proof'):
    """Every place that lies near the end of a real range, in shots that pass, and that nobody has answered for this piece of film."""
    import cut as M; H = []
    for id in M.ORDER:
        f, a = f'{folder()}/{id}.json', f'{folder()}/parts/{id}-answer.json'; d = json.load(open(f)) if os.path.exists(f) else None
        if not d or not d['pass'] or os.path.exists(a) and json.load(open(a))['piece'] == d['piece']: continue
        H += [dict(cut=id, check=k, who=w['who'], what=w.get('what') or f"{w.get('joint')}: {w.get('kind')} {w.get('cm')} cm", real=w.get('real', ''), picture=w['picture']) for k, c in d['checks'].items() for w in c.get('near') or ()]
    write(f'{folder()}/hints.json', H); return H


def answer(id, said, kind='proof'):
    f = f'{folder()}/{id}.json'; d = json.load(open(f)); assert d['pass'] and len(said) > 12, 'a refused shot has no answer, and an answer is a sentence'; return write(f'{folder()}/parts/{id}-answer.json', dict(cut=id, piece=d['piece'], said=said, on=time.strftime('%Y-%m-%d %H:%M')))


def eye(id, what, said):
    """Somebody who did not draw it has looked at it, large, and says what is to be seen: "lady left arm", or "seams" for the arms that no program can ask. It holds for this drawing and no other. -> FILM/looked.json, where the checkers of the line write, too"""
    import coverage as V, seamfilm; assert len(said.split()) > 2, 'say in a few words what was seen'
    if what == 'seams': return seamfilm.eye(id, said)
    f = FILM + '/looked.json'; L = json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {}; L.setdefault(id, {})[what] = [V.stamp(id), said, time.strftime('%Y-%m-%d %H:%M')]; return write(f, L)


def unasked(d): return [k for k in ASKED if k not in d['checks']]


def released(id, kind='proof'):
    """(True, []) or (False, why): has exactly this piece of film passed?"""
    import cut as M
    f = f'{folder()}/{id}.json'; path = f'{M.OUT}/{"cuts" if kind == "make" else kind}/{id}.mp4'
    if not os.path.exists(f): return False, ['has not been before the gate']
    d = json.load(open(f))
    if not d['pass']: return False, d['why'] or ['refused']
    if d['kind'] != kind or d['piece'] != mark(path): return False, ['filmed again since it was checked']
    young = unasked(d)
    if young: return False, ['was never asked: ' + ', '.join(young)]
    if kind == 'make' and d.get('open'): return False, ['nobody has checked: ' + ', '.join(d['open'])]
    return True, []


# ---- the whole film -----------------------------------------------------------------------------------------------------------
def film(kind='proof'):
    """film.json: which shots pass, and what holds for the film as a whole."""
    import cut as M, context, company, manner
    S, stage, walks, n = {}, 0, 0, 0
    for id in M.ORDER:
        ok, why = released(id, kind); S[id] = {'pass': ok, 'why': why}; k = M.CUTS[id]['n']; n += k; stage += k * bool(meant('theatre', id)); walks += k * bool(meant('walks', id))
    A = manner.check(kind); W = list(A['found'])                                                                          # is it still this style?
    if stage / max(1, n) > LIMIT['stage']: W.append(f'{100 * stage / n:.0f} % of the film is open theatre, at most {100 * LIMIT["stage"]:.0f} %')
    if walks / max(1, n) > LIMIT['walks']: W.append(f'{100 * walks / n:.0f} % of the film are walkers and machines, at most {100 * LIMIT["walks"]:.0f} %')
    import cutfit
    for id in M.ORDER:                                                                                                    # the cut INTO a shot is another one as soon as the shot before it has changed
        r = cutfit.check(id); W += [f"{id}: {f['what']}" for f in r['found']] if S[id]['pass'] else []
    K = context.check(); W += [f"{f['id']} {f['what']}: {f['words']}" for f in K['found']]      # every spoken line has a prompt and a consequence, and nobody is meant whom we do not know
    if K['pass'] is None: W.append('nobody has checked the lines: ' + K['missing'])
    N = company.film(kind); W += [company.words(f) for f in N['found']] + [company.side_words(f) for f in N['sides']['found']]                                     # whoever stood here a moment ago is still here
    H = hints(kind)
    if H and kind == 'make': W.append(f'{len(H)} hints without an answer (gate.py hints)')
    no = [i for i, d in S.items() if not d['pass']]; return write(f'{folder()}/film.json', {'kind': kind, 'hints': len(H), 'pass': not no and not W, 'why': W, 'refused': no, 'body': A['body'], 'measured': A['measured'], 'style': {k: A[k] for k in ('pass', 'asked', 'look')}, 'theatre': round(stage / max(1, n), 3), 'walks': round(walks / max(1, n), 3), 'context': K['pass'], 'sides': {'pass': N['sides']['pass'], 'asked': N['sides']['asked'], 'excused': len(N['sides']['excused'])}, 'company': {'pass': N['pass'], 'asked': N['asked'], 'excused': len(N['excused']), 'not asked': len(N['not asked'])}, 'limit': LIMIT, 'cuts': S})


def main():
    A = sys.argv[1:]
    if not A: print(__doc__); return 0
    import cut as M; M.load(); kind = A[A.index('--kind') + 1] if '--kind' in A else 'proof'; A = [a for i, a in enumerate(A) if a != '--kind' and (i == 0 or A[i - 1] != '--kind')]
    if A[0] == 'answer': print(answer(A[1], ' '.join(A[2:]))); return 0
    if A[0] == 'eye': eye(*A[1:4]); print(f'{A[1]}: {A[2]} is written down as seen. gate.py later {A[1]}'); return 0
    if A[0] == 'hints': H = hints(); [print(f"{h['cut']} picture {h['picture']}: {h['who']} {h['what']} (real {h['real']})") for h in H]; print(len(H), 'hints without an answer'); return 0
    if A[0] == 'film':
        d = film(kind); no = d['refused']; print(f"{len(d['cuts']) - len(no)} of {len(d['cuts'])} shots pass | a body moves {100 * d['body']:.0f} % of the time ({100 * d['measured']:.0f} % of the film measured) | open theatre {100 * d['theatre']:.0f} % | {d['hints']} hints without an answer"); [print('  LOOK', w) for w in d['why']]; [print('  look', w) for w in d['style']['look']]; [print(f'  {i}', '; '.join(d['cuts'][i]['why'][:3])) for i in no]; return 0 if d['pass'] else 1
    bad, young = 0, A[0] == 'later'; ids = [i for a in A[young:] for i in ([a] if a in M.ORDER else M.ORDER if a == 'all' else [x for x in M.ORDER if x[0] == a])]
    where.general('wait_turn').here('a place to look')
    for id in ids:
        t0 = time.time(); d = later(id, kind) if young else check(id, kind); m = d['checks']['movement']; bad += not d['pass']; print(f"{id} {'passes ' if d['pass'] else 'REFUSED'} body {100 * m['body']:3.0f} %  {'; '.join(d['why'][:4])}  ({time.time() - t0:.0f} s)", flush=True)
    return 1 if bad else 0


if __name__ == '__main__': import gate; sys.exit(gate.main())
