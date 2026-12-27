"""would.py: not "can a joint do that?" but "does anybody hold an arm like that?" An elbow can point the wrong way for a gesture although every joint allows it. The limits of the joints do not see that.

  look.py FILE.py               asks every arm of every drawing in that file, with all the other rulers
  would.py elbow FWD OUT UP     a hand so many cm forwards, outwards, up from its shoulder: where do people have the elbow?
  would.py proof                planted arms: the foolish ones must be refused, the natural ones must pass; and how many arms of real people it would refuse

The main plugin asks a question like it (scripts/stage/carried.py), as a cone round the direction in which people point the elbow, everybody counted. That one let this very arm pass, 48 degrees off where it allows 172, so this one stays: only people whose hands are free, and the limit in centimetres.

THE MEASURE. The main plugin brings 55,000 recorded moments of real people (assets/natural/real.npz: mocap.cs.cmu.edu, created with funding from NSF EIA-0196217, converted to BVH by Bruce Hahne). The hand tells where the elbow is: for one place of the hand, seen from the shoulder in the frame of the chest, the elbow can still turn round the line from shoulder to wrist. That turn is measured: 0 = the elbow hangs straight below the line, + = outwards and back, away from the ribs, - = inwards, before the body. The recorded moments with the hand near that place (the nearer, the more they count) say what people do: 98 of 100 lie between `low` and `high`, whichever of them is left out. Only people whose hands are free are asked (TASK): they talk, wait, laugh, greet, eat and drink. An arm is refused when its elbow lies more than LIMIT centimetres outside that.
LIMIT comes from two sides: an arm that was refused at one glance lies 8.6 cm outside (in the whole table 26 moments hold the elbow like that, and in 23 of them people play the violin); of the recorded people themselves, each asked against everybody else, 2 of 100 lie farther out than 2 cm. Of the arms of our own film it was 22 of 100.
Nobody was recorded with the hand there: not asked, and it says so. An arm that is nearly straight has no such turn: it passes.

Who uses it: kit/human.py swings an elbow that lies outside to the nearest place where most people have it, look.py refuses what is left."""
import functools, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.append(os.path.join(os.path.dirname(HERE), 'kit')); import where
import numpy as np
LIMIT, STRAIGHT, SPREAD, REACH, ENOUGH = 2., 4., 6., 15., (25., 5)                # cm outside what people do; cm the elbow lies off the line from shoulder to wrist (less: straight); cm: how fast a recorded hand counts less the farther it is, and where it counts no more; so many moments (weighed), of so many people
UPPER, FORE = 30., 25.5                                                           # cm, a person of 1.75: only the directions of an arm are compared, never its length
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
TASK = re.compile(r'violin|piano|drum|driv|putting on|wash|window|clean|paint|saw|screw|sew|chop|slic|mixing|dough|batter|coffee$|chalk|picture|shav|brush|comb|deod|rake|vacuum|broom|plant|fish|basket|box|suitcase|carry|pick|heavy|reach|range of motion|typing|palm pilot|umbrella|swatting|stool, threatens|shoulder rub|baby|moving a|setting glass|flashlight|ready stance|swing$|unknown|no movie|dont match|lost marker', re.I)      # what these people do is dictated by a thing or a job, or nobody knows what they do: they do not say how somebody with free hands holds an arm. In the 26 moments that hold the elbow like that people play the violin 23 times


def plugin(name):
    """compare, figure, pose_file of the plugin. They are called by names that other programs use, too, so they are fetched from their own folder."""
    was = list(sys.path); sys.path.insert(0, where.natural())
    try: import importlib; return importlib.import_module(name)
    finally: sys.path[:] = was


def own(v, q):
    """A direction in the frame of the chest (x to the own left, y backwards, z up) as forwards, outwards, up. q: 1 for the left arm, -1 for the right."""
    v = unit(np.asarray(v, float)); return np.stack([-v[..., 1], q * v[..., 0], v[..., 2]], -1)


