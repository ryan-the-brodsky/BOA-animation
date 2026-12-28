#!/usr/bin/env python3
"""facelight.py: is every face lit as far as the ear? A hard edge of shadow that runs from the temple down to the jaw, before the ear, makes a mask of a face. Real frames of this style keep that light for a villain who is staged.
The client had refused it three times. Twice it had been taken out of the programs that draw heads, and came back: from a lamp, that had a way of its own, and from every drawing that lights its own head. So the question goes to the finished picture, whoever drew it and in whatever light. A decision about how things LOOK is asked of the picture, not of the program.

  facelight.py ID ... | all           every head of these shots with its number
  facelight.py sheet OUT.jpg ID ...   every head, upright, as it was filmed, with a frame round the place that is asked
  check(id, ...)                      the gate's question `facelight`
  facelight.py proof                  the heads of this kit from three sides in every light, and light painted on them: the mask is refused

upright.py finds the heads and says which points of them are skin; the light comes out of the piece of film. Two places are compared, only their skin: the cheek under the near eye, and the strip between the outer corner of that eye and the ear, from the height of the eyes to under the nose.
Its number: how much of the height of this strip is darker than the cheek in one piece. A hat darkens it from above, hair before the ear from below, and light lies between them: neither is a mask. A face that lies in the shade as a whole is dark in both places and passes.
Meant so? In the table, with its reason in a few words: C.figure('villain', '34', ..., stark='he threatens them all, alone before the fire'), for posed people villain_stark= or dict(villain=dict(stark=...)). Then the face is also drawn like that (kit/parts.py, STARK). Or FILM/meant.json: {"facelight 104 villain": "..."}."""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kit')); sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
FILM = where.film()
import cv2, numpy as np
import labels as L, upright as U
PX = U.PX
CHEEK = (.03, .40), (.10, .50)                                    # to the side and downwards from the middle of the eyes, in E (upright.py)
STRIP = {'34': (.46, .68), 'side': (.45, .76), 'front': (.36, .56)}      # from the corner of the eye to the ear; in most heads hair ends it earlier. Only its rear half is asked. The hollow of an ear is dark by nature: from the front it begins at .57
HIGH = {'34': (-.08, .44), 'side': (-.08, .44), 'front': (.20, .66)}     # from the height of the eyes to under the nose. Farther down the shadow of the jaw begins, and that one is right. From the front there is hardly any cheek beside the eye: there it is asked below it, down to the mouth
DARK, MOST = .87, .64                                             # a plane of shadow has at most so much of the brightness of the cheek; and so much of the height may be dark in one piece. Three masks that a client had refused have 1.00, six heads that he accepted up to .53; the villains of this kit .75 to 1.00, its other heads up to .20
RULER = U.RULER + 0                                               # goes up with the finder of the heads, and by itself whenever this file refuses more than before (gate.py)


def strip(names, grey, view, side=1):
    """How much of the height between eye and ear lies in shadow, in one piece. names and grey: one upright head. side: 1 the nearer half of the face, -1 the other one (from the front both are asked). None: too little skin to be asked"""
    skin = cv2.erode((names == L.N['skin']).astype(np.uint8), np.ones((3, 3), np.uint8), iterations=3) > 0; X, Y = U.MIDDLE; col = lambda e: int(round(X + side * e * PX)); row = lambda e: int(round(Y + e * PX))      # a finger's breadth inside its edge: lines and soft edges are dark by nature
    box = slice(row(CHEEK[1][0]), row(CHEEK[1][1])), slice(*sorted((col(CHEEK[0][0]), col(CHEEK[0][1])))); cheek = grey[box][skin[box]]
    if len(cheek) < 60: return None
    lit = float(np.percentile(cheek, 70)); a, b = STRIP[view]; dark = []; at = np.array([col(e) for e in np.arange(.30, b, 1 / PX)])
    for y in range(row(HIGH[view][0]), row(HIGH[view][1])):
        on = np.flatnonzero(skin[y, at])
        if not len(on): dark.append(None); continue
        far = on[np.flatnonzero(np.diff(on) > .07 * PX)[:1]]; end = .30 + int(far[0] if len(far) and far[0] > (a - .30) * PX else on[-1]) / PX - .03      # the skin ends at a curl, at the hair, at the ear
        if end - a < .08: dark.append(None); continue
        q = grey[y, [col(e) for e in np.arange(a + .5 * (end - a), end, 1 / PX)]]; dark.append(bool((q < DARK * lit).mean() > .45))
    asked = [d for d in dark if d is not None]
    if len(asked) < .5 * len(dark): return None
    best = run = gap = 0
    for d in asked:                                               # two rows of light in between do not end a shadow
        run, gap = (run + gap + 1, 0) if d else (run, gap + 1) if run and gap < 2 else (0, 0); best = max(best, run)
    return best / len(asked)


