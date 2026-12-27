"""A walk that carries weight: any person, any mood and speed, seen from any side, out of a chart with a few words.

    w = Walk(body, way=[(0, 0), (0, -6)], mood='tired', first='left', at=5, until=130, changes=[(26, 'hurried'), (100, 'stop')])
    w.pose(t) -> (G, P)         every bone at film picture t (whole or not), for wardrobe.Dressed, drawn.Dressed or a grey figure
    w.steps                     what an animator writes on the sheet: foot, picture in which it lands, place. Give your own list as steps=[...] and the words are not asked
    w.drawings(on=2)            the pictures that need a drawing: every contact, in between on twos
    w.chart(who, ...)           the timing chart (Timing-chart-format 1.2) with contact, down, passing, up of every step
    walks.py sheet OUT.jpg [mood ...]      one page: every mood from the side and from the front, contact, down, passing, up

The room: x to the left of somebody who looks along -y, z up, metres. way: places on the floor under the hips; corners are rounded.
moods: calm, brisk, tired, sad, angry, hurried, old, proud, heavy. Between two of them: ('calm', 'angry', .4). A number can be changed: dict(like='calm', arms=10).
What makes the weight (all of it follows from the steps, nobody has to key it):
    1. the body falls: highest a little after the free foot has passed, then faster and faster down, lowest two pictures AFTER the heel has touched; the knee gives, then it is lifted again, slower than it fell
    2. a foot that stands does not move; heel first, the sole slaps down, the heel comes off, the toes last
    3. the hips lie over the foot that carries, the free hip hangs lower; hips and shoulders turn against each other, the chest a little later
    4. arms are pendulums: the upper arm is late, the forearm later, the hand last; when he stops they swing on and come to rest one after the other
    5. the head stays quiet, it only sinks a little after the chest
Two people never walk in step: give them another `at` and another mood (their steps then have different lengths in time).
The recorded curves are from gaits.json (CMU Graphics Lab Motion Capture Database, mocap.cs.cmu.edu, funded by NSF EIA-0196217); how far they are made stronger than life is in MOODS."""
import json
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path += [str(d) for d in (HERE, HERE.parent / 'stage', HERE.parent) if d.is_dir() and str(d) not in sys.path]
import numpy as np
import body as B
from body import X, Y, Z
import actor
from doll import Curve

