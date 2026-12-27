"""give.py: how a hand gets to the end of an arm. (Its size: a hand is .75 to .80 of the face in this style; 1.12 to 1.2 times the posed hand looks right in a waist shot.)"""
from body import *
from parts import new
from fan import fan_hand
import handwork as HW, inked as INK
from grown import grown, has

GIVEN = None                                                                                                   # rulers/look.py lays a list here: every hand that is drawn at the end of an arm
NATURAL = dict(fan_point=90, point=90)                                                                         # drawings of hands whose fingers point to the left; all others stand upright


def edge(b, side):
    """The hand is turned just past its edge: from the palm its thumb would be drawn on the wrong side of the picture. Then one draws the back."""
    import grasp, where; HS = where.ruler('handside')
    q = HS.numbers(b, side); return grasp.seen(b, side) < 0 and q['clear'] > HS.CLEAR and q['along'] < .80 and bool(grasp.placed(b, side, False)[2]) != (q['thumb'] > 0)


def give(c, b, P, side, limb, dark, what, size=None, turn=0, **k):
    """One hand at the end of a painted forearm. limb, dark: what wear.bare_arm or coats.wrist_limb returned. what:
    'inked'            the hand of the posed body itself, its fingers where the figure put them: the first choice
    'fan', 'fan_point'      an open and a closed fan, held from the side that the arm really shows (grasp.py)
    a name in handwork.POSES or BLOCKS       a drawn hand (offer, point, rest, fist, pinch, dish ...); handside.py asks whether the arm can show that side
    a name in hands.py                       a hand with its thing: cup, fan_open; clasp, two hands in each other
    a function f(c, b, P, side, limb, dark, **k)      a hand that only one picture needs
    size: times the posed hand (None: 1.2 for an inked one, 1.12 for a drawn one). glove: a colour of the palette."""
    if GIVEN is not None: GIVEN.append(dict(b=b, who=b.who, side=side, what='own' if callable(what) else what, inked=what in ('grown', 'palm', 'inked', 'fan', 'fan_point', 'baton') and new('ink') and has(b, side) and not k.get('over')))
    if callable(what): return what(c, b, P, side, limb, dark, **k)
    if what in HW.POSES or what in HW.BLOCKS: return HW.give(c, b, P, side, limb, dark, what, size or 1.12, turn, **{a: v for a, v in k.items() if a in ('flip', 'kind', 'glove', 'mix', 'thing', 'front')})
    if what in ('grown', 'palm', 'inked') and new('ink') and has(b, side) and not k.get('over'): return INK.inked(c, b, P, side, limb, dark, **{a: v for a, v in dict(k, size=k.get('grow', size or 1.2)).items() if a in ('size', 'kind', 'glove', 'nails', 'thing')})
    if what in ('grown', 'palm') and new('hands') and has(b, side) and not k.get('over') and (q := HW.choose(b, side)): return HW.give(c, b, P, side, limb, dark, q[0], size or 1.12, turn, flip=q[1], squash=q[2], **{a: v for a, v in k.items() if a in ('kind', 'glove')})
    if what == 'grown' and has(b, side): return grown(c, b, P, side, limb, dark, **{a: v for a, v in dict(k, size=k.get('grow', size or 1.25)).items() if a in ('size', 'kind', 'glove', 'nails', 'open', 'close', 'thumb', 'over', 'front')})
    if what in ('fan', 'fan_point', 'baton') and new('ink') and new('ifan') and has(b, side): return (INK.fan_hold if what == 'fan' else INK.baton)(c, b, P, side, limb, dark, **{a: v for a, v in dict(k, size=k.get('grow', size or 1.2)).items() if a in ('size', 'kind', 'glove', 'turn', 'lean', 'wide', 'radius', 'tip', 'swing')})
    if what in ('fan_point', 'baton') and new('hands') and new('fanback'):
        import grasp
        if new('slim') or grasp.seen(b, side) < -.3: return grasp.baton(c, b, P, side, limb, dark, size=size or 1.12, swing=k.get('swing', 0.), kind=k.get('kind', 'woman'), glove=k.get('glove'), back=grasp.seen(b, side) < -.3 or new('slim') and edge(b, side))      # until the slim grip only where the arm shows the back of the hand; one lady, one grip
    if what in ('fan_point', 'baton') and new('hands'): W_ = np.array(b.d['hands'][side + ' hand']['wrist'], float); f_, t_ = (b.at(W_ + .1 * np.array(b.d['hands'][side + ' hand'][q], float)) - b.at(W_) for q in ('fingers', 'thumb_side')); return HW.with_fan(c, P, tuple(b.J[side + ' wrist']), b.u * (size or 1.12), b.hand_turn(side) + turn, bool(f_[0] * t_[1] - f_[1] * t_[0] > 0), limb, dark, k.get('kind', 'woman'), k.get('glove'), (.55 if b.mirror else -.55, -.84), swing=k.get('swing', 0.))
    if what == 'fan' and new('slim'): import grasp; return grasp.fan(c, b, P, side, limb, dark, **{a: v for a, v in dict(k, size=k.get('grow', size or 1.25)).items() if a in ('size', 'kind', 'glove', 'turn', 'lean', 'wide', 'radius', 'tip', 'back')})
    if what == 'fan': return fan_hand(c, b, P, side, limb, dark, **{a: v for a, v in dict(k, size=k.get('grow', size or 1.25)).items() if a in ('size', 'kind', 'glove', 'turn', 'lean', 'wide', 'radius', 'tip')})
    if what == 'grown': what = 'palm'
    k.pop('grow', None)
    s, t = b.u * (size or 1.12), b.hand_turn(side) + NATURAL.get(what, 0) + turn; at = tuple(b.J[side + ' wrist']) if what != 'fan_open' else HA.on('fan_open', 'wrist', b.J[side + ' wrist'], s, t)
    where.USES.add(f'hands.py:{what}')
    with armed(limb, dark): getattr(HA, what)(c, P, at=at, size=s, turn=t, **k)