@functools.lru_cache(1)
def real():
    """Every recorded moment and its mirror image as one arm: elbow, wrist (cm forwards, outwards, up from the shoulder), who it was, turn, how far off the line. Kept in where.kept('natural'), so that the model of human.py can read it without the other modules."""
    KEPT = where.kept('natural') + '/gestures.npz'
    if not os.path.exists(KEPT):
        R = _table(); free = np.array([not TASK.search(x) for x in R.said])[R.rec]; E = own(R.f['right upper'], -1) * UPPER; W = E + own(R.f['right fore'], -1) * FORE; me = f'{KEPT[:-4]}-{os.getpid()}.npz'; np.savez(me, E=E[free].astype('f4'), W=W[free].astype('f4'), S=np.unique(R.subject, return_inverse=True)[1][free].astype('i2'), chests=R.T['chests']); os.replace(me, KEPT)
    d = np.load(KEPT); E, W, S = d['E'].astype(float), d['W'].astype(float), d['S']; return (E, W, S, *turn(E, W))


@functools.lru_cache(1)
def _upright(): real(); return [(a / np.sqrt((a ** 2).sum())) for a in (x - x.mean(0) for x in np.load(where.kept('natural') + '/gestures.npz')['chests'].astype(float))]


CHEST = ('spine top', 'neck', 'left collar bone', 'right collar bone')
def chest(points):
    """These four points in the room -> how the chest is turned from upright, by the best fitting of 19 recorded bodies (as pose_file.py of the plugin measures it)."""
    B = np.asarray(points, float); b = B - B.mean(0); b = b / np.sqrt((b ** 2).sum()); best = (9., None)
    for a in _upright():
        U, _, V = np.linalg.svd(a.T @ b); d = np.sign(np.linalg.det(V.T @ U.T)); R = V.T @ np.diag([1, 1, d]) @ U.T; far = float(((a @ R.T - b) ** 2).sum())
        if far < best[0]: best = far, R
    return best[1]


def turn(E, W):
    """Degrees of the elbow round the line from shoulder to wrist, and how many cm it lies off that line."""
    E, W = np.atleast_2d(E).astype(float), np.atleast_2d(W).astype(float); ax = unit(W); d = np.array([0, 0, -1.]) - (ax @ [0, 0, -1.])[:, None] * ax; d = unit(d); o = np.cross(ax, d); e = E - (E * ax).sum(1, keepdims=True) * ax
    return np.degrees(np.arctan2((e * o).sum(1), (e * d).sum(1))), np.linalg.norm(e, axis=1)


def shares(W, at, leave=None):
    """Turns of the recorded elbows with the hand near this place, sorted, and which share of all lies below each."""
    _, P, S, T, off = real(); d = np.linalg.norm(P - W, axis=1); k = (d < REACH) & (off > STRAIGHT)
    if leave is not None: k &= S != leave
    w = np.exp(-.5 * (d[k] / SPREAD) ** 2); n = w.sum(); who = len(set(S[k][w > .1]))
    if n < ENOUGH[0] or who < ENOUGH[1]: return None
    i = np.argsort(T[k]); t, s, w = T[k][i], S[k][i], w[i]
    def end(m, a): c = np.cumsum(w[m]); return float(np.interp(a * c[-1], c, t[m]))
    Q = [end(slice(None), a) for a in at]
    for p in set(s[w > .1]):                                                          # one strange person proves nothing: the ends hold when any one of them is left out (a single recording, "drinking and smoking", had made room for an elbow that nobody else has)
        m = s != p
        if w[m].sum() >= ENOUGH[0] / 2: Q = [max(q, end(m, a)) if a < .5 else min(q, end(m, a)) if a > .5 else q for q, a in zip(Q, at)]
    return dict(n=float(n), who=who, at=Q)


@functools.lru_cache(20000)
def people(f, o, u):
    """A hand so many cm forwards, outwards, up (whole numbers) from its shoulder -> what people do with the elbow: dict(low, least, middle, most, high, n, who), 98 of 100 between low and high, 80 between least and most; or None: nobody was recorded like that."""
    P = shares(np.array([f, o, u], float), (.01, .1, .5, .9, .99)); return P and dict(zip(('low', 'least', 'middle', 'most', 'high'), P['at']), n=P['n'], who=P['who'])


