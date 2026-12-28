"""The bodies stay what they are: python test_body.py [NUMBER OF RANDOM POSES, 200] [--who NAME] [--people FILE]
Every bone keeps its length, every joint stays in its socket, no joint loses or gains flesh when it bends, left is like right, a foot lies before its shin, nobody depends on who was made before."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.dont_write_bytecode = True
import numpy as np
import bodies, body as B, limits
from pose import Person, plain

NAMED = ['stand', 'contrapposto', 'walk', 'sit', 'kneel', 'crouch', 'all fours', 'lie on the back', 'lie on the side', 'lean back', 'lean side']
MAY = 6                                                                # percent a joint may lose or gain


def random_pose(r):
    """Angles only, all inside what a person can (limits.py)."""
    u = r.uniform; p = {'pose': 'stand', 'hips': dict(tilt=u(-15, 40), lean=u(-10, 10), turn=u(-20, 20)), 'spine': dict(bend=u(-20, 60), lean=u(-22, 22), twist=u(-30, 30)), 'head': dict(turn=u(-60, 60), nod=u(-40, 40), tilt=u(-25, 25))}
    for s in ('left ', 'right '):
        front = u(-35, 165); p[s + 'arm'] = dict(front=front, out=u(-5, 40) if front < 60 else u(-15, 60), bend=u(0, 145), turn=u(-60, 55), palm=u(-70, 75), wrist=u(-55, 60)); hip = u(-12, 105); p[s + 'leg'] = dict(own=True, front=hip, out=u(-8, 32), turn=u(-20, 30), bend=u(0, 140), foot=u(-15, 40))
    return p


def inside(b, spec):
    """The pose, or the nearest one that a person can take."""
    said, ok, p = limits.nearest(lambda s: Person(b, s), spec); return p.told if ok else {'pose': 'stand'}


def mirrored(spec):
    """The same pose seen in a mirror."""
    out = {}
    for k, v in spec.items():
        k = plain(k); k = {'left': 'right', 'right': 'left'}[k.split()[0]] + ' ' + k.split()[1] if k.startswith(('left ', 'right ')) else k
        out[k] = {a: -c if k in ('hips', 'spine', 'head') and a in ('lean', 'turn', 'twist', 'tilt') and not (k == 'hips' and a == 'tilt') else c for a, c in v.items()} if isinstance(v, dict) else v
    return out


def left_right(b, spec):
    """How far the joints of the mirrored pose are from the mirror picture of the pose (metres)."""
    p, q = Person(b, spec), Person(b, mirrored(spec)); other = lambda n: n[:-1] + {'L': 'R', 'R': 'L'}[n[-1]] if n[-2] == '.' else n
    return max(float(np.linalg.norm(p.P[n] * [-1, 1, 1] - q.P[other(n)])) for n in p.P)


def check(b, spec, patches, worst):
    p = Person(b, spec); G, P = p.G, p.P; bad = 0.
    for n in B.ORDER[1:]:
        q = B.PARENT[n]; want = P[q] + G[q] @ (b.pivot[n] - b.pivot[q]); bad = max(bad, float(np.linalg.norm(want - P[n])) if not n.startswith(('finger', 'meta')) else abs(np.linalg.norm(P[n] - P[q]) - np.linalg.norm(b.pivot[n] - b.pivot[q])))
    for m in G.values(): bad = max(bad, float(np.abs(m @ m.T - np.eye(3)).max()))
    V = p.mesh(); a = p.angles
    for name, t in patches.items():
        for s, x in t.items():
            c = 100 * (x.volume(V) / x.rest - 1); worst.setdefault(name, []).append((c, dict(a['arm.' + s] if name in ('shoulder', 'elbow', 'wrist') else a['leg.' + s]), spec, s))
    return bad, p


def backwards(b):
    """Legs set by angles, from a straight knee to a folded one: which feet point behind the shin?"""
    out = []
    for bend in (5, 60, 88, 90, 92, 112, 150):
        for leg, e in (('left leg', '.L'), ('right leg', '.R')):
            p = Person(b, {'pose': 'stand', leg: dict(own=True, front=80, bend=bend)}); v = p.P['toes' + e] - p.P['foot' + e]
            if v @ (p.G['lowerleg01' + e] @ [0, -1., 0]) < .5 * np.linalg.norm(v): out.append('%s at %d degrees' % (leg, bend))
    return out


def one_leg(b):
    """Whoever stands on one leg, and nobody has said more than that: the trunk answers the hips, the pit of the neck stands over the inner ankle of the leg that carries. At attention (answer 0) neither tilts. What is wrong with that, in words"""
    out = []; up = lambda p, n: 100 * float(p.G[n][2, 0])                 # per cent by which his left side stands higher
    for side, q, e in (('left', 1, '.L'), ('right', -1, '.R')):
        p, a = (Person(b, {'pose': 'contrapposto', 'side': side, 'spine': dict(bend=4), **k}) for k in ({}, dict(answer=0))); h, c = q * up(p, 'root'), q * up(p, 'spine01'); off = 100 * float(p.P['neck01'][0] - p.P['foot' + e][0]) * q + 2.2 * p.k
        if not (h > 8 and c < -3): out.append('on his %s leg the hips tilt by %.0f and the shoulders by %.0f per cent, not against each other' % (side, h, c))
        if abs(off) > 1.: out.append('on his %s leg the pit of the neck stands %.1f cm beside the ankle' % (side, off))
        if abs(up(a, 'root')) > .5 or abs(up(a, 'spine01')) > .5: out.append('at attention he is not straight')
    return out


def room():
    """The room of the stage: 130 things, a lamp in its own shade, a crop, a search that gives up. What is wrong, in words"""
    import contextlib, io, tempfile, time; from pathlib import Path; import stage as G; out = []; cam = dict(camera=dict(at=(0, -4, 1.4), to=(0, 0, 1), lens=40))
    def seen(d, **k):
        sc = G.Scene({**cam, **d}, {}); sc.build(); c = sc.look(); b = G.shoot([c], sc.light, sc.geometry(cam=c))[0]; return sc, c, b
    posts = [dict(name='post %d' % i, box=(.05, .05, .8), at=((i % 40 - 20) * .12, 2 + i // 40 * .3)) for i in range(130)]; sc, c, b = seen(dict(people=[dict(who='man')], things=posts))
    if {G.name(sc, o) for o in range(1, 131)} != {p['name'] for p in posts} or G.name(sc, G.FOLK) != "man's " + G.plain(B.PARTS[0]) or not (b['owner'] >= G.FOLK).any(): out.append('130 things are not told apart from people')
    lamp = dict(people=[dict(who='woman', at=(.5, 0))], light=dict(lamp=(-.4, -.3, 1.55))); dark = lambda *T: float(G.dark(seen(dict(lamp, things=list(T)))[2], .12).mean()); bare, shade, wall = dark(), dark(dict(name='lamp', box=(.2, .2, .3), at=(-.4, -.3, 1.4))), dark(dict(name='chest', box=(1.2, .9, 1.7), at=(-.4, -.3)))
    if abs(shade - bare) > .05 or wall < bare + .2: out.append('a lamp in its own shade: %.2f of the picture is dark, %.2f without the shade, %.2f inside a chest' % (shade, bare, wall))
    bad = {'who': 'woman', 'left hand': dict(to=('own', .2, .4, 1.3), shape='flat', palm='up', fingers='back', elbow='up')}; old = limits.LONG, limits.ENOUGH; text = io.StringIO()
    try:
        limits.LONG, limits.ENOUGH = -2, -1; b = B.Body(name='woman', locked=True, **bodies.TYPES['woman'])
        with contextlib.redirect_stdout(text): said, ok, _ = limits.nearest(lambda s: Person(b, s), bad, who='her')
        if ok or 'looking for the nearest pose that works for her' not in text.getvalue(): out.append('a search that takes too long says nothing or does not end')
    finally: limits.LONG, limits.ENOUGH = old
    with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()) as text:
        import cv2; _, n = G.glance(dict(cam, people=[bad], crop=(400, 0, 1200, 900)), Path(d), 'x', {}); im = cv2.imread(d + '/x-try.jpg')
    if not n or 'joint' not in text.getvalue() or im is None or abs(im.shape[1] / im.shape[0] - 800 / 900) > .01: out.append('--try does not name the joint, or does not cut the picture')
    return out


def order(names=('man', 'boy of 6', 'heavy woman')):
    """The same body, whoever was made before it in the same program."""
    seen = {}
    for row in (names, names[::-1]):
        B.NETS.clear(); [B.DATA.pop(k, None) for k in ('marks', 'below')]
        for n in row: b = B.Body(name=n, locked=True, **bodies.TYPES[n]); seen.setdefault(n, []).append((b.V, b.faces, B.fine(b, b.V, 1)[0]))
    return all(np.array_equal(x, y) for a, b in seen.values() for x, y in zip(a, b))


def main():
    a = sys.argv[1:]; n = int(a[0]) if a and a[0].isdigit() else 200; only = a[a.index('--who') + 1] if '--who' in a else None; r = np.random.default_rng(7); ok = True
    known = bodies.TYPES; same = order(); ok &= same; print('the same body in every order: ' + ('yes' if same else 'NO'))
    behind = backwards(B.Body(name='man', locked=True, **bodies.TYPES['man'])); ok &= not behind; print('every foot lies before its shin: ' + ('NO, ' + ', '.join(behind) if behind else 'yes'))
    leans = [w for n in ('man', 'heavy woman', 'boy of 6') for w in one_leg(B.Body(name=n, locked=True, **bodies.TYPES[n]))]; ok &= not leans; print('on one leg the trunk answers the hips: ' + ('NO, ' + '; '.join(leans) if leans else 'yes'))
    wrong = room(); ok &= not wrong; print('many things, a lamp, a crop, a search that ends: ' + ('NO, ' + '; '.join(wrong) if wrong else 'yes'))
    if '--people' in a: import runpy; known = {k: bodies.person(k, v) for k, v in runpy.run_path(a[a.index('--people') + 1])['PEOPLE'].items()}
    for who, t in known.items():
        if only and who != only: continue
        b = B.Body(name=who, locked=True, **t); patches = b.patches(); worst = {}; bad = 0.
        for q in NAMED: bad = max(bad, check(b, {'pose': q}, patches, worst)[0])
        for _ in range(n if only or who in ('man', 'woman') else max(12, n // 10)): bad = max(bad, check(b, inside(b, random_pose(r)), patches, worst)[0])
        both = max(left_right(b, inside(b, random_pose(r))) for _ in range(6)); line = '%-16s bones and sockets %.4f mm | left against right %.4f mm' % (who, bad * 1000, both * 1000); ok &= bad < 1e-4 and both < 1e-4
        for k, v in worst.items():
            c = np.array([x[0] for x in v]); line += ' | %s %+.1f..%+.1f' % (k, c.min(), c.max()); ok &= np.abs(c).max() <= MAY
        print(line, flush=True)
        if only:
            for k, v in worst.items():
                for x in sorted(v, key=lambda x: -abs(x[0]))[:3]: print('   ', k, x[3], '%+.1f %%' % x[0], {i: round(float(j)) for i, j in x[1].items()})
    print('passed' if ok else 'NOT PASSED'); return ok


if __name__ == '__main__': sys.exit(0 if main() else 1)
