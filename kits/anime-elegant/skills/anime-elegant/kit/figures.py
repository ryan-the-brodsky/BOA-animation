"""figures.py: a posed person, dressed, in the order in which the parts have to be painted. The order is the hard part: which arm lies behind the gown, when a hand comes to its arm, what the head covers.

    res = poses(scene); b = Body(res, 'lady'); P = Pal(ladies.LADY, 'room')
    lady(c, b, P, hands=dict(left=dict(what='inked')))            a gown with short sleeves; bare arms, or gloves=True
    lady_sits(c, b, P, ...)       the pose is 'sit'               lady_from_behind(c, b, P)
    gentleman(c, b, P, hands=...)  tail coat, waistcoat, breeches; sits, too            gentleman_from_behind(c, b, P)
    demo_people.py shows them all

c paints in points of a frame of 1920 x 1080. Who faces the right of the picture is posed with Body(..., mirror=True) and drawn inside `with body.mirrored(c)`.
head: a function head(c, P, **face), as ladies.head or gentlemen.head; whatever is left over (look, open, mouth, brow) goes to it. hands: {'left': dict(what=...)}, the words are in give.py. The scene needs fingers=True for 'inked'."""
import functools
from give import *
from coats import *
import floor, wear, dress as DR, behind as BH, tube, cravat as CR, ladies, gentlemen
from dress import seated

tube.MODEL.setdefault('lady', ladies.M)                                                                                  # the neck begins behind the chin of the head that is worn

on_floor = lambda c, b, *_, **k: floor.stands(c, b, gown=not k.get('feet'))      # its old name, for drawings that still call it: once for each drawing, whoever asks first


def far_arm(b):
    """The arm on the far side of a body that stands turned: its shoulder is farther from us by 5 cm or more. None: both are equally near."""
    d = float(b.far(b.J3['left shoulder']) - b.far(b.J3['right shoulder'])); return None if abs(d) < .05 else 'left' if d > 0 else 'right'


def behind_her(b):
    """Which arms are painted before the gown: the far one, unless its hand comes round in front of the body."""
    f = far_arm(b)
    if f is None: return ()
    m = (b.J3['spine top'] + b.J3['hips middle']) / 2; return (f,) if b.far(b.J3[f + ' wrist']) > b.far(m) - .10 else ()


def shoes(c, b, P):
    for s in sorted(('left', 'right'), key=lambda s: -b.far(b.J3[s + ' ankle'])): shoe(c, b, s, P, buckle=False)


def lady(c, b, P, hands=None, head=None, behind=None, gloves=False, trim='gold', string=True, skirt_=None, order=('right', 'left'), sits=False, **face):
    """A gown with a high waist and short puffed sleeves. behind: arms on the far side of the body (None: behind_her finds them)."""
    B, u, H = Chest(b), b.u, dict(hands or {}); behind = behind_her(b) if behind is None else behind; m = 'long' if gloves else 'skin'

    def arm(s): sl = bare_arm(c, b, s, P, m=m); puff(c, b, s, P, trim=trim); return sl

    def hand(s, sl):
        h = dict(dict(what='inked', kind='woman'), **H.get(s, {}))
        if gloves: h.setdefault('glove', 'glove')
        if h.get('what'): give(c, b, P, s, *sl, h.pop('what'), **h)
    if not sits: floor.stands(c, b, gown=True); shoes(c, b, P)
    early = wear.under_skirt(b, behind); [hand(s, arm(s)) for s in early]
    long = None if sits else skirt(c, b, P, trim=trim, **{'knee': False, **(skirt_ or {})})
    [hand(s, arm(s)) for s in behind if s not in early]
    if sits: shoes(c, b, P); long = seated(c, b, P, trim=trim, **dict(dict(hem=.045, t0=.70), **(skirt_ or {})))
    neck(c, b, B, P); gown(c, b, B, P, trim=trim, long=long); string and pearls(c, B, P, u)
    far = behind_the_other(b) if not behind else None; order = (far, *(s for s in order if s != far)) if far else order; A = {}
    for s in order:
        if s in behind: continue
        A[s] = arm(s)
        if s == far: hand(s, A[s])                                                                                       # both arms reach out side by side: the farther one is finished with its hand before the nearer one is painted
    with b.head(c): (head or ladies.head)(c, P, **dict(face, sway=face.get('sway', 0) + b.loose))
    for s, sl in A.items(): s == far or hand(s, sl)


def lady_sits(c, b, P, **k): lady(c, b, P, sits=True, **k)


