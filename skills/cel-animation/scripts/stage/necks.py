"""THE NECK of everybody: one column from under the jaw and behind the ear down into the collar, one form with head and shoulders. wardrobe.py calls it for every drawing.

What is drawn: the skin; the shadow of the chin, one flat piece; a line on both sides, from the jaw or the hair into the collar, or in one curve over the trapezius to the shoulder;
one short line for the tendon when the head is turned, one for the throat when it is lifted. The collar is drawn in until a finger fits between.

    o.necks = False or dict(wide=.46)     o: the outfit of wardrobe.person(look). False: the bare skin of the body as before; wide: width in heights of the head
    necks.ends(o, st, view)               {'chin', 'neck_l', 'neck_r'}: where its outline meets the collar or the shoulders, for joints.json of swarm.py
    necks.seat(b, G, P)                   the head at most a quarter of a head in front of the pit of the neck
    python necks.py sheet OUT.jpg [WORD] [old]      four people, eight positions. Look at it after every change

Width in heights of the head (crown to chin), measured on the body itself: women and old people .38 to .50, men .49 to .58. Skin between chin and collar: references/arms-and-hands.md."""
import sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path: sys.path.insert(0, str(HERE))
import body as B, ink
from body import PARTS, unit

FINGER = .014      # as much air is there between neck and collar (m)


def measure(o):
    """What never changes: the points of the skin that carry the neck, its width, the height of the head."""
    if hasattr(o, 'neck_'): return o.neck_
    b = o.b; V = b.V; g = b.H / 1.8; m = b.marks; H = float(V[m['crown']][2] - V[m['chin']][2]); N = b.J['neck01']; part = np.zeros(len(V), bool); part[np.unique(b.faces[np.isin(b.face_part, [PARTS.index('neck'), PARTS.index('torso')])])] = True
    z0 = N[2] + .022 * g; i = np.nonzero(part & (np.abs(V[:, 2] - z0) < .010 * g) & (np.hypot(V[:, 0], V[:, 1] - N[1]) < .10 * g))[0]; mid = np.array([0, (V[i, 1].max() + V[i, 1].min()) / 2, z0]); rx = float(np.abs(V[i, 0]).max())
    look = getattr(o, 'look', {}) or {}; who = look.get('body') or {}
    try: import bodies; who = {**(bodies.TYPES.get(who.get('who')) or {}), **who}
    except Exception: pass
    fem, old = str(who.get('sex', 'm'))[:1] in 'fw', (who.get('age') or 30) > 58; lo, hi = ((.38, .44) if old else (.40, .45)) if fem else (.44, .50) if old else (.49, .58); s = getattr(o, 'necks', True); wide = s['wide'] if isinstance(s, dict) and 'wide' in s else float(np.clip(2 * rx / H, lo, hi))
    ring = []      # sixteen points of the skin round the foot of the neck: pit of the neck, trapezius, seventh vertebra
    r_ = lambda a: np.interp(abs(a), [0, 50, 90, 130, 180], [.070, .085, .098, .088, .072]) * g; X = V - mid; an = np.degrees(np.arctan2(X[:, 0], -X[:, 1])); far = np.hypot(X[:, 0], X[:, 1])
    for a in np.arange(-180, 180, 22.5):
        d = np.abs((an - a + 180) % 360 - 180); top_ = np.interp(abs(a), [0, 45, 90, 180], [-.045, -.020, .020, .005]) * g; c = np.nonzero(part & (d < 16) & (np.abs(far - r_(a)) < .018 * g) & (X[:, 2] < top_))[0]
        ring.append(int(c[np.argmax(V[c, 2] - .6 * np.abs(far[c] - r_(a)) - .0004 * g * d[c])]) if len(c) else int(np.argmin(np.where(part, d / 40 * .1 * g + np.abs(far - r_(a)), 9))))
    o.neck_ = dict(H=H, foot=i, ring=np.array(ring), angles=np.arange(-180, 180, 22.5), wide=wide, fem=fem, old=old, chin=V[m['chin']] - b.pivot['head'], crown=V[m['crown']] - b.pivot['head'], g=g); return o.neck_