def beyond(t, off, low, high):
    """How many cm the elbow lies outside (the chord of its circle)."""
    b = np.maximum(0, np.maximum(low - t, t - high)); return 2 * off * np.sin(np.radians(np.minimum(b, 360 - (high - low) - b).clip(0, 180)) / 2)


def ask(E, W, leave=None):
    """One arm (cm forwards, outwards, up from the shoulder) -> dict(cm outside, turn, low, middle, high, n, who); None: nobody was recorded like that, or the arm is straight."""
    (t,), (off,) = turn(E, W)
    if off < STRAIGHT: return None
    if leave is None: P = people(*(round(float(x)) for x in W))
    else: P = shares(np.asarray(W, float), (.01, .5, .99), leave); P = P and dict(low=P['at'][0], middle=P['at'][1], high=P['at'][2], n=P['n'], who=P['who'])
    return P and dict(cm=float(beyond(t, off, P['low'], P['high'])), turn=float(t), off=float(off), **P)


def elbow(W, share=.5):
    """The elbow of recorded people for a hand at W (cm forwards, outwards, up from the shoulder): where half of them have it. For whoever writes a pose."""
    P = shares(np.asarray(W, float), (share,))
    if P is None: return None
    W = np.asarray(W, float); D = min(np.linalg.norm(W), .999 * (UPPER + FORE)); ax = unit(W); d = unit(np.array([0, 0, -1.]) - (ax @ [0, 0, -1.]) * ax); o = np.cross(ax, d); c = (UPPER ** 2 + D ** 2 - FORE ** 2) / (2 * UPPER * D); t = np.radians(P['at'][0]); return UPPER * (c * ax + np.sqrt(max(0, 1 - c * c)) * (np.cos(t) * d + np.sin(t) * o))


def arms(e):
    """One person of a pose file -> {side: (elbow, wrist)}."""
    J = {k: np.array(v, float) for k, v in e['J'].items()}; C = chest([J[k] for k in CHEST]); out = {}
    for s, q in (('left', 1), ('right', -1)): E = own((J[s + ' elbow'] - J[s + ' shoulder']) @ C, q) * UPPER; out[s] = (E, E + own((J[s + ' wrist'] - J[s + ' elbow']) @ C, q) * FORE)
    return out


@functools.lru_cache(1)
def _table(): return plugin('compare').Real(where.natural() + '/real.npz')


def words(side, a):
    way = 'before the own body' if a['turn'] < a['low'] else 'lifted away from the body'
    return f"{side}: nobody holds the elbow like that with the hand there: {a['cm']:.0f} cm {way} from the last of a hundred people"


def seen(c, J, side):
    """Are elbow and wrist on the picture of the pose's camera? The finished picture may show less."""
    for k in ('elbow', 'wrist'):
        p = np.array(J[f'{side} {k}'], float) - np.array(c['at']); z = float(p @ np.array(c['fwd']))
        if z <= .05: return False
        x, y = c['W'] / 2 + c['f'] * float(p @ np.array(c['right'])) / z, c['H'] / 2 - c['f'] * float(p @ np.array(c['up'])) / z
        if not (0 < x < c['W'] and 0 < y < c['H']): return False
    return True