def lady_from_behind(c, b, P, edge=1, head=None, gloves=False, long=True, nape=62, **face):
    """She stands between us and the light: her colours are a step darker, and one narrow shape of light runs along the side `edge` (-1 left, 1 right). Her hands lie before her body, farther away than her back: they are not seen.
    long=False: only as far as her hips, for somebody who sits behind the back of a chair or is cut by the picture. nape: how high her bare neck goes up under the hair, in units of the head."""
    Q = Pal({}, P.light); Q.update(BH.against(P, keep=('gold', 'pearl'))); cm = b.m1 / 100
    if long: floor.stands(c, b, gown=True); shoes(c, b, Q)
    old = BH.HIPS.get(b.who); long and BH.HIPS.update({b.who: (0., -2.5, -5.)})                                              # the gown of lady_behind ends inside the skirt that is painted over it
    BH.lady_behind(c, b, Q, edge=edge, trim='gold', arm=(lambda c, b, s, P: bare_arm(c, b, s, P, m='long')) if gloves else None, nape=nape)
    if long:
        BH.HIPS.pop(b.who, None); old and BH.HIPS.update({b.who: old}); S = skirt(c, b, Q, knee=False); k = skia.Paint(Style=skia.Paint.kStroke_Style, StrokeWidth=CON * 1.3); line_ = skia.Path(); k.getFillPath(S, line_); BH.edge_light(c, pen.minus(S, line_), Q['dress+'], edge, 1.4 * cm, .2)      # the light lies inside the line
        w = b.front('trunk', .69, .012); k = [(*(p + b.up * .9 * cm), 0) for p in w[::4]] + [(*(p - b.up * .9 * cm), 0) for p in w[::-4]]; area(c, k, Q['gold']); [con(c, [(*(p + b.up * .9 * i * cm), 0) for p in w[::4]], Q['gold_'], INN, .02, .02) for i in (1, -1)]      # the band of lady_behind once more: the skirt hangs from it
    with b.head(c): (head or BH.updo_behind)(c, Q, edge=edge, sway=b.loose)


def neckcloth(c, b, P):
    """Collar, neckcloth and bow of cravat.py on this neck."""
    with on_neck(c, b, CR.PIVOT) as tl:
        T = lambda x, y: turn((x, y), b.tilt - tl, CR.PIVOT); CR.collar(c, P); b.neck_ = CR.neck(c, P, tube.MODEL.get(b.who, gentlemen.M), T, b)
        with CR.wound(c, b.neck_): CR.point_far(c, P); CR.cravat(c, P, T)
        CR.bow(c, P)


def sitting(b): return min(b.J3['left hip'][2] - b.J3['left knee'][2], b.J3['right hip'][2] - b.J3['right knee'][2]) < .20


def lap(c, b, P):
    """Breeches of somebody who sits: one tail of his coat behind him on the chair, the far leg, the seat, the near leg. No flap and no fork: those are folds of a man who stands."""
    far, near = sorted(('left', 'right'), key=lambda s: -b.far(b.J3[s + ' knee'])); i = 0 if b.J[near + ' knee'] @ b.rt > b.J[near + ' hip'] @ b.rt else 1; o = b.rt * (1 if i else -1); cm = b.m1 / 100; e = lambda t, off=.008: b.ends('trunk', t, off)[i]
    T = [(*e(.50, .020), 1), (*(e(.34) + o * 2.5 * cm), 0), (*(e(.12) + o * 5 * cm), 0), (*(e(-.10) + o * 7.5 * cm), 1), (*(e(-.16) + o * 6 * cm - b.up * .8 * cm), 1), (*(e(-.16) - o * 4 * cm), 1), (*(e(.40) - o * 6 * cm), 1)]; area(c, T, P['coat2']); con(c, T[:5], P['coat_'], CON, .02, .02)
    leg(c, b, far, P); hips(c, b, P, top=.50, contour=False); leg(c, b, near, P); low = lambda t: min(b.ends(near + ' leg', t, .010), key=lambda p: p @ b.up)
    con(c, [(*e(t), 0) for t in np.linspace(.50, -.08, 7)] + [(*e(-.18), 0), (*low(.12), 0), (*low(.40), 0)], P['breeches_'], CON, .05, .15)      # the line of the seat, on the side away from the knees, runs on under the thigh


def gentleman(c, b, P, hands=None, back=(), head=None, kind='man', hand_=1.12, **face):
    """Tail coat over a pale waistcoat, breeches, stockings, buckled shoes. back: arms that go behind the back."""
    H = dict(hands or {}); fit = dict(FIT, neckcloth=lambda c, P, B: neckcloth(c, b, P))

    def hand(s): h = dict(dict(what='inked', kind=kind, size=hand_), **H.get(s, {})); h.get('what') and give(c, b, P, s, wrist_limb(b, s), (), h.pop('what'), **h)
    floor.stands(c, b)
    if back: arms_behind(c, b, P, back, fit)
    if sitting(b): lap(c, b, P)
    else: legs(c, b, P, top=.50, waist=.47); flap(c, b, P); coat_side(c, b, P)
    tail_coat(c, b, P, hands=hand, back=back, fit=fit)
    with b.head(c, x0=14): (head or gentlemen.head)(c, P, **face)
    with on_neck(c, b, CR.PIVOT), CR.wound(c, b.neck_): CR.point_near(c, P)                                                                    # the near point of the shirt collar stands before the jaw


def gentleman_from_behind(c, b, P, edge=1, head=None, free=(), hidden=('left', 'right'), tails=True, **_):
    """free: arms that hang beside the body, so that one sees their hand. hidden: arms whose hands lie before the body."""
    Q = Pal({}, P.light); Q.update(BH.against(P, keep=('gold',))); floor.stands(c, b); BH.legs_behind(c, b, Q); BH.coat_behind(c, b, Q, edge=edge, tails=tails, free=free, hidden=tuple(s for s in hidden if s not in free))
    with b.head(c, x0=14): (head or BH.back_of_head)(c, Q, edge=edge)