def plan(o, st, view):
    """The neck in points of the sheet: a, b its upper corners, a_, b_ where the column ends, A, B where its sides come to the shoulders, front: the edge of the skin over the breast bone."""
    m = measure(o); G, P, V = st['G'], st['P'], st['V']; C = V[m['foot']].mean(0); c = view(C[None])[0]; px = float(np.linalg.norm(np.diff(view(np.array([C, C + view.R[0] * .1]))[:, :2], axis=0))) * 10; H = m['H'] * px
    R = G['head']; T = P['head'] + R @ (m['chin'] + np.array([0, .41, .17]) * m['H']); t = view(T[None])[0, :2]; u = c[:2] - t; u = u / (np.linalg.norm(u) + 1e-9); e = np.array([-u[1], u[0]]); w = half(m, R, view) * H; a, b = t + e * w, t - e * w      # the ellipse of the column under the skull, two fifths of a head behind the chin: so it leans forward like the neck joints
    f = view((P['head'] + R @ m['chin'])[None])[0, :2]
    if (f - t) @ e < 0: a, b = b, a      # a: on the side of the chin
    mid = (a + b) / 2; u = c[:2] - mid; L = float(np.linalg.norm(u)); u = u / (L + 1e-9) if L > .12 * H else np.array([0, 1.]); e = np.array([-u[1], u[0]]); e = e if (a - b) @ e > 0 else -e; w = max(half(m, G['spine01'], view) * H, .46 * abs(float((a - b) @ e))); a_, b_ = c[:2] + e * w, c[:2] - e * w
    r = view(V[m['ring']]); s = (r[:, :2] - c[:2]) @ e; i, j = int(s.argmax()), int(s.argmin()); near = r[:, 2] < np.median(r[:, 2]) + 1e-6; order = np.argsort(-s); front = r[order][near[order]][:, :2]
    return dict(a=a, b=b, a_=a_, b_=b_, A=r[i, :2] if s[i] > w else a_ + u * .3 * H, B=r[j, :2] if s[j] < -w else b_ + u * .3 * H, front=front, H=H, L=L, u=u, e=e, w=w, m=m)


def half(m, R, view):
    """Half the width of the column in heights of the head, seen from here; a neck is .82 as deep as it is wide."""
    d = R.T @ view.R[0]; d = d[:2] / (np.linalg.norm(d[:2]) + 1e-9); return m['wide'] / 2 * float(np.hypot(d[0], .82 * d[1]))


def sides(q):
    """The two lines, each from the head to the shoulder: straight down, a little narrower in the middle, then out over the trapezius in one curve."""
    H, u, e = q['H'], q['u'], q['e']
    def one(p, p_, S, s):
        t = np.linspace(0, 1, 9)[:, None]; k = (1 - t) ** 2 * p + 2 * t * (1 - t) * ((p + p_) / 2 - e * s * .026 * H) + t * t * p_; l = float(np.linalg.norm(S - p_))
        if l < .04 * H: return k, k
        d = p_ - k[-2]; d = d / (np.linalg.norm(d) + 1e-9); c = p_ + d * min(.45 * l, .16 * H); v = (1 - t) ** 2 * p_ + 2 * t * (1 - t) * c + t * t * S; return np.concatenate([k, v[1:]]), k
    return one(q['a'], q['a_'], q['A'], 1), one(q['b'], q['b_'], q['B'], -1)


def angles(st):
    """How far the head is turned (+ to the own left) and lifted against the trunk, in degrees."""
    R = np.asarray(st['G']['spine01'])[:3, :3].T @ np.asarray(st['G']['head'])[:3, :3]; f = R @ [0, -1., 0]; return float(np.degrees(np.arctan2(f[0], -f[1]))), float(np.degrees(np.arcsin(np.clip(f[2], -1, 1))))


