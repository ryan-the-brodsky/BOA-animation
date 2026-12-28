"""Ten o'clock. Somebody who is brave everywhere except before one door. The room is calm; only his name comes in like a drum."""
from stage import *
import posed
from posed import own, hangs

WARM = (-4, 1, '#ffd9a0', .45)                                                                  # the edge of light that the fire throws on whoever stands before it


def evening(C, dark=.16): C.photo(glow=.20, dark=dark, rim=WARM)


@cut('101', sec('N1') + 1.0, [('N1', .5)], 'A room in the evening. The clock on the mantelpiece says ten. "He was to come at eight."')
def _(C): C.ground(place('salon', 'mantel')); C.camera((0, 1.0, 960, 540), (C.n, 1.10, 1010, 470), ease='lin'); evening(C)


@cut('102', sec('A1') + .8, [('A1', .35)], '"It is ten, Mister Ashe." She does not look at the clock.',
     detail='the eyes: she looks past the clock', folds='none: one sees her only to the collarbone')
def _(C):
    C.ground(place('salon', 'window', blur=9)); C.figure('lady', '34', at=(1080, 440), scale=2.7, mouth=C.lips('A1', calm='small'), look=(-1.2, .1), open=.82, brow=(-6, 2), blink=[4]); evening(C)


@cut('103', 2.3, [], 'His name, like a drum: brave, as a rule.',
     detail='the brows: he is brave, and they say so', folds=dict(shoulder='he comes in with one shoulder first'))
def _(C):
    C.ground(G('burst', colours=('#3d5b7c', '#27405c', '#c9a35e', '#f3e3bd'), at=(1240, 430)), hold=2); C.figure('gentleman', '34', at=(1240, 430), scale=2.6, brow=(4, -3), look=(-1.6, -.2), move=keys((0, (900, 0)), (6, (-30, 0)), (9, (0, 0)), ease='out'), blink=[34])
    C.over(card('Thomas Ashe', 'brave, as a rule'), hold=2, at=keys((4, (-1920, 0)), (11, (40, 0)), (14, (0, 0)), ease='out')); C.shake(6, 14, 8)


posed.SHOTS['door'] = dict(cam=dict(at=(0, -3.6, 1.44), to=(0, 0, 1.44), lens=76), order=('lady', 'gentleman'), light=dict(wall=[((-40, 640), (1960, 800), (1960, 1120), (-40, 1120)), ((-40, -40), (560, -40), (-40, 330))]),      # the lamp lights the wall behind them; the shade lies on the wall and not on the people
    people=[{'who': 'lady', 'at': (.44, .06), 'pose': 'contrapposto', 'side': 'left', 'face': -30, 'spine': dict(bend=1), 'head': dict(turn=-6, nod=1, tilt=-2), **hangs('left', .22, .84), **hangs('right', .22, .84)},
            {'who': 'gentleman', 'at': (-.22, .0), 'moves': {
                1: {'pose': 'contrapposto', 'side': 'right', 'face': 30, 'spine': dict(bend=2), 'head': dict(turn=6, nod=3), **hangs('left', .27), **hangs('right', .27)},
                30: {'pose': 'contrapposto', 'side': 'right', 'face': 24, 'spine': dict(bend=-2, twist=-6), 'head': dict(turn=10, nod=-1, tilt=3), **hangs('left', .27), 'right hand': dict(to=own(-.36, .24, 1.26), at='wrist', shape='relaxed', palm=(-.05, -.60, .80), fingers=(-.90, -.36, .24), elbow='down back')}}}],
    gentleman=dict(mirror=True, look=(-1.0, .2)), lady=dict(look=(-1.0, .1)))


@cut('104', sec('B1') + .9, [('B1', .4)], '"I walked past your door. Twice." His hand shows where, back there.',
     detail='the hand: it shows where the door is', folds=dict(elbow='his arm is bent and shows the way', waist='the coat hangs from its button', breast='her gown falls from the band under the breast'))
def _(C): C.ground(posed.on_wall(place('salon', 'wall', blur=5), posed.SHOTS['door']['light'])); posed.shoot(C, 'door', gentleman_mouth=C.lips('B1')); evening(C, .12)


@cut('105', sec('A2') + 1.0, [('A2', .5)], '"Three times. I counted." Now one sees that she has stood at the window for two hours.',
     detail='the eyes: they turn down when she says I', folds='none: one sees only her head')
def _(C):
    a = C.word('A2', 'I'); C.ground(place('salon', 'window', blur=9)); C.figure('lady', '34', at=(1010, 470), scale=3.5, mouth=C.lips('A2', calm='small', shut=lambda t: 'smile' if t > a + 24 else 'shut'), look=keys((0, (-1.2, .1)), (a, (-1.2, .1)), (a + 4, (.2, 1.4)), ease='out'), open=keys((0, .82), (a, .82), (a + 5, .62)), brow=keys((0, (-6, 2)), (a, (-6, 2)), (a + 5, (-16, 6))), blink=[a]); evening(C)


@cut('106', 2.6, [], 'He has nothing to say. He is found out, and it is not bad at all.',
     detail='the eyes: they look away, then they come back', folds=dict(shoulder='his coat hangs from the shoulder'))
def _(C):
    C.ground(place('salon', 'mantel', blur=9)); C.figure('gentleman', '34', at=(850, 430), scale=2.6, flip=True, mouth=lambda t: 'shut' if t < 30 else 'smile', look=keys((0, (-1.0, .1)), (12, (-1.0, .1)), (16, (.4, 1.5)), (34, (.4, 1.5)), (38, (-1.0, .1)), ease='out'), brow=keys((0, (-9, 3)), (12, (-9, 3)), (17, (-20, 8)), ease='out'), blink=[13, 36]); evening(C)