def of_head(names, grey, view):
    S = [strip(names, grey, view, s) for s in ((1, -1) if view == 'front' else (1,))]; S = [s for s in S if s is not None]; return max(S) if S else None


def reason(w): return w if isinstance(w, str) and len(w.split()) > 3 else None


def seen(id, path):
    """(noted head, its light) for every head of a shot, out of the piece of film"""
    noted = U.of(id); film = cv2.VideoCapture(path); now = None; out = []
    for h in noted['heads']:
        if now is None or now[0] != h['picture']:
            film.set(cv2.CAP_PROP_POS_FRAMES, h['picture']); ok, im = film.read()
            if not ok: raise OSError(f"picture {h['picture'] + 1} of {os.path.basename(path)} cannot be read")
            now = h['picture'], im
        im = U.back(h).cut(now[1], im.shape[1] / 1920, cv2.INTER_LINEAR); out.append((h, im, of_head(h['names'], cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32), h['view'])))
    return noted, out


def check(id, T=None, used=None, path=None, eyes=None):
    """The gate's question. An error is a refusal and never silence"""
    try: noted, H = seen(id, path or f'{FILM}/out/proof/{id}.mp4')
    except Exception as e: return {'pass': False, 'limit': MOST, 'asked': 0, 'found': [U.nobody(f'nobody could look at the light on the faces ({type(e).__name__}: {str(e)[:120]})')], 'near': []}
    worst, meant, asked, unread = {}, {}, 0, {w: [p + 1, y] for w, (p, y) in noted['unread'].items()}; every = {}
    for h, _, v in H:
        if v is None: unread.setdefault(h['who'], [h['picture'] + 1, 'too little skin between its eye and its ear']); continue
        asked += 1; every[h['who']] = max(every.get(h['who'], 0), round(v, 2))
        if v <= MOST: continue
        d = dict(who=h['who'], what=f"the face is a mask: an edge of shadow runs down before the ear over {100 * v:.0f} % of the height from the eyes to the nose, at most {100 * MOST:.0f}. Light goes as far as the ear, the jaw is a drawn line. The head at {h['x']:.0f}, {h['y']:.0f}", real='', picture=h['picture'] + 1, pictures=0, share=round(v, 2)); B = meant if reason(h['stark']) else worst
        if h['stark']: d['why'] = h['stark']
        q = B.setdefault(h['who'], d); n = q['pictures'] + 1; B[h['who']] = dict(d if d['share'] > q['share'] else q, pictures=n)
    F = [dict(f, what=f"{f['what']}. `stark` wants a reason, in a few words: why may this face look like a mask?") if f.get('why') else f for f in worst.values()]
    return {'pass': (not F) if asked else None, 'limit': MOST, 'asked': asked, 'of': sorted(every), 'light': every, 'unread': {w: v for w, v in unread.items() if w not in every}, 'small': noted['small'], 'found': F, 'near': [], **({'meant': list(meant.values())} if meant else {})}


def sheet(out, I):
    C = []
    for id in I:
        for h, im, v in seen(id, f'{FILM}/out/proof/{id}.mp4')[1]:
            for s in (1, -1)[:1 + (h['view'] == 'front')]: (x, x2), (y, y2) = (sorted(int(U.MIDDLE[0] + s * e * PX) for e in STRIP[h['view']]), [int(U.MIDDLE[1] + e * PX) for e in HIGH[h['view']]]); cv2.rectangle(im, (x, y), (x2, y2), (0, 220, 255), 1)
            im = cv2.resize(im, (416, 368)); cv2.putText(im, f"{id}:{h['picture']} {h['who']} {'not asked' if v is None else f'{v:.2f}'}", (6, 18), 0, .5, (90, 90, 255) if v and v > MOST else (255, 255, 255), 1, cv2.LINE_AA); C.append((v or 0, im))
    C = [im for _, im in sorted(C, key=lambda c: -c[0])]; C += [np.zeros((368, 416, 3), np.uint8)] * (-len(C) % 6); cv2.imwrite(out, np.vstack([np.hstack(C[i:i + 6]) for i in range(0, len(C), 6)]), [1, 88]); print(out)