def behind_the_other(b):
    """'left', 'right' or None: does one forearm with its hand lie behind the other forearm in the picture, clearly farther away and not near the face?"""
    J, D = {s: [np.asarray(b.J[f'{s} {k}'], float)[:2] for k in ('elbow', 'wrist')] for s in ('left', 'right')}, {s: b.far((b.J3[s + ' elbow'] + b.J3[s + ' wrist']) / 2) for s in ('left', 'right')}; f, n = ('left', 'right') if D['left'] > D['right'] else ('right', 'left')
    if D[f] - D[n] < .08 or float(np.linalg.norm(b.J3[f + ' wrist'] - b.J3['head middle'] if 'head middle' in b.J3 else b.J3[f + ' wrist'] - b.J3['spine top'])) < .34: return None
    a, z = J[n]; v = z - a; l = max(1e-6, float(v @ v)); q = J[f][1]; t = float(np.clip((q - a) @ v / l, 0, 1)); return f if np.hypot(*(q - a - v * t)) < .11 * b.m1 else None


def on_floor(c, b, wide=.27, deep=.13, out=.55, dark=.34, feet=False):
    """What ties a figure to the parquet: a dark spot under the soles and the soft shadow towards us, for the light comes in through the windows behind. feet: as wide as somebody stands whose feet are seen."""
    H = b.J3['hips middle'] * (1, 1, 0); f = b.c['fwd'] * (1, 1, 0); f /= np.linalg.norm(f); r = b.c['right']
    if feet: Q = np.array([b.T3[f'{s} {p}'][0] * (1, 1, 0) for s in ('left', 'right') for p in ('heel', 'toe')]); x, y = Q @ r, Q @ f; H = H + r * ((x.min() + x.max()) / 2 - H @ r) + f * ((y.min() + y.max()) / 2 - H @ f); wide, deep = (x.max() - x.min()) / 2 + .08, (y.max() - y.min()) / 2 + .05
    e = lambda w, d, o: skia.Path().addPoly([skia.Point(*map(float, b.at(H + r * w * math.cos(a) - f * (o + d * math.sin(a))))) for a in np.linspace(0, 2 * math.pi, 40)], True)
    for k, a, s in ((e(wide * 1.15, out * .62, out * .5), dark * .5, 9), (e(wide, deep, 0), dark, 5)): c.drawPath(k, skia.Paint(AntiAlias=True, Color=col('#3a2c3c', a), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, s)))
