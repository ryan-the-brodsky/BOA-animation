"""The finished bodies. A scene says who stands there and in what pose; how long a limb is stands here and nowhere else.
Every body is brought to the measures that are normal for its sex, age and height (`normal`), once, at rest; after that only joints turn.
    python bodies.py            the table: every measure, the normal one, the difference
    python bodies.py --people FILE.py     the same for the people of a film"""
import sys
from pathlib import Path
import numpy as np

# shape: how much of which form; sex, age in years, height in metres; broad: shoulders against the normal ones; belly, soft: what a heavy person carries (0 to 1)
TYPES = {
    'man': dict(sex='m', age=30, height=1.80, kg=77), 'tall slim man': dict(sex='m', age=30, height=1.90, kg=72), 'strong man': dict(sex='m', age=30, height=1.83, kg=92, muscle=1.),
    'heavy man': dict(sex='m', age=48, height=1.78, kg=104, weight=.9), 'old man': dict(sex='m', age=74, height=1.74, kg=71), 'old heavy man': dict(sex='m', age=70, height=1.73, kg=96, weight=.95),
    'woman': dict(sex='f', age=30, height=1.68, kg=61), 'tall slim woman': dict(sex='f', age=28, height=1.78, kg=59), 'strong woman': dict(sex='f', age=30, height=1.70, kg=69, muscle=1.),
    'heavy woman': dict(sex='f', age=45, height=1.66, kg=86, weight=.8), 'old woman': dict(sex='f', age=74, height=1.60, kg=58),
    'boy of 14': dict(sex='m', age=14, height=1.64, kg=51), 'girl of 14': dict(sex='f', age=14, height=1.60, kg=49.5), 'boy': dict(sex='m', age=10, height=1.385, kg=32), 'girl': dict(sex='f', age=10, height=1.38, kg=32),
    'boy of 6': dict(sex='m', age=6, height=1.155, kg=20.7), 'girl of 6': dict(sex='f', age=6, height=1.15, kg=20.2), 'black man': dict(sex='m', age=30, height=1.82, kg=79, origin='african'), 'slim man': dict(sex='m', age=30, height=1.80, kg=66)}

# Normal measures as a share of the height, joint to joint, compared with the printed tables on 22 December 2026:
# grown-ups: de Leva 1996, J. Biomechanics 29(9), table 4 (arms, legs, joint centre to joint centre) and ANSUR II, Gordon et al. 2015, NATICK/TR-15/007 (shoulders, hips, hands, feet,
# sitting height, span; soldiers, a little broader than others). A woman's thigh is longer here than in de Leva (.243 against .212): there her hip joint lies lower and the trunk is longer; the sitting height decides for this one.
# head: ANSUR 1988, and children: Snyder 1977 and the growth charts of the CDC, from memory. For an old person the shares belong to the height he had when he was young.
#      age: head(m)  shoulders  upper arm forearm hand   thigh  shin   ankle  foot   trunk (hip joint to shoulder joint)
SHARES = {
    'm': {6: (.1925, .222, .156, .146, .109, .230, .230, .040, .154, .265), 10: (.2085, .219, .158, .149, .109, .240, .239, .040, .155, .256), 14: (.2230, .222, .160, .153, .109, .246, .246, .040, .154, .255), 20: (.232, .236, .162, .154, .110, .243, .2505, .039, .154, .259)},
    'f': {6: (.1905, .220, .155, .145, .108, .230, .230, .040, .152, .266), 10: (.2065, .218, .157, .148, .108, .240, .239, .040, .153, .257), 14: (.2150, .221, .158, .150, .109, .243, .243, .040, .150, .259), 20: (.218, .224, .159, .151, .110, .243, .243, .040, .150, .264)}}
NAMES = ('head', 'shoulders', 'upper arm', 'forearm', 'hand', 'thigh', 'shin', 'ankle', 'foot', 'trunk')
USUAL = {'m': 1.756, 'f': 1.629}                                      # the height at which a grown-up has that head


FILM_HAND = 1.12                                                      # whoever has a large film head has hands this much larger: 0.8 of the drawn face from chin to hairline. The one part of the body that is not true, because it must touch things


