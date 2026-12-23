"""Getting up from a chair, behind a table and free, a hand on the knee; and sitting down. 24 pictures a second, a drawing on every second one."""

SUN = dict(sun='left front', height=48)


def chair(y, back, moves):
    """A chair; moves = {picture: how far it has gone back}."""
    parts = [dict(name='seat', box=(.42, .42, .04), at=(0, y, .41)), dict(name='chair back', box=(.40, .03, .42), at=(0, y + .235, .49))]
    parts += [dict(name='chair leg %d' % i, box=(.035, .035, .41), at=(a * .18, y + b * .18, 0)) for i, (a, b) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1)))]
    return [dict(p, moves={f: dict(at=(p['at'][0], p['at'][1] + g, p['at'][2])) for f, g in moves.items()}) for p in parts]


def table(edge, high=.75, wide=1.5, deep=.75):
    return [dict(name='table', box=(wide, deep, .04), at=(0, edge - deep / 2, high - .04))] + [dict(name='table leg %d' % i, box=(.05, .05, high - .04), at=(a * (wide / 2 - .06), edge - deep / 2 + b * (deep / 2 - .06))) for i, (a, b) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1)))]


def flat(x, y, elbow='back out', z=.75): return dict(to=(x, y, z), shape='flat', palm='down', fingers=(-1.7 * x, -1, 0), elbow=elbow)


def knee(s, elbow='out back'):
    """Palm on the knee, the fingers over the edge."""
    return {s + ' hand': dict(to=s + ' knee', off=(0, -.05, .02), shape='relaxed', fingers='forward forward down down in', elbow=elbow)}


def feet(y, z=None): return {'left foot': dict(to=(.13, y), toe=10), 'right foot': dict(to=(-.13, y if z is None else z), toe=14)}


rest = {s + ' arm': dict(on=(c * .29, -.20, .75), toward=(-c * .62, -.78, 0), palm=82) for s, c in (('left', 1), ('right', -1))}
free = {'left arm': dict(front=4, out=8, bend=16), 'right arm': dict(front=0, out=10, bend=22)}

def thigh(s): return {s + ' hand': dict(to=s + ' thigh', off=(0, .10, 0), shape='relaxed', elbow='out back')}


# The two hands never do the same at the same time: one lies nearer and flat, the other wide at the edge, and it lets go sooner; free, one is on the knee and one on the thigh, and each has its own times (`late`).
behind = {'who': 'man', 'face': 0, 'moves': {
    1: dict(rest, pose='sit', at=(0, .05), look=(0, -4, 1.2)),                                                                                        # sits, forearms on the table
    7: dict({'right arm': rest['right arm'], 'left hand': flat(.24, -.27)}, **feet(-.24, -.02), pose='sit', at=(0, .13), look=(.2, -4, 1.1), late=dict(left=1)),        # the left hand pushes the chair back, the right foot comes first
    14: dict({'right hand': flat(-.37, -.23, 'out back'), 'left hand': flat(.24, -.27)}, **feet(-.05, -.02), pose='sit', at=(0, .24), hips=dict(tilt=-2), spine=dict(bend=10, twist=4), look=(0, -4, 1.2), late=dict(right=2)),
    23: dict({'right hand': flat(-.37, -.23, 'out back'), 'left hand': flat(.24, -.27)}, **feet(-.05, -.02), pose='sit', at=(0, .20), hips=dict(tilt=24), spine=dict(bend=18, twist=3), look=(0, -3, .8)),                # leans: the head comes over the toes, still on the seat
    29: dict({'right hand': flat(-.37, -.23, 'out back'), 'left hand': flat(.24, -.27)}, **feet(-.05, -.02), pose='stand', at=(.01, .14), hips=dict(tilt=37, up=.65), spine=dict(bend=18, twist=3), look=(0, -3, .8)),      # the hips have left the seat
    36: dict({'right arm': dict(front=14, out=32, bend=100), 'left hand': flat(.24, -.27)}, **feet(-.05, -.02), pose='stand', at=(.02, .07), hips=dict(tilt=27, up=.83), spine=dict(bend=16), look=(0, -4, 1.2), late=dict(left=1, right=-2)),   # half up, only the left hand still pushes
    47: dict(free, **feet(-.05, -.02), pose='stand', at=(0, .0), hips=dict(tilt=3), spine=dict(bend=1), look=(0, -4, 1.6), late=dict(left=1))}}           # stands

