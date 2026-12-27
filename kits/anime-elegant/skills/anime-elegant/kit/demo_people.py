#!/usr/bin/env python3
"""demo_people.py OUT.png [--small]: eight posed people, a lady and a gentleman, each in three-quarter view, from behind, sitting, and with a gesture; one lady wears long gloves and holds a fan. It shows what this kit can draw, and the rulers go over it: python3 ../rulers/look.py demo_people.py

Every picture is a pose (words of Stage.md of the main skill), a palette and one call of figures.py. PICTURES[name](c) paints one of them in points of a frame of 1920 x 1080.
--small: a quarter of the size, for a self test. The first time a pose takes about 4 seconds, afterwards it is remembered."""
import functools, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
if __name__ == '__main__': import where; where.python()
from figures import *
import seat

CAM, LIGHT = dict(at=(0, -5.2, 1.0), to=(0, 0, .88), lens=50), dict(sun='left front', height=45)
CAMS = {}                                                                       # {picture: a camera of its own}
own = lambda *a: ('own', *a)
def hangs_(side, out=.24, low=.80): q = 1 if side == 'left' else -1; return {side + ' hand': dict(to=own(q * out, .06, low), at='wrist', shape='relaxed', palm='in', fingers='down', elbow='down back')}


STAND = {'pose': 'contrapposto', 'side': 'left', 'face': -28, 'spine': dict(bend=1), 'head': dict(turn=-6, nod=0, tilt=-2)}
AWAY = {'pose': 'contrapposto', 'side': 'left', 'face': 160, 'spine': dict(bend=2), 'head': dict(turn=14, nod=0)}
FAN = {'right hand': dict(to=own(-.198, .17, 1.20), hold=.03, along=(.97, 0, .25), palm=(.10, -.98, .12), elbow=own(-.37, -.08, .90))}
SIT = {'pose': 'sit', 'on': .47, 'face': -32, 'spine': dict(bend=4), 'head': dict(turn=-4, nod=3)}
POSES = {
    'lady, three-quarter view': ('lady', {**STAND, **hangs_('left', .22, .84), **hangs_('right', .22, .84)}, lady),
    'lady, from behind': ('lady', {**AWAY, 'left hand': dict(to=own(.03, .22, .98), at='wrist', shape='relaxed', palm='in', elbow=own(.30, -.02, 1.0)), 'right hand': dict(to=own(-.03, .22, .96), at='wrist', shape='relaxed', palm='in', elbow=own(-.30, -.02, 1.0))}, lady_from_behind),
    'lady, sitting': ('lady', {**SIT, 'left hand': dict(to=own(.07, .27, .66), at='wrist', shape='relaxed', palm='down', fingers=(-.7, -.6, -.2), elbow='down out'), 'right hand': dict(to=own(-.05, .29, .66), at='wrist', shape='relaxed', palm='down', fingers=(-.5, -.8, -.2), elbow='down out')}, lady_sits),
    'lady, long gloves and a fan': ('lady', {**STAND, 'face': -26, 'spine': dict(bend=-1), 'head': dict(turn=-6, nod=-2, tilt=3), 'left hand': dict(to=own(.42, .16, 1.16), at='wrist', shape='relaxed', palm=(.05, -.62, .78), fingers=(.93, -.28, .22), elbow='down back'), **FAN}, functools.partial(lady, gloves=True, hands=dict(right=dict(what='fan')), mouth='smile', look=(.5, -.1))),
    'gentleman, three-quarter view': ('gentleman', {**STAND, **hangs_('left', .27, .82), **hangs_('right', .27, .82)}, gentleman),
    'gentleman, from behind': ('gentleman', {**AWAY, 'side': 'right', **hangs_('left', .27, .82), **hangs_('right', .27, .82)}, functools.partial(gentleman_from_behind, free=('left', 'right'))),
    'gentleman, sitting': ('gentleman', {**SIT, 'face': -34, 'left hand': dict(to=own(.16, .40, .60), at='wrist', shape='relaxed', palm='down', fingers=(-.5, -.8, -.3), elbow='down out'), 'right hand': dict(to=own(-.16, .40, .60), at='wrist', shape='relaxed', palm='down', fingers=(-.5, -.8, -.3), elbow='down out')}, gentleman),
    'gentleman, a gesture': ('gentleman', {**STAND, 'side': 'right', 'spine': dict(bend=2), 'head': dict(turn=-4, nod=-1), 'left hand': dict(to=own(.36, .24, 1.24), at='wrist', shape='relaxed', palm=(.05, -.60, .80), fingers=(.90, -.36, .24), elbow='down back'), **hangs_('right', .27, .82)}, functools.partial(gentleman, mouth='half')),
}
COLOURS = dict(lady=ladies.LADY, gentleman=gentlemen.GENTLEMAN)


def body_of(name):
    who, pose, _ = POSES[name]; return Body(poses(dict(fingers=True, camera=CAMS.get(name, CAM), light=LIGHT, people=[dict(who=who, **pose)])), who)


def draw(name, c, light='room'):
    who, pose, f = POSES[name]; b, P = body_of(name), Pal(COLOURS[who], light)
    if pose['pose'] == 'sit': seat.shade(c, b, (0, .06), pose['face']); seat.chair(c, b, Pal(seat.SEAT, light), (0, .06), pose['face'])
    else: on_floor(c, b, feet=who != 'lady')
    f(c, b, P)


PICTURES = {n: functools.partial(draw, n) for n in POSES}


def ground():
    """A wall and a floor in one hue, out of focus, about .7 as bright as a face: figures have a line, the ground has none."""
    y = np.linspace(0, 1, 1080)[:, None, None]; wall, floor = np.array([.50, .53, .60]), np.array([.40, .42, .49]); g = np.where(y < .80, wall * (1.04 - .16 * y), floor * (.92 + .25 * (y - .80))); g = np.repeat(g, 1920, 1).astype(np.float32); return cv2.GaussianBlur(g, (0, 0), 22)


def main(out, small=False):
    import tempfile
    T, g = [], ground()
    with tempfile.TemporaryDirectory() as d:
        for n, f in PICTURES.items():
            im = cv2.imread(still([f], os.path.join(d, 'one.png'), g))[:, 480:1440]; im = cv2.resize(im, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA) if small else im; k = im.shape[0] / 1080
            cv2.putText(im, n, (int(30 * k), int(48 * k)), cv2.FONT_HERSHEY_SIMPLEX, .95 * k, (236, 232, 230), max(1, int(2 * k)), cv2.LINE_AA); T.append(im)
    cv2.imwrite(str(out), np.vstack([np.hstack(T[:4]), np.hstack(T[4:])])); print(out); return out


if __name__ == '__main__':
    A = [a for a in sys.argv[1:] if a != '--small']; main(A[0] if A else 'people.png', '--small' in sys.argv)
