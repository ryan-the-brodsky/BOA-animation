"""acting.py: how somebody moves while speaking. Everybody overacts in a way of their own, and always on the stressed word, never between words.
stress(line) finds the words that carry the sentence: written in capitals in the script, or loud and long in the recording. act(who, line, ...) makes of it a row of poses: a small move against the direction
(3 drawings before the word), the blow with an overshoot, the new rest. Between the accents nothing moves: anime holds, it does not float.

That is for a scene in which everybody overacts, and such a scene has to ask for it by name. Everywhere else people are themselves (quiet): one nod towards the other person on the strongest word in about two seconds, three drawings, and then the head stands. (In one film the overacting of its first evening had gone on by itself in the next five, at half strength:
125 heads tipped while they spoke, nearly all by less than two degrees, which nobody reads as a nod but as a head that trembles, and one ticked like a clock in the gravest scene.)

style.json says in which scene, and who acts how: "acting": {"1": "overacted", "2": 1.0} (a number: quiet, and how large the nods are; a scene that is not named: nobody nods by itself), "temper": {"lady": "bird", "gentleman": "calm"}, "plain": ["104"] (shots without it). A temper is one of these words, or a list of numbers like theirs:
    snaps    big, on the word, and each rest is another pose         bird     small and often                     heavy    shoulders first, too far, late back
    clock    equal small steps on a beat, words do not matter        glides   from one side to the other          late     half a second late, very convinced
    calm     hardly, once in a while: whoever does not act (everybody whom style.json does not name)

  acting.py [LINE ...]        which words of a line get the accent"""
import functools, json, math, os, re, sys
import speech, where
FPS = 24; LINES = functools.lru_cache(1)(speech.lines); PHONES = functools.lru_cache(1)(speech.phones)
WEAK = speech.LIGHT | set('so well and but if what how will have has had do does did there here then just now one all some any no not my your'.split())
KINDS = dict(snaps=dict(tilt=7.5, dx=-3.0, dy=3.4, lean=1.0, ante=.42, gap=.62, much=1.25, rest=(0, -3.0, 2.2)), bird=dict(tilt=4.6, dx=-1.2, dy=1.4, lean=.5, ante=.30, gap=.42, much=.75, rest=(0, 3.0, -1.6, 1.4)),
             heavy=dict(tilt=5.5, dx=-3.5, dy=4.8, lean=2.6, ante=.55, gap=.75, much=1.2, rest=(0, -1.6, .8), slow=2), late=dict(tilt=5.0, dx=-1.0, dy=3.0, lean=.8, ante=.2, gap=.9, much=1.4, rest=(0, 3.2), late=12),
             calm=dict(tilt=1.6, dx=-.4, dy=.9, lean=0, ante=0, gap=1.6, much=2.6, rest=(0,)), glides=dict(glide=4.2, turn=62), clock=dict(clock=2.1, beat=12))


@functools.lru_cache(1)
def tempers(): return json.load(open(where.film() + '/style.json', encoding='utf-8')).get('temper', {})
def temper(who): T = tempers().get(who, 'calm'); return KINDS[T] if isinstance(T, str) else T


def stress(id, much=1.2, gap=.6):
    """[(second at which the stressed vowel begins, strength .5 .. 1)], the strongest ones first chosen, at least gap seconds apart, about one every `much` seconds."""
    W = LINES()[id]['words']; L = speech.heard(id)[0]; P = PHONES()[id]; top = max(1e-9, float(max(L))); C = []
    for i, (w, a, b) in enumerate(W):
        if w.lower().strip('.,!?…()') in WEAK and not (len(re.sub('[^A-Z]', '', w)) > 2): continue                     # little words carry no weight, unless the script shouts them
        V = [(x, y) for q, x, y, n in P if n == i and q[-1:] in '012']; V = [(x, y) for (q, x, y, n) in P if n == i and q.endswith('1')] or V
        if not V: continue
        x, y = max(V, key=lambda v: v[1] - v[0]); l = float(max(L[int(x * 200):max(int(x * 200) + 1, int(y * 200))])) / top; big = len(re.sub('[^A-Z]', '', w)) > 2; C.append((l * .7 + min(1, (y - x) / .22) * .3 + (.6 if big else 0) - (.35 if len(re.sub('[^a-z]', '', w.lower())) < 4 and not big else 0), x))
    end = W[-1][2]; n = max(1, round(end / much)); out = []
    for s, x in sorted(C, reverse=True):
        if all(abs(x - z) >= gap for _, z in out): out.append((s, x))
        if len(out) >= n: break
    if not out: out = [(1, W[0][1])]
    m = max(s for s, _ in out); return sorted((x, round(max(.5, s / m), 2)) for s, x in out)


