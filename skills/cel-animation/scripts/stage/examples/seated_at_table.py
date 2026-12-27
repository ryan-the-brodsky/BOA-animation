"""People at a table, right in height. Seat 45 cm and table 75 cm, bar stool 75 cm and counter 105 cm, and a man who has just stood up. Each from in front at 1.5 m and from eye level."""

HOUSE = dict(light=dict(sun='left front', height=48))


def top(name, high, wide, deep, y, thick=.04):
    """A table top with four legs; high = the upper side, y = the edge on the side of the people."""
    t = [dict(name=name, box=(wide, deep, thick), at=(0, y - deep / 2, high - thick))]
    return t + [dict(name=name + ' leg %d' % i, box=(.05, .05, high - thick), at=(a * (wide / 2 - .06), y - deep / 2 + b * (deep / 2 - .06))) for i, (a, b) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1)))]


def chair(n, x, y, high=.45, back=.42):
    c = [dict(name='seat %d' % n, box=(.42, .42, .04), at=(x, y, high - .04))] + ([dict(name='back %d' % n, box=(.40, .03, back), at=(x, y + .235, high + .04))] if back else [])
    return c + [dict(name='chair leg %d%d' % (n, i), box=(.035, .035, high - .04), at=(x + a * .18, y + b * .18)) for i, (a, b) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1)))]


def sitter(who, x, seat, table, edge, **more):
    """Both forearms on the table: the elbow lies just behind the edge, the hands meet in the middle."""
    p = {'who': who, 'at': (x, .05), 'pose': 'sit', 'on': seat}
    for s, c in (('left', 1), ('right', -1)): p[s + ' arm'] = dict(on=(x + c * .27, edge - .02, table), toward=(-c * .55, -.83, 0), palm=82)
    p.update(more); return p


def from_two_sides(name, people, things, middle, eyes):
    return {name + '-front': dict(people=people, things=things, camera=dict(at=(0, -4.3, 1.5), to=(0, 0, middle), lens=48), **HOUSE),
            name + '-eye-level': dict(people=people, things=things, camera=dict(at=(-1.5, -3.6, eyes), to=(0, -.1, eyes - .22), lens=48), **HOUSE)}


low = [sitter('man', -.42, .45, .75, -.18, look='camera'), sitter('woman', .42, .45, .75, -.18, look=('man', 'nose bridge'))]
high = [dict(sitter('man', -.42, .75, 1.05, -.18, look=(1.2, -2.5, 1.3)), **{'left foot': dict(to=(-.29, -.26, .30)), 'right foot': dict(to=(-.55, -.26, .30))}),
        dict(sitter('woman', .42, .75, 1.05, -.18, look=('man', 'nose bridge')), **{'left foot': dict(to=(.55, -.26, .30)), 'right foot': dict(to=(.29, -.26, .30))})]
up = [{'who': 'man', 'at': (0, .10), 'pose': 'stand', 'hips': dict(tilt=26, shift=(-.02, -.09)), 'spine': dict(bend=16, lean=-5, twist=5), 'head': dict(nod=-20), 'look': (.8, -4, 1.5), 'soft': 16,
       'right hand': dict(to=(-.30, -.38, .75), shape='flat', palm='down', fingers=(.15, -1, 0), elbow='back out'), 'left arm': dict(front=2, out=14, bend=30)}]

scenes = {}
scenes.update(from_two_sides('table', low, top('table', .75, 1.9, .8, -.18) + chair(1, -.42, .05) + chair(2, .42, .05), .85, 1.2))
scenes.update(from_two_sides('counter', high, top('counter', 1.05, 1.9, .5, -.18) + [dict(name='foot rail', cylinder=(.04, 1.6), along='right', at=(-.8, -.32, .28))] + chair(1, -.42, .05, .75, 0) + chair(2, .42, .05, .75, 0), 1.0, 1.5))
scenes.update(from_two_sides('stood-up', up, top('table', .75, 1.9, .8, -.18) + chair(1, .05, .62), .95, 1.62))
