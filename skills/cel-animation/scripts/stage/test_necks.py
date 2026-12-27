"""Does the neck of everybody sit as it should? Two people, three sides, a turned head. A quarter of a minute.   python3 scripts/stage/test_necks.py"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent)]; sys.dont_write_bytecode = True
if __name__ == '__main__': import right_python; right_python.go()
import numpy as np, ink, necks, pose, swarm, wardrobe
BAD = []


def ok(what, good, more=''): print(('ok    ' if good else 'WRONG ') + what + (f'   {more}' if more != '' else '')); good or BAD.append(what)


def skin(q): q = q.astype(int); return (q[..., 2] > 150) & (q[..., 2] - q[..., 0] > 35) & (q[..., 2] > q[..., 1] + 18)


def below_chin(im, q, H):
    """Heads of skin between chin and cloth, straight down in the picture."""
    x, y = (int(round(v)) for v in q['chin']); col = skin(im[y:y + int(.9 * H), x - 2:x + 3]).any(1); start = next((k for k in range(min(int(.16 * H), len(col))) if not col[k]), 0); run = 0; last = 0      # the line of the jaw first
    for k in range(start, len(col)):
        run = 0 if col[k] else run + 1; last = k if col[k] else last
        if run > 9: break
    return last / H


def step(im, q, H):
    """The largest jump of the outline at the back of the neck from one row of the picture to the next, in heads. Only as far down as the outline is skin: a collar that hugs the neck is as thick as cloth, and that is no step."""
    ground = np.abs(im.astype(int) - im[2, 2].astype(int)).sum(-1) > 40; y0, y1 = int(q['chin'][1] - .30 * H), int(max(q['neck_l'][1], q['neck_r'][1])) - 4; rows = np.array([np.nonzero(ground[y])[0].max() for y in range(y0, y1)])
    bare = [k for k, x in enumerate(rows) if skin(im[y0 + k, x - 8:x - 4]).all()]; return np.abs(np.diff(rows[:bare[-1] + 1])).max() / H if bare else 1.


def pushed(im, q, H, by=9):
    """The same picture with the old fault in it: from the middle of the neck down everything stands further back."""
    y = int(q['chin'][1] - .15 * H); out = im.copy(); out[y:] = np.roll(im[y:], by, 1); return out


wide = {}
for name, look, line in (('man', necks.PEOPLE[1][1], 'round'), ('woman', {**necks.PEOPLE[2][1], 'top': dict(kind='tshirt', colour='4a66a0')}, 'round'), ('strong man', necks.PEOPLE[0][1], 'open')):
    for view, az, more in necks.VIEWS[:2] + (necks.VIEWS[2:3] if name != 'woman' else []):
        im, q = necks.shown(look, az, more, size=600); H = float(np.linalg.norm(q['hair_top'] - q['chin'])); wide[name, view] = w = float(np.linalg.norm(q['neck_l'] - q['neck_r'])) / H
        if view == 'profile': ok(f'{name}, profile: narrower than from the front', w < .9 * wide[name, 'front'], f'{w:.2f}'); continue
        long = below_chin(im, q, H); said = swarm.neck_size({**{k: list(v) for k, v in q.items()}, 'cloth': [q['chin'][0], q['chin'][1] + long * H], 'neckline': line})
        ok(f'{name}, {view}: neither too long nor too thick for swarm.py', not said and .36 < w < .62, f'{long:.2f} heads of skin, {w:.2f} wide {said or ""}')
        if view == 'three quarters' and name != 'woman': j = step(im, q, H); ok(f'{name}, {view}: no step where the neck comes out behind the ear', j < .035, f'{j:.3f}'); j = step(pushed(im, q, H), q, H); ok(f'{name}, {view}: a neck that is set back is found', j > .035, f'{j:.3f}')
def lean():
    """Degrees by which the drawn column leans forward, seen from the side."""
    o, k = wardrobe.person(necks.PEOPLE[1][1]); st = wardrobe.still(o, pose.Person(o.b, {'pose': 'stand'}), 1); view = ink.View(st['P']['neck01'] + [5, 0, 0], np.array([0., 1, 0]), (0, 0, 1.), np.array([-1., 0, 0]), 2000, 300, 300); q = necks.plan(o, st, view); d = (q['a'] + q['b'] - q['a_'] - q['b_']) / 2; return float(np.degrees(np.arctan2(-d[0], -d[1])))


ok('from the side the neck leans forward by 10 to 22 degrees', 10 < lean() < 22, f'{lean():.0f}')
ok('a strong man has a thicker neck than a woman', wide['man', 'front'] > wide['woman', 'front'] + .05)

# a wide collar is drawn in until a finger fits, and a head that hangs forward goes back over the neck
o, k = wardrobe.person(necks.PEOPLE[0][1]); p = pose.Person(o.b, {'pose': 'stand'}); st = wardrobe.still(o, p, 1); m = necks.measure(o); C = st['V'][m['foot']].mean(0)
g = next(n for n in st if n == 'collar'); wider = {**st, g: C + (st[g] - C) * [1.25, 1.25, 1]}; room = lambda s: float(np.median(np.hypot(*(s[g] - C)[:, :2].T))); ok('a collar that stands off is drawn in', room(necks.close(o, wider)) < room(wider) - .004, f'{100 * room(wider):.1f} -> {100 * room(necks.close(o, wider)):.1f} cm')
P = dict(p.P); P['head'] = P['head'] + p.G['spine01'] @ np.array([0, -.12, 0]); ok('a head too far in front of the chest goes back', necks.seat(o.b, p.G, P)['head'][1] > P['head'][1] + .03 and necks.seat(o.b, p.G, p.P)['head'][1] == p.P['head'][1])
print('ALL GOOD' if not BAD else f'{len(BAD)} WRONG'); sys.exit(1 if BAD else 0)