def normal(sex, age, height, build=0., film_hand=1., drawn_from=None, **_):
    """The usual measures in metres for this sex, age and height. build: -1 a slight person, 1 a broad one: shoulders 5.5 percent narrower or wider, as between one person in ten and the middle.
    drawn_from: the proportions of somebody of that height, enlarged as a whole to `height`. A cartoon grown-up with a large head is a child of seven, drawn from 1.22."""
    if drawn_from: return {k: v if k == 'heads' else v * height / drawn_from for k, v in normal(sex, age, drawn_from, build, film_hand).items()}
    sex = sex[0]; t = SHARES[sex]; a = sorted(t); young = height + max(0, age - 45) * .0013; s = [float(np.interp(min(age, 20), a, [t[k][i] for k in a])) for i in range(10)]
    out = {n: v * young for n, v in zip(NAMES, s)}; usual = float(np.interp(min(age, 20), a, [1.155 if k == 6 else 1.385 if k == 10 else (1.64 if sex == 'm' else 1.60) if k == 14 else USUAL[sex] for k in a])); out['head'] = s[0] + .06 * (young - usual)
    out['height'] = height; out['heads'] = height / out['head']; out['trunk'] -= (young - height) * .7; out['shoulders'] *= 1 + .055 * build; out['hand'] *= film_hand; out['trunk'] *= 1 + .010 * min(build, 0)
    return out


def shape(sex, age, muscle=0., weight=0., origin='caucasian', **_):
    """Real people -> how much of which form of the free body."""
    g = 'male' if sex[0] == 'm' else 'female'; o = origin if g == 'male' else 'caucasian'; out = {}
    if age < 20: c = float(np.interp(age, [11, 20], [1, 0])); out['caucasian-%s-child' % g], out['%s-%s-young' % (o, g)] = c, 1 - c
    else: c = float(np.interp(age, [28, 80], [0, .9])); out['%s-%s-old' % (o, g)], out['%s-%s-young' % (o, g)] = c, 1 - c
    if g == 'male': out['male-young-maxmuscle'], out['male-young-minmuscle'] = max(muscle, 0), max(-muscle, 0); out['male-old-maxweight'] = max(weight, 0) * .8
    else: out['male-young-maxmuscle'] = max(muscle, 0) * .42; out['female-young-minweight'] = -weight * (1. if weight < 0 else .9)
    return {k: v for k, v in out.items() if abs(v) > 1e-9}


def usual_weight(sex, age, height, muscle=0., weight=0., kg=None, drawn_from=None, **_):
    """Kilograms, when nobody says them: a normal body mass index, more for muscle or fat."""
    if kg: return kg
    if drawn_from: return usual_weight(sex, age, drawn_from, muscle, weight) * (height / drawn_from) ** 3
    base = float(np.interp(age, [6, 10, 14, 20, 30], [15.5, 16.8, 19.1, 21.5, 23.6 if sex[0] == 'm' else 21.8])); return height ** 2 * (base + max(muscle, 0) * 4 + min(muscle, 0) * 3 + max(weight, 0) * 10 + min(weight, 0) * 3.4)


PERSON = ('sex', 'age', 'height', 'kg', 'muscle', 'weight', 'build', 'origin', 'heads', 'film_head', 'film_hand', 'drawn_from', 'was', 'like')     # what a cast file may say of a person; was: measures of an older scene that mean this person
WHERE = 'Persons are defined in one place, the cast file of the film (PEOPLE in people.py: sex, age, height, kg, muscle, weight, build, origin), or are one of the finished bodies in bodies.py. A scene says only who and the pose.'


def person(name, entry):
    """An entry of the cast file, looked at: only what may be said, and only a head that such a person can have."""
    e = dict(entry); e = dict(TYPES[e.pop('like')], **e) if e.get('like') in TYPES else e; wrong = [k for k in e if k not in PERSON]
    if wrong: raise ValueError('%s: %s cannot be chosen, it follows from sex, age, height and weight.' % (name, ', '.join(wrong)))
    if abs(e.get('build', 0)) > 1.5: raise ValueError('%s: build goes from -1.5 (very slight) to 1.5 (very broad), nobody is outside that.' % name)
    lack = [k for k in ('sex', 'age', 'height') if k not in e]
    if lack: raise ValueError('%s: %s is missing.' % (name, ' and '.join(lack)))
    if e.get('film_head', 1) > 1.2: e.setdefault('film_hand', FILM_HAND)
    if not .95 <= e.get('film_hand', 1) <= 1.2: raise ValueError('%s: film_hand goes from 0.95 to 1.2.' % name)
    if e.get('heads'):
        n = normal(**e); u = n['heads']
        if abs(e['heads'] / u - 1) > .031: raise ValueError('%s: %.1f heads is outside what a person of %.2f m has (%.1f to %.1f). A larger head of a film is an outline over this one: film_head=%.2f.' % (name, e['heads'], e['height'], u * .97, u * 1.03, u / e['heads']))
    return e