SEEN, MOST = 2.6, 4.6                                             # degrees: less nobody reads as a nod, more is acting


def quiet(who, lines, size=1.):
    """One nod on the strongest word in about two seconds: on the way, there, most of the way back. Then the head stands until the next one"""
    a = min(MOST, max(SEEN, temper(who).get('tilt', 0) * size * .7)); z = dict(tilt=0., dx=0., dy=0., lean=0., up=0.); K = sorted((at + round(x * FPS) - 1, max(.85, s)) for id, at in lines if LINES()[id]['words'][-1][2] > .8 for x, s in stress(id, 2.2, 1.6))
    def f(t):
        rest = 0.
        for p, s in K:
            if t < p - 2: break
            if t < p + 1: return dict(z, tilt=-(rest + a * s) / 2, dy=.5 * s, up=.5 * s)
            if t < p + 9: return dict(z, tilt=-max(SEEN, a * s), dx=-.8 * s, dy=1.2 * s, up=s)
            rest = .3 * a * s
        return dict(z, tilt=-rest)
    return f


def act(who, lines, n, size=1.0):
    """lines: [(id, picture of this cut in which the line begins)]. size: what style.json says about this scene, "overacted" or a number (quiet). Returns f(picture) -> what is added to tilt, dx, dy, lean."""
    if size != 'overacted': return quiet(who, lines, float(size))
    size = 1.
    T = temper(who); z = dict(tilt=0.0, dx=0.0, dy=0.0, lean=0.0, up=0.0)
    if 'clock' in T:
        S = (0, 1, 2, 2, 1, 0, -1, -1); return lambda t: dict(z, tilt=T['clock'] * size * (S[int(t) // T['beat'] % 8] + (.35 if int(t) % T['beat'] < 3 else 0) * (1 if S[int(t) // T['beat'] % 8] >= S[(int(t) // T['beat'] - 1) % 8] else -1)))
    if 'glide' in T: return lambda t: dict(z, tilt=T['glide'] * size * math.sin(2 * math.pi * (t + n * .3) / T['turn']), dx=-1.6 * size * math.sin(2 * math.pi * (t + n * .3) / T['turn'] - .5))
    K = [(-999, dict(z))]; slow = T.get('slow', 0); r = 0
    for id, a in lines:
        for x, s in stress(id, T['much'], T['gap']):
            p = a + round(x * FPS) - 1 + T.get('late', 0); s = s * size; old = dict(K[-1][1]); r += 1; rest = T['rest'][r % len(T['rest'])] * size; hit = dict(tilt=rest - T['tilt'] * s, dx=T['dx'] * s, dy=T['dy'] * s, lean=-T['lean'] * s, up=s)
            if T['ante']: K += [(p - 7, old), (p - 4, {k: old[k] - (hit[k] - old[k]) * T['ante'] for k in z}), (p - 2, {k: old[k] - (hit[k] - old[k]) * T['ante'] * .8 for k in z})]
            else: K += [(p - 5, old)]
            K += [(p + slow, hit), (p + 3 + slow, {k: hit[k] * .92 + rest * .08 * (k == 'tilt') for k in z}), (p + 9 + slow * 2, dict(z, tilt=rest * .8 + hit['tilt'] * .2, dx=hit['dx'] * .25, dy=hit['dy'] * .2, up=.35 * s)), (p + 13 + slow * 2, dict(z, tilt=rest))]
    K = [k for i, k in enumerate(K) if i == 0 or k[0] > K[i - 1][0] - 1e-9 or True]; Q = []
    for t, v in K:
        while Q and Q[-1][0] >= t: Q.pop()                                        # a new accent cuts the end of the last one off
        Q.append((t, v))
    def f(t):
        if t >= Q[-1][0]: return Q[-1][1]
        for (a, x), (b, y) in zip(Q, Q[1:]):
            if a <= t < b: u = (t - a) / (b - a); u = u * u * (3 - 2 * u); return {k: x[k] + (y[k] - x[k]) * u for k in z}
        return Q[0][1]
    return f


if __name__ == '__main__':
    for id in sys.argv[1:] or LINES():
        q = LINES()[id]; T = temper(q['who']); S = stress(id, T.get('much', 1.2), T.get('gap', .6)); print(id.ljust(4), ' '.join(f'[{w}]' if any(a - .02 <= x < b - .001 for x, _ in S) else w for w, a, b in q['words']))
