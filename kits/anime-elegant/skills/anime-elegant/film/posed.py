"""posed.py: a shot with posed people. It says where the camera stands, who stands where, what each hand does and when, and in which order they are painted. The posable figure of the main plugin takes the poses, the pen draws over it.

    import posed; from posed import own
    posed.SHOTS['talk'] = dict(cam=dict(at=(0, -3.4, 1.45), to=(0, 0, 1.42), lens=58), order=('gentleman', 'lady'),
        people=[{'who': 'gentleman', 'at': (-.42, .05), 'moves': {1: LISTENS, 30: LEANS_IN}}, {'who': 'lady', 'at': (.40, 0), **STANDS}],
        lady=dict(mirror=True, hands=dict(right=dict(what='fan'))), gentleman=dict(back=('left',)))
    @cut('103', sec('B1') + .8, [('B1', .3)], 'He leans in')
    def _(C): C.ground(place('salon', 'wall', blur=5)); posed.shoot(C, 'talk', gentleman_mouth=C.lips('B1'))

cam      metres and millimetres, as in Stage.md of the main skill; x to the right, y away from us, z up. order: who is painted first; the last one stands before all others
people   a pose in the words of Stage.md, or 'moves': {picture: pose}: the picture is the ACCENT, on which the hand arrives. timesheet.py chooses how many of the movements happen; `sheet` says it by hand, `theatre`: True allows twice as many
NAME     how this person is drawn: mirror (looks to the right), hands, back ..., everything that posed() in cast/NAME.py knows; draw='behind': another function of that file; stark='why': the hard light of a villain (facelight.py). A value may be a function of the picture (from 1)
light    the light of the shot as one shape with a hard edge, on the wall (on_wall(ground, light)) and on the people: kit/shade.py
open     True: open ground in the sun. Everybody throws his own outline on it (kit/floor.py); in a room everybody has a soft shade under his feet, by himself
A state that begins with a name goes to that head: lady_mouth, gentleman_open ...

cast/NAME.py has draw() for the portrait and posed(c, b, P, **k) for the whole figure, and BASE, the colours of both."""
import importlib, parts
from body import *
import floor, shade, lively, timesheet, where
from living import alive
from shade import on_wall

SHOTS, LIGHT = {}, dict(sun='left front', height=45)
own = lambda *p: ('own', *p)


def hangs(side, out=.24, low=.82):
    """An arm that hangs"""
    q = 1 if side == 'left' else -1; return {side + ' hand': dict(to=own(q * out, .06, low), at='wrist', shape='relaxed', palm='in', fingers='down', elbow='down back')}


def bodies(shot, pic=1):
    d = SHOTS[shot]; [importlib.import_module(p['who']) for p in d['people'] if where.source(p['who'])]      # somebody's own file says what body he has (skull.person), and it is needed before he stands
    res = poses(dict(people=d['people'], camera=d['cam'], light=LIGHT, fingers=True)); return {w: Body(res, w, pic, mirror=d.get(w, {}).get('mirror', False)) for w in d['order']}


def draw(c, light='room', shot='', pic=1, **states):
    """One picture of the shot, in points of the frame with the middle at 0,0: C.figure(draw, at=(960, 540), scale=1.0, shot=..., pic=...)"""
    d, B = SHOTS[shot], bodies(shot, pic); c.save(); c.translate(-960, -540)
    with floor.under_the_sky() if d.get('open') else contextlib.nullcontext():
        for w in d['order']:                                                                                                # before the first person is painted: the shade of one must not lie across the feet of another
            with mirrored(c) if B[w].mirror else contextlib.nullcontext(): floor.stands(c, B[w], gown=(getattr(importlib.import_module(w), 'M', None) or {}).get('sex') == 'woman')
    c.restore()
    with shade.on_people(c, d.get('light'), people=[B[w] for w in d['order']]):
        c.save(); c.translate(-960, -540)
        for w in d['order']:
            m = importlib.import_module(w); k = {a: v(pic) if callable(v) else v for a, v in d.get(w, {}).items() if a != 'mirror'}; k.update({a[len(w) + 1:]: v for a, v in states.items() if a.startswith(w + '_') and v is not None}); b = B[w]; f = k.pop('draw', 'posed'); parts.STARK = bool(k.pop('stark', None)); where.USES.update((f'{w}.py:{f}', f'{w}.py:BASE'))
            try:
                with mirrored(c) if b.mirror else contextlib.nullcontext(): getattr(m, f)(c, b, Pal(m.BASE, light), **k)
            finally: parts.STARK = False
        c.restore()


def feet_seen(d):
    """Does one of these people stand in the picture with his feet? Then the room behind him is sharp (cut.py)"""
    a, to = (np.array(d['cam'][k], float) for k in ('at', 'to')); f = unit(to - a); r = unit(np.cross(f, (0, 0, 1.))); u = np.cross(r, f); k = d['cam'].get('lens', 50) / 36 * 1920; P = [np.array([*p.get('at', (0, 0))[:2], 0.]) - a for p in d['people']]
    return any((z := float(p @ f)) > .3 and abs(k * float(p @ r) / z) < 960 and k * float(p @ u) / z > -540 for p in P)


def shoot(C, shot, **states):
    import cut as K; d = SHOTS[shot]; C.whole |= feet_seen(d); [importlib.import_module(p['who']) for p in d['people'] if where.source(p['who'])]
    for p in d['people']:                                                                                               # the first time: everybody's moves go on one sheet
        if isinstance(p.get('moves'), dict): lively.ACTS['posed', shot, p['who']] = ((lambda m, n, w: lambda: alive(m, n, seed=f'{shot} {w}'))(p['moves'], C.n, p['who']), None)
    if d.get('sheet'): timesheet.HAND['posed', shot] = d['sheet']
    if d.get('theatre'): timesheet.THEATRE.add(('posed', shot))
    if any(isinstance(p.get('moves'), dict) for p in d['people']): lively.enliven('posed', {shot: d})
    K.USES.add(f'posed.py:SHOTS[{shot}]'); C.figure(draw, at=(960, 540), scale=1.0, blink=None, rim=False, hold=1, shot=shot, pic=lively.beat(SHOTS, shot) or 1, **states)