def check(id, used, painted=None):
    """id: the name of the picture. used: body.USED, the pose files of it. painted: {(who, side)} of the arms that were painted and of which elbow and wrist are on the finished picture: only those are asked. None: every arm that the camera of the pose sees.
    -> {'pass', 'asked', 'of', 'straight', 'limit', 'found': [...], 'near': [...]}. straight: arms without an elbow that could point anywhere. near, blind: the hand is where nobody was recorded"""
    worst, n, of, straight, dumb = {}, 0, set(), set(), {}
    for f in used:
        if not os.path.exists(f): continue
        d = json.load(open(f))
        for k, D in sorted(d['drawings'].items(), key=lambda x: float(x[0])):
            for who, e in D['people'].items():
                for side, (E, W) in arms(e).items():
                    if (who, side) not in painted if painted is not None else not seen(d['camera'], e['J'], side): continue
                    a = ask(E, W)
                    if a is None and turn(E, W)[1][0] < STRAIGHT: straight.add((who, side)); continue
                    if a is None: dumb.setdefault((who, side), round(float(k))); continue
                    n += 1; of.add((who, side))
                    if a['cm'] <= .05: continue
                    w = worst.setdefault((who, side), dict(who=who, side=side, picture=round(float(k)), pictures=0, cm=0.)); w['pictures'] += a['cm'] > LIMIT
                    if a['cm'] > w['cm']: w.update(picture=round(float(k)), cm=round(a['cm'], 2), what=words(side, a), real='', turn=round(a['turn']), people=[round(a[x]) for x in ('low', 'middle', 'high')], moments=round(a['n']), elbow=[round(float(x)) for x in E], wrist=[round(float(x)) for x in W])
    L = sorted(worst.values(), key=lambda w: -w['cm']); found = [w for w in L if w['cm'] > LIMIT]; blind = [dict(who=who, what=f'{side}: painted, and this question could not measure it: nobody was ever recorded with the hand there', real='', picture=k, side=side, blind=True) for (who, side), k in dumb.items() if (who, side) not in of]
    return {'pass': (not found) if n or straight else None, 'asked': n, 'of': sorted(of), 'straight': sorted(straight), 'limit': LIMIT, 'found': found, 'near': [w for w in L if w['cm'] <= LIMIT] + blind}


# name, elbow, wrist (cm forwards, outwards, up from the shoulder), passes? None: nobody to ask
PLANTED = [('the arm that was refused at a glance: elbow before the body, forearm back out', (11.6, -.1, -27.7), (22.4, 14.2, -9.5), False), ('the same hand, the elbow back at his side', (1, 15, -26), (20, 30, -10), True), ('a scarecrow: upper arm level, forearm hanging', (12, 27, -4), (23, 23, -29), False), ('a fencer whose left arm hangs like washing', (-7.6, 27.0, -10.7), (7.3, 38.1, -28.1), False),
           ('an arm that hangs', (-3, 4, -29.5), (4, 6, -54), True), ('a hand on the belly, elbow at the side', (2, 9, -28.5), (21, -5, -28), True), ('a hand before the breast, elbow low', (9, 12, -26), (24, -4, -9), True), ('a fan held up beside the face', (12, 14, -23.5), (24, 11, -1.5), True)]


def proof(many=1500):
    """The foolish ones must be refused, the natural ones pass; and the arms of recorded people themselves, each asked against everybody but himself."""
    ok = True
    for name, E, W, right in PLANTED:
        a = ask(np.array(E, float), np.array(W, float)); got = None if a is None else a['cm'] <= LIMIT; good = got == right; ok &= good; print('  ' + ('' if good else 'WRONG ') + name + ': ' + ('nobody to ask' if a is None else f"{'passes' if got else 'refused'}, {a['cm']:.1f} cm outside (turn {a['turn']:.0f}, people {a['low']:.0f} to {a['high']:.0f}, {a['n']:.0f} moments of {a['who']})"))
    E, W, S, *_ = real(); i = np.random.default_rng(3).choice(len(E), many, replace=False); A = [ask(E[k], W[k], S[k]) for k in i]; A = np.array([a['cm'] for a in A if a]); no = 100 * float((A > LIMIT).mean()); good = no < 4 and len(A) > .7 * many; ok &= good; print(f"  {'' if good else 'WRONG '}{len(A)} arms of recorded people: {no:.1f} of 100 would be refused")
    print('PROOF OK' if ok else 'PROOF FAILED'); return 0 if ok else 1


def main():
    A = sys.argv[1:]
    if not A: print(__doc__); return 0
    if A[0] == 'proof': return proof()
    if A[0] == 'elbow':
        W = [float(x) for x in A[1:4]]; P = shares(np.array(W), (.05, .5, .95)); E = elbow(W); print('nobody was recorded with the hand there' if P is None else f"{P['n']:.0f} moments of {P['who']} people: the elbow is turned {P['at'][0]:.0f} to {P['at'][2]:.0f} degrees, most about {P['at'][1]:.0f}: {E[0]:.0f} cm forwards, {E[1]:.0f} outwards, {E[2]:.0f} up"); return 0
    print(__doc__); return 2


if __name__ == '__main__':
    import would; sys.exit(would.main())