# ---- the heads of this kit ------------------------------------------------------------------------------------------------------
HEADS = dict([(f'{sex}, {view}', (view, sex)) for view in ('front', 'side') for sex in ('man', 'woman')] + [('the gentleman', ('34', 'man')), ('the lady', ('34', 'woman')), ('the gentleman, front', ('front', 'man')), ('the lady, front', ('front', 'woman'))])


def drawn(name, light='candle', stark=False, scale=1.6):
    """One head -> (its map of names, its brightness, the Head)"""
    import demo, gentlemen, ladies, neckfit as NF, parts, skia; from parts import surface; view, sex = HEADS[name]; m = gentlemen if sex == 'man' else ladies; whole = (m.draw if view == '34' else m.draw_front) if name.startswith('the ') else None
    def draw(c, light, P=None): whole(c, light) if whole else demo.bald(view, sex, light)(c, P)
    def named(c, light='room', **k): draw(c, light, None if whole else L.Named(gentlemen.GENTLEMAN if sex == 'man' else ladies.LADY))
    names, u = L.sheet(named, U_BOX, scale); s = surface(names.shape[1], names.shape[0]); c = s.getCanvas(); c.clear(skia.ColorSetRGB(120, 110, 105)); c.scale(scale, scale); c.translate(-U_BOX[0], -U_BOX[1]); parts.STARK = stark
    try: draw(c, light)
    finally: parts.STARK = False
    grey = cv2.cvtColor(s.makeImageSnapshot().toarray(colorType=skia.kBGRA_8888_ColorType), cv2.COLOR_BGRA2GRAY).astype(np.float32); H = U.heads(names)
    if view == 'side':
        import faceside as FS; M = FS.MAN if sex == 'man' else FS.WOMAN; e = U.eyes(names, np.zeros(names.shape, int))[0]; H = [U.Head(e[0], e[1], (1010 - M['eye']['iris'][1]) * .236 * scale, 0., 'left', 0, 'side')]
    return names, grey, H[0]


U_BOX = (-260, -190, 330, 420)


def proof():
    ok = True
    def say(good, what): nonlocal ok; ok &= good; print(('  ' if good else '  WRONG ') + what)
    from parts import LIGHTS2                                     # a decision about light is tried on every head, from every side and in every light, before anybody says that it is done: twice it had held for one of them only
    for name in HEADS:
        V = {}
        for light in LIGHTS2:
            for stark in (False, True): n, g, h = drawn(name, light, stark); v = of_head(h.cut(n), h.cut(g, how=cv2.INTER_LINEAR), h.view); V.setdefault(stark, []).append(-1 if v is None or h.view != HEADS[name][0] else v)
        say(0 <= min(V[False]) and max(V[False]) <= MOST < min(V[True]), f"{name}, in {len(LIGHTS2)} lights: up to {max(V[False]):.2f}; lit like a villain from {min(V[True]):.2f} on")
    n, g, h = drawn('the gentleman', 'room'); n = h.cut(n); y, x = np.mgrid[:U.HIGH, :U.WIDE]; e, d = (x - U.MIDDLE[0]) / PX, (y - U.MIDDLE[1]) / PX
    for what, dark, right in (('a mask painted on him', e > .44, False), ('the shade of a hat', d < .12, True), ('the shade under the jaw and the ear', d > .20, True), ('a face in the shade as a whole', e > -9, True), ('a lock of hair and its shade', (e > .44) & (d < .06) | (e > .5) & (d > .24), True)):
        v = of_head(n, np.where(dark, 130., 220.), '34'); say(v is not None and (v <= MOST) == right, f"{what}: {'not asked' if v is None else f'{v:.2f}'}")
    print('PROOF OK' if ok else 'PROOF FAILED'); return 0 if ok else 1


if __name__ == '__main__':
    A = sys.argv[1:]
    if not A: sys.exit(print(__doc__) or 2)
    if A == ['proof']: sys.exit(proof())
    import cut as M; M.load(); bad = 0
    if A[0] == 'sheet': sys.exit(sheet(A[1], A[2:]))
    for i in M.ORDER if A == ['all'] else A:
        q = check(i); bad += q['pass'] is False; print(i, {None: 'no head to ask', True: 'passes', False: 'REFUSED'}[q['pass']], *[f'{w} {v:.2f}' for w, v in q.get('light', {}).items()], *[f"\n     {f['who']}: {f['what']} (picture {f['picture']})" for f in q['found']], *[f'\n     not read: {w}, {y} (picture {p})' for w, (p, y) in q.get('unread', {}).items()])
    sys.exit(bool(bad))