alone = {'who': 'man', 'face': 0, 'moves': {
    1: dict(feet(-.36, -.33), pose='sit', at=(0, .05), look=(0, -4, 1.3)),                                                                            # sits, hands on the thighs
    7: dict(knee('right'), **thigh('left'), **feet(-.36, -.22), pose='sit', at=(0, .05), hips=dict(tilt=-5), spine=dict(bend=16), look=(-.3, -4, 1.1), late=dict(left=3)),   # the right foot goes back, the right hand to the knee
    13: dict(knee('right'), **thigh('left'), **feet(-.27, -.22), pose='sit', at=(0, .05), hips=dict(tilt=4), spine=dict(bend=16), look=(0, -4, 1.1)),   # then the left foot, the left hand stays on the thigh
    21: dict(knee('right'), **thigh('left'), **feet(-.27, -.22), pose='sit', at=(0, .02), hips=dict(tilt=30), spine=dict(bend=22, twist=-3), look=(0, -3, .7)),   # leans: the head comes over the toes
    27: dict(knee('right'), **{'left arm': dict(front=34, out=30, bend=62)}, **feet(-.27, -.22), pose='stand', at=(-.01, -.06), hips=dict(tilt=42, up=.65), spine=dict(bend=20, twist=-3), look=(0, -3, .7)),   # the hips have left the seat, the left hand has let go
    35: dict({'left arm': dict(front=30, out=14, bend=30), 'right arm': dict(front=26, out=12, bend=44)}, **feet(-.27, -.22), pose='stand', at=(-.01, -.14), hips=dict(tilt=31, up=.83), spine=dict(bend=18), look=(0, -4, 1.1), late=dict(right=2)),   # half up, the right hand leaves the knee last
    45: dict(free, **feet(-.27, -.22), pose='stand', at=(0, -.23), hips=dict(tilt=3), spine=dict(bend=1), look=(0, -4, 1.6), late=dict(right=1))}}                 # stands

down = {'who': 'man', 'face': 0, 'moves': {
    1: dict(free, **feet(-.22, -.27), pose='stand', at=(0, -.22), hips=dict(tilt=3), spine=dict(bend=1), look=(0, -4, 1.6)),                            # stands, the calves almost touch the chair
    13: dict({'left arm': dict(front=30, out=14, bend=26), 'right arm': dict(front=10, out=16, bend=30)}, **feet(-.22, -.27), pose='stand', at=(.01, -.13), hips=dict(tilt=31, up=.85), spine=dict(bend=17), look=(0, -3, .9)),   # the hips go back, the head comes forward
    21: dict(knee('left'), **{'right arm': dict(front=36, out=28, bend=66)}, **feet(-.22, -.27), pose='stand', at=(.01, -.03), hips=dict(tilt=38, up=.64), spine=dict(bend=22, twist=3), look=(0, -3, .8)),   # just above the seat: the left hand has the knee, the right one comes after it
    27: dict(knee('left'), **thigh('right'), **feet(-.22, -.27), pose='sit', at=(0, .03), hips=dict(tilt=28), spine=dict(bend=22, twist=3), look=(0, -3, .9)),   # sits, still leaning forward
    39: dict(feet(-.22, -.27), pose='sit', at=(0, .05), look=(0, -4, 1.3), late=dict(right=1))}}                                                         # the trunk comes up last

camera = dict(at=(-3.7, -3.3, 1.45), to=(0, -.05, .95), lens=48)
scenes = {'behind-a-table': dict(people=[behind], things=table(-.18) + chair(.05, .235, {1: 0, 14: .19, 27: .19, 36: .30}), camera=camera, light=SUN),
          'hand-on-the-knee': dict(people=[alone], things=chair(.05, .235, {1: 0}), camera=camera, light=SUN),
          'sits-down': dict(people=[down], things=chair(.05, .235, {1: 0}), camera=camera, light=SUN)}