GAITS = json.loads(next(p for p in (HERE / 'gaits.json', HERE.parent / 'stage/gaits.json', Path(B.__file__).parent / 'gaits.json') if p.exists()).read_text())
SWING = np.array([0, .025, .085, .165, .26, .365, .475, .59, .705, .815, .91, .975, 1.]), np.array([0, .8, 2.8, 5., 6.6, 6.6, 5.4, 4., 3., 2.4, 1.6, .7, 0]) / 82      # way of a foot in the air and its height in legs
BASE = dict(like='normal', long=1., quick=1., bob=.055, knee=9, fall=1., lean=2., back=2., nod=2., arms=34., front=-4., elbow=20., hang=9., out=9., hips=6., shoulders=7., list=5., sway=.032, wide=1., toe=8., kick=1., give=1.5, fist=.25, shrug=0., late=1., wrist=1.)
"""long, quick: length of a step and steps in a second against what this person does alone. bob: rise and fall of the hips in legs. knee: bend of the leg that carries when the other passes. fall: more = it falls harder and is lifted slower.
lean, back, nod: hips forward, back rounded, head down. arms: from back to front in degrees, front: the middle of it. elbow: how much it opens and closes, hang: its least bend. hips, shoulders: turning to each side. list: the free hip hangs. sway: to the foot that carries, in legs.
wide, toe: feet apart, toes out (12 cm between the lines of the two feet; a broad man gets a hand's breadth more by himself, otherwise he walks as on a catwalk). kick: how high the heel comes up behind. give: how much the chest sinks into itself after each contact. fist 0 to 1. shrug: shoulders up. late: how far forearm and hand drag."""
MOODS = dict(
    calm=dict(), brisk=dict(like='brisk', long=.90, quick=1.1, bob=.058, lean=4, back=1, nod=0, arms=50, front=-5, elbow=32, hang=11, hips=8, shoulders=8),
    tired=dict(like='tired', long=.92, quick=.95, bob=.050, knee=17, lean=3, back=17, nod=20, arms=20, front=2, elbow=10, hips=5, shoulders=5, list=6, sway=.045, toe=11, kick=.8, give=3., late=1.5, fall=1.25, shrug=-3),
    sad=dict(like='normal', long=.94, quick=.97, bob=.048, knee=13, lean=2, back=11, nod=24, arms=18, front=0, elbow=9, hang=10, hips=4.5, shoulders=4.5, list=5, sway=.036, toe=7, kick=.85, give=2.4, late=1.4, fall=1.15, shrug=3),
    angry=dict(like='brisk', long=.92, quick=1.12, bob=.062, knee=8, lean=7, back=3, nod=7, arms=52, front=-5, elbow=24, hang=19, out=15, hips=9, shoulders=11, list=4, sway=.028, toe=9, give=2., fist=.95, shrug=6, late=.5, fall=1.4, wrist=.3),
    hurried=dict(like='brisk', long=.86, quick=1.24, bob=.045, knee=13, lean=9, back=3, nod=0, arms=50, front=-9, elbow=22, hang=46, out=12, hips=9, shoulders=9, list=4, sway=.022, toe=6, kick=1.1, give=1.2, fist=.5, late=.8, shrug=3),
    old=dict(like='tired', long=.62, quick=.98, bob=.026, knee=25, lean=7, back=26, nod=16, arms=11, front=10, elbow=6, hang=34, out=13, hips=4, shoulders=4, list=3, sway=.050, wide=1.6, toe=14, kick=.5, give=1.2, fist=.35, late=.8, fall=.9),
    proud=dict(like='normal', long=1.05, quick=.93, bob=.060, knee=5, lean=-2, back=-5, nod=-5, arms=38, front=-6, elbow=18, out=13, hips=6, shoulders=9, list=4, sway=.030, toe=11, give=.6),
    heavy=dict(like='normal', long=.86, quick=.94, bob=.056, knee=13, lean=0, back=1, nod=2, arms=26, front=-4, elbow=14, hang=16, out=22, hips=7, shoulders=8, list=3, sway=.075, wide=2., toe=16, kick=.7, give=2.2, fall=1.35))
WORD = {'slow': 'calm', 'happy': 'proud', 'worried': 'sad', 'late': 'hurried', 'fast': 'hurried', 'normal': 'calm', 'exhausted': 'tired', 'elderly': 'old', 'furious': 'angry', 'fat': 'heavy'}
def ease(u): u = np.clip(u, 0, 1); return u * u * (3 - 2 * u)


def mood(m):
    if isinstance(m, dict): return {**mood(m.get('like_mood', m['like'] if m.get('like') in MOODS else 'calm')), **{k: v for k, v in m.items() if k not in ('like_mood',) and not (k == 'like' and v in MOODS)}}
    if isinstance(m, (tuple, list)): a, b, u = mood(m[0]), mood(m[1]), float(m[2]); return {k: (b[k] if u > .5 else a[k]) if isinstance(a[k], str) else a[k] * (1 - u) + b[k] * u for k in BASE}
    m = WORD.get(m, m)
    if m not in MOODS: raise SystemExit('Nobody walks "%s". There are: %s.' % (m, ', '.join(list(MOODS) + list(WORD))))
    return {**BASE, **MOODS[m]}


def curve(name, k, ph):
    v = np.asarray(GAITS[name][k]); n = len(v); p = (np.asarray(ph) % 1) * n; i = p.astype(int); f = p - i; return v[i % n] * (1 - f) + v[(i + 1) % n] * f
def unit_curve(name, k, ph, mid=True): v = np.asarray(GAITS[name][k]); return (curve(name, k, ph) - (v.max() + v.min()) / 2 * mid) / ((v.max() - v.min()) / 2)


def spring(x, hz, damp, sub=6, kick=None):
    """What hangs on x and follows it: hz = how fast it swings by itself, damp 1 = never too far. x: one number for each picture."""
    n = len(x); y = np.empty(n); p, v = float(x[0]), 0.; w = 2 * np.pi * hz; dt = 1 / 24 / sub; y[0] = p
    for i in range(1, n):
        for j in range(sub): to = x[i - 1] + (x[i] - x[i - 1]) * (j + 1) / sub; v += (w * w * (to - p) - 2 * damp * w * v) * dt; p += v * dt
        y[i] = p
    return y


