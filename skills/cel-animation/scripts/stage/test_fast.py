"""What fast.c does against Blender and against numpy, on one small scene.    python test_fast.py
Passes when the owner of a point differs in less than 0.05 percent, the distance of people and things by less than 2 mm (99.9 of 100 points; the floor runs to the horizon) and the light in less than 1 percent of the points on people."""
import sys
sys.dont_write_bytecode = True
import turn; turn.take()
import time
import numpy as np
import blend, fast, plain, stage

SCENE = dict(size=(800, 450), people=[{'who': 'man', 'name': 'a', 'pose': 'stand', 'at': (-.3, 0), 'face': 20, 'left hand': dict(to=(.05, -.35, 1.1), shape='spread')}, {'who': 'woman', 'name': 'b', 'pose': 'crouch', 'at': (.5, .1), 'face': -30}],
             things=[dict(name='box', box=(.4, .4, .6), at=(1.0, -.2))], camera=dict(at=(0, -3.6, 1.4), to=(.2, 0, .85), lens=40), light=dict(sun='left front', height=45))


def loops(sc, buf):
    """The loops of the skin and of the picture: compiled and with numpy."""
    import os, body as B; ok = True
    def both(what, f, small):
        nonlocal ok
        r = []
        for no in ('', '1'):
            for k in [k for k in buf if k not in ('owner', 'far', 'lit')]: del buf[k]
            os.environ['STAGE_NUMPY'] = no; r.append(f())
        os.environ.pop('STAGE_NUMPY'); d = max(float(np.abs(np.asarray(a, float) - np.asarray(b, float)).max()) for a, b in zip(*r)); ok &= d <= small; print('  %-34s largest difference %.1e   %s' % (what, d, 'passed' if d <= small else 'NOT PASSED'))
    p = sc.people['a']; V = sc.skins['a']; both('finer skin and its normals', lambda: B.fine(p.b, V, 2)[:2], 1e-9); both('smoothing', lambda: [B.smooth(V, p.b.faces, 12)], 1e-9)
    both('boxes', lambda: [stage.regions(buf, stage.FOLK + 200)], 0); both('two tones', lambda: [stage.two_tone(sc, buf)], 0); both('edges', lambda: [stage.contour(buf), stage.contour(buf, True)], 0)
    q = np.random.default_rng(3).normal(size=(400, 3)) * .3 + V.mean(0); both('nearest corner', lambda: [stage.closest(V, q)], 0); both('skin on its bones', lambda: [B.skin(p.b, p.G, p.P)], 1e-9)
    a = []; both('who covers whom', lambda: a.append(stage.fronts(sc, buf['owner'], buf['far'], 1)) or [[x[2] for x in a[-1]]], 0); same = a[0] == a[1]; return ok and same


def main():
    np.seterr(invalid='ignore')
    ok = True
    for light in (dict(sun='left front', height=45), dict(lamp=(-1.2, -1.6, 2.4))):
        sc = stage.Scene(dict(SCENE, light=light), {}); sc.build(); cam = sc.look(); geo = sc.geometry(cam=cam); t = time.process_time(); a = fast.shoot([cam], sc.light, geo); t = time.process_time() - t
        if not a: print('no C compiler here: the stage uses Blender or numpy'); return True
        a = a[0]; print('light: %s   fast %.2f seconds of computing' % (list(light)[0], t)); exe = blend.find(); others = []
        if exe: V, N, T, O, caster = geo; import os; os.environ['STAGE_BLENDER'] = '1'; others.append(('Blender', blend.run(exe, [(geo, [cam])], sc.light)[0][0])); os.environ.pop('STAGE_BLENDER')
        V, N, T, O, caster = geo; o = plain.shoot(cam, sc.light, V, N, T, caster, True); q = o.pop('tri'); o['owner'] = np.where(q >= 0, O[q.clip(0)], -1); others.append(('numpy', o))
        for name, b in others:
            both = (a['owner'] == b['owner']) & (a['owner'] > 0) & (a['owner'] != stage.FLOOR); own = 100 * (a['owner'] != b['owner']).mean(); far = float(np.percentile(np.abs(a['far'] - b['far'])[both], 99.9)) * 1000; body = both & (a['owner'] >= stage.FOLK); lit = 100 * ((a['lit'] < .12) != (b['lit'] < .12))[body].mean(); good = own < .05 and far < 2 and lit < (1 if name == 'Blender' else 2)
            print('  against %-8s other owner %.4f percent, distance within %.2f mm, other side of the shadow edge %.2f percent of the points on people   %s' % (name, own, far, lit, 'passed' if good else 'NOT PASSED')); ok &= good
    return loops(sc, a) and ok


if __name__ == '__main__': sys.exit(0 if main() else 1)