def thickness(sex, age, muscle=0., weight=0., build=0., **_):
    """Where a strong or a heavy person is thicker, before all of it is scaled to the weight."""
    s = max(muscle, 0); f = max(weight, 0); g = dict(arms=(1 + .10 * s) * (1 + .14 * build), legs=1 + .02 * s, thick=1 + .02 * s - .03 * f, neck=(1 + .08 * s + .05 * f) * (1 + .05 * build), waist=1 - .05 * s, chest=1 + .04 * build)
    old = float(np.clip((age - 50) / 25, 0, 1)); g.update(stoop=-.030 * old, ear=.004 + .010 * old)
    g['hips'] = 1 - .055 * old - (.05 * s if sex[0] == 'f' else 0.)
    if sex[0] == 'f' and age < 18: g['hips'] = float(np.interp(age, [6, 10, 14, 18], [.78, .82, .93, 1.])); g['seat'] = float(np.interp(age, [6, 10, 14, 18], [.80, .80, .92, 1.]))
    return g


def volume(V, F): T = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]); return float(np.einsum('ni,ni->n', V[T[:, 0]], np.cross(V[T[:, 1]], V[T[:, 2]])).sum() / 6)


# ---------------------------------------------------------------- bring a shape to its measures
ARM, HAND = ('shoulder01', 'upperarm01', 'upperarm02', 'lowerarm01', 'lowerarm02'), ('wrist', 'metacarpal', 'finger')