class Path_:
    """The way on the floor with rounded corners; straight on before its beginning and after its end."""
    def __init__(s, way, round_=.30):
        p = np.array([q[:2] for q in way], float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; a, z = p[0] - p[1], p[-1] - p[-2]; p = np.vstack([p[0] + a / np.linalg.norm(a) * 12, p, p[-1] + z / np.linalg.norm(z) * 12]); d = np.r_[-12, d, d[-1] + 12]; s.s = np.arange(-12, d[-1], .01); q = np.stack([np.interp(s.s, d, p[:, k]) for k in (0, 1)], 1); n = int(3 * round_ / .01); w = np.exp(-.5 * (np.arange(-n, n + 1) * .01 / round_) ** 2); w /= w.sum()
        if len(p) > 4: q[n:-n] = np.stack([np.convolve(q[:, k], w, 'valid') for k in (0, 1)], 1)
        g = np.gradient(q, axis=0); s.q = q; s.y = np.unwrap(np.arctan2(g[:, 0], -g[:, 1]))
    def at(s, d): return np.stack([np.interp(d, s.s, s.q[:, k]) for k in (0, 1)], -1)
    def yaw(s, d): return np.degrees(np.interp(d, s.s, s.y))


class Walk:
    BEFORE = 48      # pictures of walking before the first one, so that arms, cloth and hair already swing
    def __init__(s, body, way=((0, 0), (0, -6)), mood='calm', first='left', at=0, start=0, until=96, changes=(), steps=None, more=None, gap=0., stand=.6, beat=2):
        """at: the picture in which the foot `first` lands on the beginning of the way (its hips are half a step behind). changes: (picture, mood), (picture, 'stop'), (picture, 'go', mood). gap: metres behind the beginning of the way.
        beat: a step takes a multiple of so many pictures (2: every contact lies on the beat of drawings on twos).
        more: curves on top, {name: [(picture, value), ...]} in the words of doll.py (hyaw, hnod, hroll, cf, ct, uaL, faR, ...)."""
        s.b = body; s.doll = actor.Actor(body); s.L = L = float(np.mean([l['L1'] + l['L2'] for l in body.leg.values()])); s.way = Path_(way); s.start, s.until = start, until; s.words = mood; s.more = {k: Curve(v) for k, v in (more or {}).items()}; T0 = start - s.BEFORE; s.F = np.arange(T0, until + 26); s.T0 = T0
        # ---- which mood when
        turn = [(T0 - 999, mood)] + [(c[0], c[-1]) for c in changes if c[1] not in ('stop',) and c[-1] not in ('go',)]; s.stop = next((c[0] for c in changes if c[1] == 'stop'), None); table = [(t, globals()['mood'](m)) for t, m in turn]; num = [k for k in BASE if k != 'like']; F = s.F.astype(float)
        s.M = {k: np.full(len(F), float(table[0][1][k])) for k in num}; s.like = [(table[0][1]['like'], np.ones(len(F)))]
        for t, m in table[1:]:
            u = ease((F - t + 1) / 12.); s.like = [(n, w * (1 - u)) for n, w in s.like] + [(m['like'], u)]
            for k in num: s.M[k] = s.M[k] * (1 - u) + m[k] * u
        lk = lambda t, k: float(sum(np.interp(t, F, w) * GAITS[n][k] for n, w in s.like)); val = lambda t, k: float(np.interp(t, F, s.M[k])); s.usual = lambda t: (lk(t, 'stride') / 2 * L * val(t, 'long'), lk(t, 'time') / 2 * np.sqrt(L / 9.81) * 24 / val(t, 'quick'))
        # ---- the steps
        beats = lambda v: max(4, int(np.floor(v / beat + .5)) * beat)
        if steps is None:
            steps = []; i = {'left': 0, 'right': 1}[first]; t, d = float(at), -gap; back = [(i, t, d)]
            while t > T0 - 30: lam, tau = s.usual(t - 8); t -= beats(tau); d -= lam; i = 1 - i; back.append((i, t, d))
            steps = back[::-1]; i, t, d = steps[-1]
            while t < until + 40:
                lam, tau = s.usual(t + 8); tau = beats(tau)      # what he is going to do, he does from the next step on
                if s.stop is not None and t >= s.stop - 3: steps.append((1 - i, t + beats(tau * .84), d + .05 * L, 'last')); break
                if s.stop is not None and t + tau >= s.stop - 3: lam *= .84
                t += tau; d += lam; i = 1 - i; steps.append((i, t, d))
        else: steps = [({'left': 0, 'right': 1}.get(q[0], q[0]), *q[1:]) for q in steps]
        s.plan = steps; s.halt = len(steps[-1]) > 3; s.steps = [dict(foot=('left', 'right')[q[0]], lands=int(q[1]), place=[round(float(v), 3) for v in s.way.at(q[2])], far=round(q[2], 3)) for q in steps if q[1] >= start]; s.build(stand)

    def build(s, stand):
        F, L, M, b = s.F.astype(float), s.L, s.M, s.b; n = len(F); leg = {x: b.leg[x] for x in 'LR'}; T = np.array([q[1] for q in s.plan], float); S = np.array([q[2] for q in s.plan], float); I = [q[0] for q in s.plan]; K = len(T); dT = np.diff(T); usual = np.array([s.usual(t)[0] for t in T])
        # phase: 0 = left heel touches, .5 = right heel touches
        half = np.arange(K) * .5 + (.5 if I[0] else 0.); ph = np.interp(F, T, half); ph = np.where(F > T[-1], half[-1] + (0 if s.halt else (F - T[-1]) / dT[-1] / 2), ph); j = np.clip(np.searchsorted(T, F, 'right') - 1, 0, K - 2); u = np.clip((F - T[j]) / dT[j], 0, 1 if s.halt else 9); c = lambda k, off=0.: sum(w * unit_curve(m, k, ph + off) for m, w in s.like)
        if s.halt: end = ease((F - T[-2] - 1) / (dT[-1] * 1.0)); A = 1 - end
        else: A = np.ones(n)
        size = np.r_[1., np.diff(S) / usual[1:]]; go = np.interp(F, T, np.clip(size, .25, 1.3)); go = np.where(F > T[-1], go * A if s.halt else go, go); s.A, s.ph, s.u, s.j = A, ph, u, j
        # ---- feet: place, turn, heel, height for every picture
        broad = .9 * max(0., abs(b.pivot['upperarm01.L'][0] - b.pivot['upperarm01.R'][0]) - .35); apart = M['wide'] * (.052 * L) + .012 + broad; wide = lambda t: float(np.interp(t, F, apart)); foot = {}
        for i, x in enumerate('LR'):
            q = 1 - 2 * i; mine = [k for k in range(K) if I[k] == i]; at, yaw, heel, high, on = np.zeros((n, 2)), np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n); spot = {}
            for k in mine:
                last = s.halt and k >= K - 2; w = max(wide(T[k]), .095 * L * stand) if last else wide(T[k]); y = float(s.way.yaw(S[k] + .1 * L)); r = np.radians(y); spot[k] = s.way.at(S[k]) + q * w * np.array([np.cos(r), np.sin(r)]), y + q * float(np.interp(T[k], F, M['toe'])) * (1.2 if last else 1)
            hc = lambda p: sum(w * curve(m, 'heel', p) for m, w in s.like); H = hc(ph + .5 * i)
            for a, k in enumerate(mine):
                nxt = mine[a + 1] if a + 1 < len(mine) else None; prev = mine[a - 1] if a else None; tau = dT[k - 1] if k else dT[0]; off = T[nxt] - .80 * dT[nxt - 1] if nxt is not None else 1e9; short = np.clip(size[k], .2, 1.15)
                m = (F >= T[k]) & (F < off); at[m], yaw[m], on[m] = spot[k][0], spot[k][1], 1; touch = np.clip((F[m] - T[k]) / (.17 * tau), 0, 1); h = -(21 if not (s.halt and k == K - 1) else 4) * short * (1 - touch) ** 1.3
                if nxt is not None: v = (F[m] - (off - 1.05 * dT[nxt - 1])) / (1.05 * dT[nxt - 1]); h = np.where(v > .0, 38 * ease(v) ** 1.5 * np.clip(size[nxt], .25, 1.15) * np.interp(F[m], F, M['kick']) ** .5, h)
                heel[m] = h
                if nxt is None: continue
                m = (F >= off) & (F < T[nxt]); v = (F[m] - off) / (T[nxt] - off); p0, p1 = spot[k], spot[nxt]; e = np.interp(v, np.linspace(0, 1, 13), SWING[0]); at[m] = p0[0] + (p1[0] - p0[0]) * e[:, None]; yaw[m] = p0[1] + ((p1[1] - p0[1] + 180) % 360 - 180) * ease(v); big = np.clip(size[nxt], .25, 1.15); kick = np.interp(F[m], F, M['kick'])
                top = 60 * big * kick; heel[m] = np.interp(v, [0, .16, .5, .80, 1], [0, 1, .42, -.12, 0]) * top + 38 * np.clip(size[nxt], .25, 1.15) * kick ** .5 * np.interp(v, [0, .16], [1, 0]) - 21 * big * np.interp(v, [.70, 1], [0, 1]) * (.2 if s.halt and nxt == K - 1 else 1); high[m] = np.interp(v, np.linspace(0, 1, 13), SWING[1]) * L * (.35 + .65 * big * kick)
            foot[x] = dict(at=at, yaw=yaw, heel=heel, high=high, on=on)
        # ---- hips: along the way (at a contact a little ahead of the middle between the feet: the foot behind already stands on its ball), to the side, up and down
        size0 = np.clip(size, .2, 1.1)
        mid = [(T[k], (S[k] + S[k - 1]) / 2 + .028 * L * min(1., size0[k])) for k in range(1, K)]
        if s.halt: a, z = S[-2], S[-1]; mid[-1] = (T[-1], z * .5 + a * .5 + .055 * L); mid += [(T[-1] + 7, (a + z) / 2 + .030 * L), (T[-1] + 14, (a + z) / 2 - .006 * L), (T[-1] + 22, (a + z) / 2 + .002 * L), (T[-1] + 60, (a + z) / 2 + .002 * L)]
        t_, d_ = zip(*mid); far = np.array([Curve(mid)(f) if t_[0] <= f <= t_[-1] else d_[0] + (f - t_[0]) * (d_[1] - d_[0]) / (t_[1] - t_[0]) if f < t_[0] else d_[-1] + (f - t_[-1]) * (d_[-1] - d_[-2]) / (t_[-1] - t_[-2]) for f in F])      # never backwards, slower while it is lifted, faster while it falls
        far = far + .010 * L * go * np.interp(u % 1, [0, .25, .55, .85, 1], [.4, 1, -.2, -.6, .4]) * A
        side = M['sway'] * L * np.cos(2 * np.pi * (ph - .27)) * A * np.clip(go + .3, 0, 1); yaw0 = s.way.yaw(far); XY = s.way.at(far) + side[:, None] * np.stack([np.cos(np.radians(yaw0)), np.sin(np.radians(yaw0))], 1)
        fall = M['fall']; lift = np.array([np.interp(v, *self_keys(f)) for v, f in zip(u % 1, fall)])
        if s.halt: m = F >= T[-1]; lift[m] = np.interp(F[m] - T[-1], [0, 3, 9, 15, 24], [.45, .05, .95, .85, .9]); back_ = (F >= T[-2]) & (F < T[-1]); lift[back_] = np.interp(F[back_] - T[-2], [0, 2.5, dT[-1]], [.30, -.25, .45])
        lift = np.convolve(np.pad(lift, 1, mode='edge'), [.16, .68, .16], 'valid')
        turn = M['hips'] * c('pelvis yaw') * A * np.clip(go, .3, 1.1); lst = M['list'] * c('pelvis lean') * A; tilt = M['lean'] + 1.2 * np.cos(4 * np.pi * (ph - .06)) * A
        hipoff = {x: b.pivot['upperleg02.' + x] - b.J['root'] for x in 'LR'}; Gh = [X(f_) @ Y(l_) @ Z(t_) for f_, l_, t_ in zip(tilt, lst, turn)]
        drop = np.mean([hipoff[x][2] for x in 'LR']); up_ = np.mean([l['up'] for l in leg.values()]); knee = np.cos(np.radians(M['knee'] * (.35 + .65 * A) / 2)); z = up_ + L * knee - drop - M['bob'] * L * (1 - lift) * np.where(A < 1, .4 + .6 * np.maximum(A, .3), 1) * np.clip(go, .5, 1.1)
        ank = lambda x, f, h: ankle_(leg[x], foot[x]['at'][f], foot[x]['high'][f], foot[x]['yaw'][f], h)
        def hip(x, f, z_): r = np.radians(yaw0[f]); R = Z(yaw0[f]); return np.r_[XY[f], z_] + R @ Gh[f] @ hipoff[x]
        miss = []      # while the free foot passes, the knee that carries has exactly the bend that was asked for
        for f in np.flatnonzero((np.abs(u % 1 - .6) < .12) & (A > .9)):
            x = 'LR'[I[j[f]]]; K_ = ank(x, f, foot[x]['heel'][f]); h0 = hip(x, f, 0.); r = (leg[x]['L1'] + leg[x]['L2']) * np.cos(np.radians(M['knee'][f] / 2)); miss.append(K_[2] + max(.02, r * r - np.sum((h0 - K_)[:2] ** 2)) ** .5 - h0[2] - z[f])
        z = z + (np.median(miss) if miss else 0.)
        lim = np.full(n, 9.)
        for f in range(n):
            for x in 'LR':
                if foot[x]['heel'][f] > 1: continue
                A_ = ank(x, f, foot[x]['heel'][f]); h0 = hip(x, f, 0.); r = (leg[x]['L1'] + leg[x]['L2']) * np.cos(np.radians(3.)); lim[f] = min(lim[f], A_[2] + max(.02, r * r - np.sum((h0 - A_)[:2] ** 2)) ** .5 - h0[2])
        low = np.maximum(0, z - lim); wide_ = np.array([low[max(0, f - 1):f + 2].max() for f in range(n)]); k_ = np.exp(-.5 * (np.arange(-4, 5) / 1.5) ** 2); z = z - np.maximum(low, np.convolve(np.pad(wide_, 4, mode='edge'), k_ / k_.sum(), 'valid'))
        for f in range(n):      # the heel behind comes off as far as the leg asks for
            for x in 'LR':
                for _ in range(70):
                    if np.linalg.norm(hip(x, f, z[f]) - ank(x, f, foot[x]['heel'][f])) <= (leg[x]['L1'] + leg[x]['L2']) * .9985 or foot[x]['heel'][f] < 0 or foot[x]['heel'][f] > 76: break
                    foot[x]['heel'][f] += 1.
        # ---- chest, head, arms: they follow, each later than the one before
        lag = lambda y, k: np.interp(F - k, F, y); hit = np.zeros(n)
        for k in range(K): t = F - T[k]; hit += np.where(t > 0, np.exp(-t / 4.) * np.sin(np.clip(t / 7., 0, 1) * np.pi) * 1.9, 0) * np.clip(size[k], .3, 1.2)      # the blow of each contact runs up the spine
        cy = lag(M['shoulders'] * c('chest yaw') * A * np.clip(go, .3, 1.1), 1); cl = lag(-.35 * lst + 1.6 * np.cos(2 * np.pi * (ph - .30)) * A, 1); cf = M['lean'] + M['back'] + M['give'] * lag(hit, 1); nod = M['nod'] + .8 * M['give'] * lag(hit, 2.5)
        if s.halt: brake = np.interp(F - T[-2], [0, 3, 8, 15, 22, 30], [0, 1, .35, -.30, .08, 0]); cf = cf + 8 * brake; nod = nod + 6 * lag(brake, 2); tilt = tilt - 2.5 * brake
        v = dict(z=z, hf=tilt, hl=lst, ht=turn, cf=cf, cl=cl, ct=cy, hnod=nod, hyaw=.25 * cy, hroll=-.35 * lag(cl, 1)); s.XY, s.yaw0, s.foot = XY, yaw0, foot
        for i, x in enumerate('LR'):
            q = .5 * i; adv = .035; a = M['front'] + M['arms'] / 2 * c('arm front', q + adv) * A * np.clip(go, .35, 1.15); a = spring(a, 2.6, .42); e = (c('elbow', q + adv) * .5 + .5) * M['elbow'] * A * np.clip(go, .35, 1.1) + M['hang']; f = spring(a + e, 2.3 / 1. , .40); f = lag(f, .6 * float(np.mean(M['late'])) - .6); speed = np.gradient(f); fwd = np.clip((a - M['front']) / np.maximum(M['arms'], 6) * 2, -1.2, 1.2)
            v.update({'ua' + x: a, 'fa' + x: np.maximum(f, a + 4), 'uo' + x: M['out'] + 1.5 * np.abs(fwd), 'fo' + x: 2. - 9 * np.clip(fwd, -.3, 1.2) - 2, 'palm' + x: 28 + 8 * fwd, 'wrist' + x: -7 - np.clip(1.5 * M['wrist'] * lag(speed, 1.2), -16, 16), 'fist' + x: M['fist'], 'shrug' + x: M['shrug'] + 1.2 * M['give'] * lag(hit, 1.5) * -.5 + 1.0 * fwd})
        s.v = v

    def values(s, t):
        """All numbers of the figure at picture t, in the frame of the way: -y is where he goes just now."""
        F = s.F; g = lambda a: float(np.interp(t, F, a)); v = {k: g(a) for k, a in s.v.items()}; y = g(s.yaw0); R = Z(-y); o = np.array([g(s.XY[:, 0]), g(s.XY[:, 1])]); v.update(s=0., c=0.)
        for x in 'LR':
            f = s.foot[x]; q = 1 if x == 'L' else -1; p = R[:2, :2] @ (np.array([g(f['at'][:, 0]), g(f['at'][:, 1])]) - o); ft = g(f['heel']); v.update({'pinf' + x: 1., 'fs' + x: -p[1], 'fc' + x: p[0], 'fz' + x: g(f['high']), 'fy' + x: q * ((g(f['yaw']) - y + 180) % 360 - 180), 'ft' + x: ft, 'th' + x: 0., 'to' + x: 10., 'bn' + x: 10., 'ts' + x: float(np.clip(ft * .75, 0, 42)) * g(f['on'])})
        for k, c in s.more.items(): v[k] = v.get(k, 0.) + c(t)
        return v, y, o

    def pose(s, t): return B.complete(s.b, *s.bones(t))
    def bones(s, t):
        v, y, o = s.values(t); G, P = s.doll.bones(v); R = Z(y); o = np.r_[o, 0.]; return {k: R @ g for k, g in G.items()}, {k: R @ p + o for k, p in P.items()}
    def skin(s, t): G, P = s.pose(t); return B.corrected(s.b, G, P)

    def drawings(s, on=2):
        """Pictures that need a drawing: every contact, then one for every second picture; before a contact one may stay one picture only."""
        T = [q['lands'] for q in s.steps if q['lands'] <= s.until]; out = set(range(s.start, (T or [s.until])[0], on))
        for a, z in zip(T, T[1:] + [s.until + 1]): out |= set(range(a, z, on))
        return sorted(out)

    def keys(s):
        """picture -> (kind, foot, words) of contact, down, passing, up."""
        out = {}; T = [(q[1], q[0]) for q in s.plan]
        for (a, i), (z, _) in zip(T, T[1:]):
            n = ('left', 'right')[i]; o = ('left', 'right')[1 - i]
            for u, kind, w in ((0, 'contact', '%s heel touches, arms widest apart' % n), (.16, 'down', 'the %s knee gives, hips lowest, arms still on their way' % n), (.52, 'passing', 'the %s knee passes, hips ahead of the chest, forearms and hands behind' % o), (.72, 'up', 'highest, the body begins to fall onto the %s foot' % o)):
                f = int(round(a + u * (z - a)))
                if s.start <= f <= s.until: out.setdefault(f, (kind, n, w))
        return out


    def chart(s, who, because='', leaves='', view=None, head=None, on=2):
        """The timing chart: one row for every drawing; contact, down, passing and up have names, the others their share of the way of the free foot. view + head (its height in points): also where the parts are, in heads."""
        D = s.drawings(on); K = {}
        for f, k in s.keys().items(): K.setdefault(min(D, key=lambda d: (abs(d - f), d)), k)
        rows = []; k_ = sorted(k for k in K if K[k][0] != 'passing' and k not in (D[0], D[-1])); word = dict(contact='contact', down='key', passing='breakdown', up='extreme'); o = None
        for d in D:
            b = next((k for k in k_ if k > d), None); a = max([k for k in k_ if k < d], default=None); r = dict(at=d - s.start)
            if d in K and d not in (D[0], D[-1]): r['is'], r['name'] = word[K[d][0]], K[d][2]
            elif d == D[0]: r['is'], r['name'] = 'start', K[d][2] if d in K else 'in the middle of a step'
            elif d == D[-1]: r['is'], r['name'] = 'rest', 'stands' if s.halt else 'walks on'
            else: r['is'] = 'between'
            if r['is'] in ('between', 'breakdown'):
                lo, hi = (a if a is not None else D[0]), (b if b is not None else D[-1]); r['share'] = round(float((d - lo) / max(hi - lo, 1)), 2)
            if view is not None:
                P = s.pose(d)[1]; q = view(np.stack([P[n] for n in ('head', 'neck01', 'root', 'wrist.L', 'wrist.R', 'toes.L', 'toes.R')]))[:, :2]; o = view(s.b and np.r_[s.way.at(0.), 0.][None])[0, :2] if o is None else o; r['points'] = {n: [round(float(v), 2) for v in (p - o) / head] for n, p in zip(('head', 'chest', 'hips', 'left hand', 'right hand', 'left foot', 'right foot'), q)}
            rows.append(r)
        rows[-1]['hold'] = 12
        return dict(who=who, kind='walk', because=because, leaves=leaves, leads='hips', follows=dict(chest=1, arm=2, head=3, hand=4, hair=5, cloth=4), stops=dict(hips=0, chest=3, head=5, arm=9, hand=12, hair=12, cloth=8), walk=dict(mood=s.words if isinstance(s.words, (str, tuple, list)) else 'own', stop=s.stop, steps=s.steps),
                    contacts=[dict(at=a['lands'] - s.start + 2, part='%s foot' % a['foot'], on='ground', until=int(min(s.steps[i + 2]['lands'] - .8 * (s.steps[i + 2]['lands'] - s.steps[i + 1]['lands']) - 1 if i + 2 < len(s.steps) else s.until, s.until)) - s.start) for i, a in enumerate(s.steps) if a['lands'] + 4 <= s.until], drawings=rows)