def paints(o, st, view, w, tone=('f0c9ac', 'b98e7e'), skin=()):
    """-> what wardrobe.one paints, from the skin to the lines. skin: the old paints of the skin; below the shoulders (neckline, breast bone) they stay."""
    import skia as sk
    q = plan(o, st, view); (A, _), (B_, _) = sides(q); H, u, e, m = q['H'], q['u'], q['e'], q['m']; a, b = q['a'], q['b']
    def path(p, shut=True): k = sk.Path(); k.addPoly([sk.Point(*map(float, x)) for x in p], shut); return k
    up = u * .07 * H; low = q['front'] + u * .16 * H if len(q['front']) > 1 else np.array([q['a_'], q['b_']]) + u * .3 * H; top = lambda p, k, s: (lambda d, t: (1 - t) ** 2 * (p - u * .24 * H - e * s * .15 * H) + 2 * t * (1 - t) * (p - d * .10 * H) + t * t * p)((k[1] - k[0]) / (np.linalg.norm(k[1] - k[0]) + 1e-9), np.linspace(0, 1, 7)[:-1, None])      # above its corners the column goes on into the skull in one curve: no step under the ear
    body = path([a + (b - a) * .32 - up, *top(a, A, 1), *A, *low, *B_[::-1], *top(b, B_, -1)[::-1], b + (a - b) * .32 - up])
    out = []
    def join(p, q): return sk.Op(p, q, sk.PathOp.kUnion_PathOp) or p
    old = [r[1] for r in skin if r[0] == 'fill']
    for k in old: body = join(body, k)      # the head is made from the body, so its own neck fits; the column fills what is missing
    body = sk.Simplify(body) or body; out.append(('fill', body, tone[0]))
    turn, lift = angles(st); facing = float((np.asarray(st['G']['head'])[:3, :3] @ [0, -1., 0]) @ -view.R[2]); L = q['L']; reach = float(np.interp(lift, [-30, 0, 25, 45], [.62, .48, .30, .16])) * H
    if facing > -.25:      # the shadow of the chin; seen from behind there is none
        at = lambda x, y: a + (b - a) * x + u * min(y * L, y * reach); out.append(('clip', body, path([a - u * .3 * H + e * .1 * H, at(-.10, .30), at(.12, .62), at(.40, 1.02), at(.62, 1.30), at(.86, 1.16), at(1.14, .98), b - u * .3 * H - e * .1 * H]), tone[1]))
    else: out.append(('clip', body, path([a - u * .3 * H + e * .1 * H, a + u * .10 * H + e * .1 * H, (a + b) / 2 + u * .16 * H, b + u * .10 * H - e * .1 * H, b - u * .3 * H - e * .1 * H]), tone[1]))
    G, P, V = st['G'], st['P'], st['V']; ring, an = V[m['ring']], m['angles']; pit = ring[int(np.argmin(np.abs(an)))]
    if abs(turn) > 22:      # the tendon of the other side stands out, from behind the ear to the pit of the neck
        s = -np.sign(turn); R = np.asarray(G['head'])[:3, :3]; top = P['head'] + R @ (m['chin'] + np.array([s * .27, .46, .16]) * m['H']); foot_ = pit + np.asarray(G['spine01'])[:3, :3] @ np.array([s * .020, 0, .012]) * m['g']; n = unit(np.cross(foot_ - top, np.asarray(G['spine01'])[:3, :3] @ [s, 0, 0]) * s * -1); k = min(1., (abs(turn) - 22) / 25)
        if float(unit((top + foot_) / 2 - V[m['foot']].mean(0)) @ -view.R[2]) > .15:
            t = np.linspace(.90 - .48 * k, .90, 7)[:, None]; l = view(top + (foot_ - top) * t)[:, :2]; l = l + e * np.sign((l.mean(0) - (q['a_'] + q['b_']) / 2) @ e) * .012 * H * np.sin(np.pi * (t - t[0]) / (t[-1] - t[0] + 1e-9)); out.append(('clip', body, ink.brush(l, w * .35, w * .95, 1.4), ink.INK))
    if lift > 14 and facing > -.2:      # the throat
        k = min(1., (lift - 14) / 18); c = a + (b - a) * (.24 if abs(half(m, G['head'], view) / m['wide'] * 2 - 1) > .06 else .5) + u * .56 * L; l = np.array([c - e * .055 * H * k, c + u * .022 * H, c + e * .055 * H * k]); out.append(('clip', body, ink.brush(ink.through(l, 7), w * .5, w * .9, 1.4), ink.INK))
    out.append(('line', body, w)); return out


