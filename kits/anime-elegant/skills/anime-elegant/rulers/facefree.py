"""facefree.py: nobody's arm lies across somebody else's mouth, nose or eyes. Found once: a slim man's elbow had been put right, joints, gestures and seams passed, and his sleeve covered the lady's mouth for half of the shot.

  facefree.py FILE.py [NAME ...] [--json OUT]     the people of these pictures (what FILE.py has to hold: look.py). Ends with 1 if one is refused
  facefree.py proof                               planted places: an arm across a face must be refused, an arm beside it must pass
  check(NAME, body.USED, PICTURES)                -> {'pass', 'limit', 'asked', 'found', 'near', 'meant'}: asked from the stored poses, without drawing

Asked are arm and hand (shoulder, elbow, wrist, middle finger, as thick as a sleeve) of whoever stands nearer to the camera, against four points of every face that is turned at most 95 degrees away. The own arm before the own face is a gesture and not asked.
Heads and trunks before a face are not asked either: in a crowd one stands before the other. A gesture that only passes through is a hint (`near`)."""
import json, math
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE, os.path.join(os.path.dirname(HERE), 'kit')) if p not in sys.path]; sys.dont_write_bytecode = True
if __name__ == '__main__': import where; where.python()
import numpy as np
LIMIT, TURNED, DEEP, THICK = 12, 95, .06, (.062, .050, .045)      # pictures a face may be covered in one shot; degrees; metres the arm must be nearer than the face; half the width of upper arm, forearm and hand in metres
EXCEPT = {}                                                       # (name of the picture, whose face, whose arm): the reason why it is meant. For example: somebody bows so low that he hides the one whom he greets


def onto(c, p):
    q = np.asarray(p, float) - c['at']; f = float(q @ c['fwd']); return np.array([c['W'] / 2 + c['f'] * float(q @ c['right']) / f, c['H'] / 2 - c['f'] * float(q @ c['up']) / f]), f


def face(e):
    """Mouth, nose and eyes of a posed head on the picture, and how far away they are; None: turned away."""
    h = e.get('film_head')
    if not h or abs(e['head']['right']) > TURNED: return None
    chin, crown = np.array(h['chin'], float), np.array(h['crown'], float); ax = crown[:2] - chin[:2]; H = float(np.hypot(*ax)); side = np.array([-ax[1], ax[0]]) / max(H, 1e-6); s = -math.sin(math.radians(e['head']['right'])) * .10 * H
    return {'mouth': chin[:2] + .16 * ax, 'nose': chin[:2] + .29 * ax, 'eyes': chin[:2] + .44 * ax + side * (s + .13 * H), 'eyes ': chin[:2] + .44 * ax + side * (s - .13 * H)}, (chin[2] + crown[2]) / 2


def across(c, A, F, deep):
    """Which points of this face lie under an arm of A, and which arm."""
    hit, by = set(), None
    for side in ('left', 'right'):
        L = [onto(c, A['J'][f'{side} {x}']) for x in ('shoulder', 'elbow', 'wrist', 'middle 3') if A['J'].get(f'{side} {x}')]
        for (p, z0), (q, z1), r in zip(L, L[1:], THICK):
            for name, x in F.items():
                d = q - p; t = float(np.clip(((x - p) @ d) / max(1e-9, d @ d), 0, 1)); z = z0 + (z1 - z0) * t
                if z < deep - DEEP and np.hypot(*(x - p - t * d)) < r * c['f'] / z and -60 < x[0] < 1980 and -60 < x[1] < 1140: hit.add(name.strip()); by = side
    return hit, by


def check(id, used, n=None):
    worst, asked = {}, 0
    for f, u in used.items():
        if not os.path.exists(f): continue
        d = json.load(open(f)); c = {k: np.array(v, float) if isinstance(v, list) else v for k, v in d['camera'].items()}; K = sorted(d['drawings'], key=float); who = u['people'] if isinstance(u, dict) else u
        for k, after in zip(K, K[1:] + [None]):
            P = {w: e for w, e in d['drawings'][k]['people'].items() if w in who}; stands = float(after) - float(k) if after else max(1., n + 1 - float(k)) if n else 3.
            for b, B in P.items():
                F = face(B)
                if not F or len(P) < 2: continue
                asked += 1
                for a, A in P.items():
                    if a == b: continue
                    hit, by = across(c, A, *F)
                    if hit: w = worst.setdefault((b, a), dict(who=b, by=a, side=by, picture=round(float(k)), pictures=0., parts=set())); w['pictures'] += stands; w['parts'] |= hit
    L = sorted(worst.values(), key=lambda w: -w['pictures'])
    for w in L: w['pictures'] = round(w['pictures']); w['parts'] = sorted(w['parts']); w['what'] = f"{' and '.join(w['parts'])} covered by the {w['side']} arm of {w['by']} for {w['pictures']} pictures"; w['real'] = ''
    long = [w for w in L if w['pictures'] > LIMIT]; found = [w for w in long if (id, w['who'], w['by']) not in EXCEPT]
    return {'pass': (not found) if asked else None, 'limit': LIMIT, 'asked': asked, 'found': found, 'near': [w for w in L if w['pictures'] <= LIMIT and (id, w['who'], w['by']) not in EXCEPT], 'meant': [dict(w, why=EXCEPT[id, w['who'], w['by']]) for w in long if (id, w['who'], w['by']) in EXCEPT]}


def proof():
    """Two people as the stage puts them: she 3.2 m away with her face to us, his arm 25 cm nearer."""
    import tempfile
    cam = dict(at=[0, -3.2, 1.5], right=[1., 0, 0], up=[0, 0, 1.], fwd=[0, 1., 0], W=1920, H=1080, f=5700.); m = 5700 / 3.2; ok = True
    her = dict(J={}, head=dict(right=-30), film_head=dict(chin=[960, 700, 3.2], crown=[960, 700 - .24 * m, 3.2]))
    def him(z, y=-.25, dx=0.): return dict(J={'right shoulder': [-.45 + dx, y, z - .10], 'right elbow': [-.20 + dx, y, z], 'right wrist': [.08 + dx, y, z + .02], 'right middle 3': [.20 + dx, y, z + .02]}, head=dict(right=60), film_head=None)
    def ask(A, turned=-30, K=('1', '25')):
        f = tempfile.NamedTemporaryFile('w', suffix='.json', delete=False); json.dump(dict(camera=cam, drawings={k: dict(people=dict(she=dict(her, head=dict(right=turned)), he=A)) for k in K}), f); f.close()
        try: return check('x', {f.name: ['she', 'he']}, 60)['pass']
        finally: os.unlink(f.name)
    mouth = 1.5 - (700 - .16 * .24 * m - 540) / m
    for name, got, want in (('his sleeve lies across her mouth (405, with the elbow put right)', ask(him(mouth)), False), ('his arm lies before her breast', ask(him(mouth - .22)), True), ('his arm lies behind her', ask(him(mouth, y=.3)), True), ('she has turned her back to us', ask(him(mouth), turned=150), None)):
        good = got is want; ok &= good; print('  ' + ('' if good else 'WRONG ') + name + ':', {True: 'passes', False: 'refused', None: 'nothing to ask'}[got])
    print('PROOF OK' if ok else 'PROOF FAILED'); return 0 if ok else 1


if __name__ == '__main__': import look; sys.exit(look.one(('faces',), proof, __doc__))