def from_chart(c, body, start=0, until=None, **more):
    """A chart with one line "walk" -> the walk: {"who": "ann", "kind": "walk", "walk": {"mood": "tired", "way": [[0, 0], [1, -5]], "at": 4, "changes": [[40, "hurried"], [90, "stop"]]}}. "steps": [["left", 4, 0.0], ["right", 18, 0.7], ...] (foot, picture, metres on the way) if an animator has set them by hand."""
    w = {k: v for k, v in c['walk'].items() if k in ('mood', 'way', 'at', 'first', 'changes', 'steps', 'gap', 'more')}; return Walk(body, start=start, until=until or c.get('until', 96), **{**w, **more})


def self_keys(f):
    """Height of the hips over one step: contact, lowest, passing, highest, contact. f: more = the fall is steeper and the lift slower."""
    top = float(np.clip(.66 + .06 * f, .6, .80)); low = .16; return [0, .07, low, .30, .50, top, .86, 1.], [.42, .16, 0., .26 / f ** .5, .80, 1., .82, .42]
def ankle_(l, at, high, yaw, heel):
    flat = Z(yaw); piv = l['ball'] * [0, 1, 1] if heel > 0 else np.array([0, l['heel'], -l['up']]); return np.r_[at, high + l['up']] + flat @ piv - flat @ X(heel) @ piv