def ends(o, st, view):
    """Chin, and where the outline of the neck meets the collar or the shoulders (left and right in the picture): points of the sheet, for joints.json."""
    q = plan(o, st, view); (_, k), (_, l) = sides(q); p = sorted([k[-1], l[-1]], key=lambda v: v[0]); chin = view((st['P']['head'] + st['G']['head'] @ q['m']['chin'])[None])[0, :2]
    return {n: [round(float(x), 1) for x in v] for n, v in (('chin', chin), ('neck_l', p[0]), ('neck_r', p[1]))}


def close(o, st, air=FINGER):
    """The collar comes to the neck: cloth that stands further away than a finger is drawn in, down to the shoulders where it lies as before. -> a new state"""
    m = measure(o); V = st['V']; C = V[m['foot']].mean(0); R = np.asarray(st['G']['neck01'])[:3, :3]; up = unit(R @ [0, 0, 1.]); r0 = m['wide'] / 2 * m['H']; new = dict(st)
    for g in o.garments:
        n = g['name']
        if n in ('mantle', 'low', 'skirt') or n not in st or g.get('open_collar'): continue
        X = st[n]; h = (X - C) @ up; d = X - C - h[:, None] * up; r = np.linalg.norm(d, axis=1); near = (h > -.045 * m['g']) & (r < .125 * m['g']) & (h < .12 * m['g'])
        if near.sum() < 12: continue
        top = near & (h > np.percentile(h[near], 70)); far = float(np.percentile(r[top], 60))
        if far <= r0 + air + .002 or 'collar' not in n and far > r0 + .045 * m['g']: continue      # (a wide neckline stays wide)
        by = min(far - r0 - air, .022 * m['g'])      # everything moves by the same way: a collar keeps its form
        k = (np.interp(h / m['g'], [-.11, -.05], [0, 1]) if 'collar' in n else np.interp(h / m['g'], [-.045, -.005], [0, 1])) * np.clip((.150 * m['g'] - r) / (.045 * m['g']), 0, 1); new[n] = X - d / (r[:, None] + 1e-9) * np.minimum(by * k, .9 * r)[:, None]
    return new


def seat(b, G, P, most=.25):
    """The head goes forward by at most a quarter of a head in front of the pit of the neck; what is more, the neck takes back. -> P (a new one)"""
    H = float(b.V[b.marks['crown']][2] - b.V[b.marks['chin']][2]); R = np.asarray(G['spine01'])[:3, :3]; rest = b.pivot['head'] - b.pivot['neck01']; now = R.T @ (P['head'] - P['neck01']); go = -(now[1] - rest[1]) - most * H
    if go <= 0: return P
    P = dict(P); d = R @ np.array([0, go, 0]); [P.__setitem__(n, P[n] + d * k) for n, k in (('neck02', .33), ('neck03', .66)) if n in P]; [P.__setitem__(n, P[n] + d) for n in P if n in ('head', 'jaw') or n.startswith('eye')]; return P