def fitted(V, J, names, wi, wt, skin, goal, chin=5296, ear=None):
    """V corners, J heads and tails of the bones (2 for each). Each bone gets its own stretch along itself, the skin follows softly. Left and right are the same."""
    at = lambda n, e=0: J[2 * names.index(n) + e]; H = goal['height']; unit = lambda v: v / np.linalg.norm(v)
    A = np.zeros((len(names), 3, 3)); C = np.array([J[2 * i] for i in range(len(names))]); N = C.copy(); lo = V[skin, 2].min(); T = {}
    head = V[skin, 2].max() - V[chin, 2]; kh = goal['head'] / head; g, gl = goal.get('thick', 1.), goal.get('legs', 1.)

    def put(n, M, c, new): i = names.index(n); A[i], C[i], N[i] = M, c, new
    along = lambda d, k, s: s * np.eye(3) + (k - s) * np.outer(d, d)
    # legs, from the floor up
    hipz = goal['ankle'] + goal['shin'] + goal['thigh']; root = (at('upperleg01.L') + at('upperleg01.R')) / 2; hip = {}
    for s in ('.L', '.R'):
        h, k, a = at('upperleg01' + s), at('lowerleg01' + s), at('foot' + s); out = 1 if s == '.L' else -1; wide = goal.get('hips', 1.)
        nh = np.array([h[0] * wide, 0, 0.]); d1, d2 = unit(k - h), unit(a - k); nk = nh + d1 * goal['thigh']; na = nk + d2 * goal['shin']; na_z = na[2]; hip[s] = nh, nk, na
        k1, k2 = goal['thigh'] / np.linalg.norm(k - h), goal['shin'] / np.linalg.norm(a - k)
        for n in ('upperleg01', 'upperleg02'): put(n + s, along(d1, k1, gl), h, nh)
        for n in ('lowerleg01', 'lowerleg02'): put(n + s, along(d2, k2, gl), k, nk)
        sole = V[skin]; sole = sole[(sole[:, 0] * out > 0) & (sole[:, 2] < a[2])]; kf = goal['foot'] / np.ptp(sole[:, 1]); M = np.diag([(1 + kf) / 2 * gl ** .5, kf, goal['ankle'] / (a[2] - lo)])
        for n in ('foot', 'toes'): put(n + s, M, a, na)
    up = -min(hip['.L'][2][2], hip['.R'][2][2]) + goal['ankle']; lift = np.array([0, 0, up])
    for n in names:
        if n.startswith(('upperleg', 'lowerleg', 'foot', 'toes')): N[names.index(n)] += lift
    nroot = np.array([0, 0, hip['.L'][0][2] + up])
    # trunk: hips to the top of the shoulders
    S = at('upperarm01.L'); kt = goal['trunk'] / (S[2] - root[2]); gx = goal.get('chest', 1.); M = np.diag([g * gx, g, kt]); gw = goal.get('hips', 1.) * (g + gl) / 2; low = np.diag([gw, (g + gl) / 2 * goal.get('seat', 1.), kt]); sh = (goal.get('stoop', 0.) - g * (S[1] - root[1])) / (S[2] - root[2]); M[1, 2] = low[1, 2] = sh; mix = lambda z: np.clip((z - root[2]) / (S[2] - root[2]) * 1.6, 0, 1)
    up_ = lambda p: nroot + np.array([(1 - mix(p[2])) * low[0, 0] * p[0] + mix(p[2]) * M[0, 0] * p[0], g * (p[1] - root[1]) + sh * (p[2] - root[2]), kt * (p[2] - root[2])])
    for n in names:
        if n.startswith(('root', 'pelvis', 'spine')): q = mix(at(n)[2]) if n[0] == 's' else 0.; put(n, low * (1 - q) + M * q, at(n), up_(at(n)))
    # shoulders: the joints go out or in, the collar bone reaches them
    joint = (goal['shoulders'] - .021 * H) / 2; ga = goal.get('arms', 1.)
    for s in ('.L', '.R'):
        o = 1 if s == '.L' else -1; c, h, e, w = at('clavicle' + s), at('upperarm01' + s), at('lowerarm01' + s), at('wrist' + s); nc = up_(c); nh = up_(h); nh[0] = o * joint; kx = (nh[0] - nc[0]) / (h[0] - c[0]); W = np.diag([kx, g, kt]); W[1, 2] = sh; put('clavicle' + s, W, c, nc)
        q = at('shoulder01' + s); W = np.diag([(kx + ga) / 2, ga, (kt + ga) / 2]); put('shoulder01' + s, W, h, nh); d1, d2 = unit(e - h), unit(w - e); k1, k2 = goal['upper arm'] / np.linalg.norm(e - h), goal['forearm'] / np.linalg.norm(w - e); 
        ne = nh + d1 * goal['upper arm']; nw = ne + d2 * goal['forearm']; kf = goal['hand'] / np.linalg.norm(at('finger3-3' + s, 1) - w)
        for n in ('upperarm01', 'upperarm02'): put(n + s, along(d1, k1, ga), h, nh)
        for n in ('lowerarm01', 'lowerarm02'): put(n + s, along(d2, k2, ga), e, ne)
        for n in names:
            if n.endswith(s) and n.startswith(HAND): put(n, np.eye(3) * kf, w, nw)
    # neck and head: the neck fills what is left
    a, b = at('neck01'), at('head'); na = up_(a); chinz = H - goal['head']; nb_z = chinz + kh * (b[2] - V[chin, 2]); ey = up_(S)[1] - goal.get('ear', .004) * H - kh * (V[ear, 1] - b[1]) if ear is not None else na[1] + (b[1] - a[1]); nb = np.array([0, ey, nb_z]); kn = (nb_z - na[2]) / (b[2] - a[2]); T['neck stretch'] = kn; gn = goal.get('neck', 1.) * (g + 1) / 2
    Mn = np.array([[gn, 0, 0], [0, gn, 0], [0, 0, kn]]); shear = (nb - na - Mn @ (b - a)); Mn = Mn + np.outer(shear, [0, 0, 1 / (b[2] - a[2])])
    for n in ('neck01', 'neck02', 'neck03'): put(n, Mn, a, na)
    for n in ('head', 'jaw', 'eye.L', 'eye.R'): put(n, np.eye(3) * kh, b, nb)
    move = lambda i, p: (p - C[i]) @ A[i].T + N[i]
    X = np.zeros_like(V)
    for i in range(len(names)):
        w = np.where(wi == i, wt, 0).sum(1); m = w > 0
        if m.any(): X[m] += w[m, None] * move(i, V[m])
    Q = np.array([move(i // 2, J[i]) for i in range(len(J))])
    for i, n in enumerate(names):                                     # ends of bones that are the start of the next
        s = n[-2:] if n[-2] == '.' else ''; nxt = {'clavicle': 'shoulder01', 'shoulder01': 'upperarm01', 'upperarm02': 'lowerarm01', 'lowerarm02': 'wrist', 'upperleg02': 'lowerleg01', 'lowerleg02': 'foot'}.get(n[:-2] if s else n)
        if nxt: Q[2 * i + 1] = Q[2 * names.index(nxt + s)]
    return X, Q, T


# ---------------------------------------------------------------- measuring a finished body
def finished(V, J, names, faces, body_faces, wi, wt, skin, goal, kg, ear):
    """The same bones, and as thick as the weight asks for."""
    s = 1.
    for _ in range(4):
        g = dict(goal); g.update({k: goal.get(k, 1.) * s for k in ('thick', 'legs', 'arms')}); X, Q, T = fitted(V, J, names, wi, wt, skin, g, ear=ear); now = volume(X, body_faces) * 1010; s *= (kg / now) ** .55
    T.update(kg=now, thicker=s); return X, Q, T


def measure(b):
    """What a finished body measures, taken from it (bare feet, metres)."""
    J, V, H = b.J, b.V, b.H; n = lambda p, q: float(np.linalg.norm(J[p + '.L'] - J[q + '.L'])); chin = V[5296, 2]; l = b.leg['L']; top = V[b.skin, 2].max(); a = b.arm['L']
    m = dict(height=float(top - V[b.skin, 2].min()), head=float(top - chin)); m['heads'] = m['height'] / m['head']; m['shoulders'] = float(J['upperarm01.L'][0] * 2 + .021 * H)
    m.update({'upper arm': n('upperarm01', 'lowerarm01'), 'forearm': n('lowerarm01', 'wrist'), 'hand': float(np.linalg.norm(b.T['finger3-3.L'] - J['wrist.L'])), 'trunk': float(J['upperarm01.L'][2] - J['upperleg01.L'][2]), 'thigh': n('upperleg01', 'lowerleg01'), 'shin': n('lowerleg01', 'foot'), 'ankle': float(J['foot.L'][2] - V[b.skin, 2].min()), 'foot': float(l['heel'] + l['toe'])})
    return m


# what was not put in but comes out: a real check. Shares of the height (ANSUR II; children: CDC and Snyder, from memory)
CHECK = {'m': {6: (.985, .552, .262, .182), 10: (1.0, .530, .262, .184), 14: (1.015, .516, .268, .190), 20: (1.033, .523, .2906, .1968)}, 'f': {6: (.98, .552, .262, .183), 10: (.995, .530, .262, .187), 14: (1.005, .523, .266, .205), 20: (1.0195, .526, .2765, .2173)}}


def outcome(b, sex, age, height, **_):
    """Span of the arms, sitting height, width over the shoulder muscles, width of the hips: name -> (measured, usual)."""
    t = CHECK[sex[0]]; a = sorted(t); u = [float(np.interp(min(age, 20), a, [t[k][i] for k in a])) for i in range(4)]; J, V = b.J, b.V[b.skin]; m = measure(b); o = {}
    o['arm span'] = (2 * (b.J['upperarm01.L'][0] - .012 * height + m['upper arm'] + m['forearm'] + m['hand']), u[0] * height); o['sitting height'] = (height - (J['upperleg01.L'][2] - .052 * height), u[1] * height)
    d = b.wt * np.isin(b.wi, [i for i, n in enumerate(__import__('body').data()['bones']) if n.startswith(('upperarm', 'shoulder01'))]); q = b.V[(d.sum(1) > .5)]; S = J['upperarm01.L']; a = b.arm['L']['d']; r = q[q[:, 0] > 0] - S; f = r - np.outer(r @ a, a); o['shoulders with muscle'] = (2 * (S[0] + float(np.percentile(f[:, 0] / max(1e-6, np.hypot(a[2], a[1])), 99))), u[2] * height)
    q = V[(np.abs(V[:, 2] - J['upperleg01.L'][2]) < .03) & (np.abs(V[:, 0]) < .28 * height / 1.8)]; o['hips'] = (float(np.ptp(q[:, 0])), u[3] * height); return o


def table(people):
    import body; rows = []
    for name, p in people.items():
        b = body.Body(name=name, feet='bare', locked=True, **p); m, n = measure(b), normal(**p); rows.append((name, b, m, n, outcome(b, **p)))
    return rows


if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).parent)); people = TYPES
    if '--people' in sys.argv: import runpy; people = runpy.run_path(sys.argv[sys.argv.index('--people') + 1])['PEOPLE']
    for name, b, m, n, o in table(people):
        print('%-16s' % name, 'kg %.0f (x%.2f)  height %.3f  heads %.2f  neck x%.2f ' % (b.fit['kg'], b.fit['thicker'], m['height'], m['heads'], b.fit['neck stretch']), '  '.join('%s %.1f (%+.0f%%)' % (k, 100 * m[k], 100 * (m[k] / n[k] - 1)) for k in NAMES), ' | ', '  '.join('%s %.1f (%+.0f%%)' % (k, 100 * v, 100 * (v / u - 1)) for k, (v, u) in o.items()))