def sheet(out, moods=None, who='man', on=None):
    """One page: for each mood contact, down, passing, up from the side, then the same from the front, and the steps in numbers."""
    import cv2, bodies, ink, greyman
    b = B.Body(**bodies.person(who, bodies.TYPES[who]), locked=True); rows = []
    for m in moods or MOODS:
        w = Walk(b, mood=m, until=60); T = [q['lands'] for q in w.steps]; pick = [f for f in sorted(w.keys()) if T[1] <= f <= T[2]][:4]; c = []
        for yaw in (90, 24):
            for t in pick:
                G, P = w.pose(t); a = np.radians(yaw); o = np.r_[P['root'][:2], 0]; f = np.array([-np.sin(a), np.cos(a), 0]); r = np.array([np.cos(a), np.sin(a), 0]); v = ink.View(o - f * 6.5 + [0, 0, 1.], r, (0, 0, 1), f, 940, 105, 170); im = np.full((330, 210, 3), 212, 'u1'); im[int(v(o[None])[0, 1]):] = 190; c.append(greyman.face_marks(greyman.paint(im, b, B.corrected(b, G, P), v), G, P, b, v))
        i = np.hstack(c); cv2.putText(i, '%s: a step %d pictures, %d cm' % (m, T[2] - T[1], round(100 * (w.steps[2]['far'] - w.steps[1]['far']))), (8, 20), 0, .55, (20, 20, 20), 1, cv2.LINE_AA); rows.append(i)
    cv2.imwrite(out, np.vstack(rows), [1, 88])


if __name__ == '__main__':
    if sys.argv[1:2] == ['sheet']: sheet(sys.argv[2], sys.argv[3:] or None)
    else: print(__doc__)