def put(ops, o, st, view, w, done, first, skin):
    """Called by the wardrobe at the end of a drawing. ops: its paints; done: [(piece, from, to)] in them, after the `first` ones. The old neck goes, the new one comes to the same place, under collar and head."""
    at = {q.name: (q, i + first, j + first) for q, i, j in done}
    if 'neck' in at: q, i, j = at['neck']; tone = q.tone
    else: i = j = min([a for n, (_, a, _) in at.items() if n in ('belt', 'collar', 'top', 'coat', 'coatcollar')] or [len(ops)]); tone = skin
    old = ops[i:j]; ops[i:j] = paints(o, st, view, w, tone if tone[1] else (tone[0], skin[1]), old); return old      # (kept, so that their ids stay theirs: Sheet.names)


# ---------------------------------------------------------------- the sheet of necks
VIEWS = [('front', 0, {}), ('three quarters', 40, {}), ('profile', 90, {}), ('from behind', 180, {}), ('turned to the side', 15, dict(turn=58)), ('looks up', 32, dict(nod=-34)), ('looks down', 32, dict(nod=32)), ('leans in', 62, dict(lean=26))]
PEOPLE = [('strong man, shirt', dict(body=dict(who='strong man'), hair=dict(style='short', colour='4a3428'), top=dict(kind='shirt', colour='dfe3e6'))), ('man, T-shirt', dict(body=dict(who='man'), hair=dict(style='short', colour='4a3428'), top=dict(kind='tshirt', colour='6f8f7a'))),
          ('woman, T-shirt', dict(body=dict(who='woman'), hair=dict(style='bun', colour='5a3324'), top=dict(kind='tshirt', colour='c98f4e'))), ('old man, shirt', dict(body=dict(who='old man'), hair=dict(style='rim', colour='b9b4ae'), top=dict(kind='shirt', colour='8fa3b5')))]


def shown(look, az, more, size=300, old=False):
    """One neck: the picture, and its joints in points of the picture."""
    import cv2, skia as sk, pose, wardrobe as Wd
    o, k = Wd.person(look); o.necks = False if old else getattr(o, 'necks', True)
    p = pose.Person(o.b, {'pose': 'stand', 'head': {n: v for n, v in more.items() if n in ('turn', 'nod')}, **({'spine': {'bend': more['lean']}} if 'lean' in more else {}), 'left arm': dict(front=2, out=9, bend=10), 'right arm': dict(front=2, out=9, bend=10)}); st = Wd.still(o, p, 1)
    a = np.radians(az); fwd, right = np.array([-np.sin(a), np.cos(a), 0.]), np.array([np.cos(a), np.sin(a), 0.]); H = measure(o)['H']; K = 2; C = st['P']['neck01'] + [0, 0, .07]; view = ink.View(C - fwd * 5, right, (0, 0, 1.), fwd, .30 * size * K / H * 5, size * K / 2, size * K * .54)
    p = Wd.draw(k, st, view, size * K, size * K, K, pen=1.5); s = sk.Surface.MakeRasterN32Premul(size * K, size * K); c = s.getCanvas(); c.clear(0xffb0c0c8); p(c); im = s.makeImageSnapshot().toarray(colorType=sk.ColorType.kBGRA_8888_ColorType)[..., :3]
    q = {n: np.array(v) / K for n, v in ends(o, st, view).items()}; q['hair_top'] = view((st['P']['head'] + st['G']['head'] @ measure(o)['crown'])[None])[0, :2] / K; return cv2.resize(im, (size, size), interpolation=cv2.INTER_AREA), q


def sheet(out, word='', old=False):
    import cv2
    rows = [np.hstack([cv2.putText(shown(look, az, more, old=old)[0].copy(), name + ', ' + v, (6, 16), 0, .42, (0, 0, 0), 1, 16) for v, az, more in VIEWS]) for name, look in PEOPLE if word in name]; cv2.imwrite(str(out), np.vstack(rows), [1, 90]); print(out)


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if x != 'old']
    if len(a) < 2 or a[0] != 'sheet': print(__doc__); sys.exit(2)
    sheet(a[1], ' '.join(a[2:]), 'old' in sys.argv)
