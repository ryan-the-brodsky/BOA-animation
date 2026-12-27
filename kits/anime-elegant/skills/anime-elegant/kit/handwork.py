"""handwork.py: the hands that tell something, each drawn once by hand on paper with squares (after the blind critics named a hand, a wrist or an arm in 30 of 30 remarks).

Their proportions were read off fourteen hands in television anime under a grid. They are to be drawn anew from living hands before this kit is offered to others.
  - palm and fingers are ONE outline; the lines between the fingers run down into the palm or the back, a fifth of the hand long
  - the four fingers side by side are as wide as the palm: a finger is 10 (woman) to 12 (man) hundredths of the hand's length
  - straight pieces, a corner on the knuckle, the end narrow; middle and ring finger together, index and little finger apart
  - one connected shadow with straight edges on the side away from the light, and dark wedges in the gaps
  - a bent wrist has a corner, not a curve
Units: hand upright, wrist at 0,0, thumb on the LEFT, 160 from the wrist to the tip of the middle finger. (Right hand seen from the back, left hand seen from the palm; flip for the others.)

draw(c, P, pose, at, size, turn, flip, limb, dark, kind, glove, mix, light)     give(c, b, P, side, limb, dark, pose, ...)     POSES"""
import contextlib, cv2, sys, os
from body import *
import grown as GR, whole, pen
from parts import new

KIND = dict(woman=(.90, 1.00, .52), small=(.86, 1.0, .56), man=(1.0, 1.10, .62), big=(1.06, 1.20, .68))                       # size, thickness of the fingers, how much of it is left at the end
W_ = dict(index=16.2, middle=16.8, ring=16.0, little=13.4, thumb=17.6)
F4 = ('index', 'middle', 'ring', 'little')


def J_(s): return np.array([[float(v) for v in p.split(',')] for p in s.split()])


# palm: the row round palm or back from the thumb side of the wrist to the other; fingers: knuckle, two joints, end; gaps: strokes that run from a web into the hand; creases; order: from the back to the front; back: seen from the back
POSES = dict(
    offer=dict(palm="-15,6 -17,-8 -28,-26 -35,-46 -34,-70 -31,-80! -10,-86 10,-84 30,-75! 35,-58 33,-34 25,-12 15,6",
               thumb="-14,-26 -42,-50 -58,-69 -67,-91", index="-24,-72 -34,-106 -38,-130 -37,-151", middle="-7,-78 -4,-115 1,-141 9,-161", ring="8,-77 11,-111 17,-134 27,-151", little="24,-68 38,-91 50,-106 63,-117",
               order=('little', 'ring', 'middle', 'index', 'thumb'), gaps=["-17,-86 -17,-70", "2,-98 2,-70", "18,-83 19,-64"], creases=["-34,-68 -14,-55 -4,-36 -8,-12", "33,-58 14,-55 -6,-64"], hollow="-24,-74! -4,-84 14,-82 34,-66! 34,-36 22,-14 6,-16 -3,-36!"),
    tender=dict(palm="-15,6 -17,-8 -27,-26 -33,-46 -31,-68 -27,-80! -8,-86 10,-84 27,-74! 32,-58 31,-34 24,-12 15,6",                # the same hand, the fingers in steps: the index finger straight, the others bent more and more
                thumb="-13,-27 -37,-51 -47,-73 -47,-96", index="-21,-73 -31,-107 -33,-131 -29,-152", middle="-6,-78 -4,-113 5,-136 17,-151", ring="8,-77 11,-108 22,-128 35,-140", little="22,-68 36,-88 49,-99 62,-104",
                order=('little', 'ring', 'middle', 'index', 'thumb'), gaps=["-15,-86 -15,-70", "2,-88 3,-68", "17,-82 18,-64"], creases=["-31,-66 -13,-54 -4,-36 -8,-12", "31,-58 14,-55 -4,-64"], hollow="-21,-74! -3,-84 13,-82 32,-66! 32,-36 21,-14 6,-16 -3,-36!"),
    flat=dict(palm="-14,6 -17,-10 -27,-28 -33,-50! -31,-74 -27,-88! -8,-95 10,-92 27,-81! 33,-62 31,-34 23,-10 14,6",                  # the back, fingers side by side: on the breast, on a table, on somebody's arm
              thumb="-13,-30 -40,-52 -55,-73 -60,-96", index="-20,-80 -28,-115 -31,-138 -30,-158", middle="-5,-86 -7,-122 -6,-146 -2,-165", ring="9,-84 9,-119 10,-141 14,-159", little="23,-74 34,-100 41,-117 48,-131",
              order=('thumb', 'little', 'ring', 'index', 'middle'), gaps=["-14,-112 -13,-84", "3,-113 3,-88", "18,-102 17,-80"], back=True),
    limp=dict(palm="-14,6 -17,-10 -26,-28 -31,-50! -29,-72 -25,-86! -7,-93 10,-90 26,-79! 32,-62 30,-34 23,-10 14,6",                  # the back, the fingers hang from the second joint: a hand on the brow, a hand to be kissed
              thumb="-12,-30 -35,-54 -45,-76 -45,-98", index="-19,-79 -29,-112 -28,-134 -20,-153", middle="-5,-85 -8,-120 -1,-143 11,-158", ring="8,-83 7,-115 15,-137 28,-150", little="22,-73 33,-96 44,-110 57,-118",
              order=('thumb', 'little', 'ring', 'middle', 'index'), gaps=["-14,-106 -12,-82", "3,-108 4,-86", "18,-98 18,-78"], back=True),
)
POSES.update(
    pinch=dict(palm="-14,6 -17,-10 -25,-28 -30,-48! -28,-68 -22,-80! -6,-87 10,-83 25,-72! 31,-56 29,-32 22,-10 14,6",                 # thumb and index finger hold a thin thing at HOLD, the other fingers stand away: fan, cup, card, spoon
               thumb="-12,-28 -36,-50 -48,-73 -51,-97", index="-18,-72 -31,-101 -46,-110 -57,-100", middle="-5,-79 -5,-113 -16,-133 -30,-143", ring="9,-77 15,-108 9,-131 -3,-147", little="22,-68 36,-94 38,-116 32,-135",
               order=('thumb', 'little', 'ring', 'middle', 'index'), gaps=["-13,-98 -11,-78", "4,-102 4,-80", "19,-92 18,-72"], back=True),
    point=dict(palm="-15,6 -18,-9 -28,-26 -35,-46 -35,-68 -31,-78! -12,-85 8,-84 27,-76! 36,-62 34,-36 25,-12 15,6",                  # the raised finger, seen from the palm; the others folded, the thumb across them
               thumb="-10,-22 -34,-42 -27,-62 -4,-68", index="-24,-74 -28,-111 -29,-137 -26,-160", order=('index', 'little', 'ring', 'middle', 'thumb'), gaps=[], creases=["-31,-72 -22,-76 -14,-76"], far=(.40, .26, .30, .24, .24),
               pieces=dict(middle="-13,-64 -14,-86! -9,-98! 3,-98! 7,-88 6,-62 1,-54! -8,-54!", ring="4,-62 5,-85! 10,-95! 21,-94! 25,-84 23,-60 18,-52! 9,-52!", little="21,-58 22,-78! 26,-87! 36,-84! 40,-74 37,-54 32,-47! 25,-48!")),
    fist=dict(palm="-15,6 -18,-9 -28,-26 -35,-46 -35,-68 -31,-78! -12,-85 8,-84 27,-76! 36,-62 34,-36 25,-12 15,6",
              thumb="-10,-22 -36,-42 -32,-63 -6,-70", order=('little', 'ring', 'middle', 'index', 'thumb'), gaps=[], creases=[], far=(.40, .26, .30, .24, .24),
              pieces=dict(index="-32,-62 -34,-84! -29,-97! -17,-99! -12,-88 -13,-64 -18,-56! -27,-56!", middle="-14,-64 -14,-86! -9,-99! 3,-99! 7,-88 6,-62 1,-54! -8,-54!", ring="4,-62 5,-85! 10,-96! 21,-95! 25,-84 23,-60 18,-52! 9,-52!", little="21,-58 22,-78! 26,-88! 36,-85! 40,-74 37,-54 32,-47! 25,-48!")),
    dish=dict(palm="-11,6 -14,-10 -23,-27 -22,-52 -16,-74! -3,-85 9,-79! 15,-58 15,-30 12,-8 11,6",                                 # carries something flat: turned until the fingers lie level under it, the thumb over the rim
              thumb="-3,-24 -20,-42 -37,-52 -47,-70", index="1,-74 4,-112 2,-139 -4,-163", middle="-4,-76 -3,-115 -7,-142 -14,-164", ring="-7,-72 -10,-107 -17,-132 -26,-150", little="-9,-66 -16,-93 -25,-112 -36,-123",
              order=('little', 'ring', 'middle', 'index', 'thumb'), gaps=[], creases=[]),
)
POSES['hang'] = dict(palm="-14,6 -17,-10 -25,-28 -29,-50! -27,-72 -22,-86! -6,-92 9,-88 23,-77! 28,-60 27,-34 21,-10 14,6",               # at rest: the fingers side by side, a little bent, the thumb close to them
                     thumb="-12,-28 -30,-54 -32,-79 -24,-101", index="-17,-79 -23,-112 -20,-135 -12,-153", middle="-4,-85 -6,-120 0,-143 10,-158", ring="8,-83 7,-115 14,-136 25,-149", little="19,-73 26,-97 34,-111 44,-120",
                     order=('little', 'ring', 'middle', 'index', 'thumb'), gaps=["-12,-106 -11,-82", "3,-108 3,-86", "15,-98 14,-78"])
POSES['fanhold'] = dict(palm="-15,6 -18,-9 -28,-26 -35,-46 -34,-66 -29,-77! -11,-84 9,-82 27,-73! 35,-58 33,-34 24,-12 15,6",         # the open fan rises from the hand: rivet at HOLD, the thumb along the blades, three fingers closed round the end
                        thumb="-11,-24 -35,-49 -41,-75 -34,-100", index="-22,-72 -25,-106 -23,-130 -18,-150", order=('index', 'little', 'ring', 'middle', 'thumb'), gaps=[], creases=[], far=(.40, .26, .30, .24, .24),
                        curled=True, cres=.20, folds=["-6,-78 -1,-75 4,-76"], gapfill="-8,-58! 1,-46 18,-42 30,-38! 36,-60! 20,-74 0,-78 -8,-76!",
                        pieces=dict(middle="-6,-60 -8,-80 -4,-92! 3,-97 10,-92! 12,-82 11,-60 7,-52 1,-49 -4,-52", ring="9,-58 10,-78 14,-87! 20,-91 27,-86! 29,-76 27,-56 23,-49 17,-46 11,-49", little="25,-54 26,-70 30,-78! 36,-79 41,-74! 42,-66 39,-50 35,-44 30,-42 27,-46"))
POSES['rod'] = dict(palm="-15,6 -18,-9 -28,-26 -35,-46 -35,-68 -31,-78! -12,-85 8,-84 27,-76! 36,-62 34,-36 25,-12 15,6",             # a fist round a rod that lies across the palm: closed fan, stick, reins
                    thumb="-10,-22 -38,-42 -44,-64 -30,-80", order=('little', 'ring', 'middle', 'index', 'thumb'), gaps=[], creases=[], far=(.40, .26, .30, .24, .24),
                    curled=True, cres=.20, folds=["-31,-80 -26,-77 -20,-78", "-10,-79 -4,-76 1,-77"], gapfill="-31,-60! -20,-54 -4,-49 14,-46 29,-42! 33,-66! 14,-76 -10,-80 -31,-78!",                    # the finger tips lie on the palm and have an edge there; what shows between two of them is shadow, not the rod
                    pieces=dict(index="-33,-62 -35,-82 -32,-93! -23,-99 -14,-95! -11,-84 -12,-64 -16,-55 -22,-52 -29,-55", middle="-14,-60 -14,-84 -10,-96! 0,-101 7,-96! 9,-85 7,-59 3,-51 -3,-48 -10,-51", ring="5,-58 6,-82 11,-92! 19,-95 26,-90! 28,-79 25,-56 21,-48 15,-46 9,-49", little="22,-54 24,-73 28,-82! 35,-84 40,-79! 42,-69 38,-50 34,-43 29,-41 25,-45"))
POSES['edge'] = dict(palm="-11,6 -14,-10 -23,-27 -22,-52 -16,-74! -3,-85 9,-79! 15,-58 15,-30 12,-8 11,6",                     # seen from the thumb's side: the straight back on the right, the fingers one behind the other, in steps
                     thumb="-3,-24 -17,-52 -29,-74 -43,-90", index="1,-74 2,-112 -6,-136 -18,-155", middle="-4,-76 -9,-111 -22,-132 -38,-143", ring="-7,-72 -17,-103 -33,-119 -49,-124", little="-9,-66 -23,-90 -38,-100 -52,-101",
                     order=('little', 'ring', 'middle', 'index', 'thumb'), gaps=[], creases=[])
# ---- the economical hands. Among five real frames the critics found ours 19 times in 20, and 16 times by the hand: "four little parallel loops", "the other pictures group fingers together in much simpler shapes".
POSES.update(
    s_flat=dict(palm="-14,6 -18,-10 -28,-28 -33,-50! -31,-72 -27,-84! -8,-90 10,-87 27,-76! 33,-60 31,-34 23,-10 14,6",                # the back: three fingers in one wedge, the little finger under them, the thumb apart
                thumb="-12,-28 -38,-50 -52,-70 -57,-92", order=('thumb', 'little', 'fingers'), gaps=["-7,-146 -11,-114", "11,-149 9,-127"], back=True,
                pieces=dict(fingers="-28,-74 -31,-108! -28,-131! -19,-147 -11,-149! -6,-144! 0,-158 8,-160! 12,-150! 19,-149 24,-140! 23,-110! 21,-74", little="16,-70 24,-100! 33,-121 41,-124! 42,-113 36,-90! 32,-62")),
    s_limp=dict(palm="-14,6 -18,-10 -27,-28 -32,-50! -30,-72 -26,-84! -7,-91 10,-88 26,-77! 32,-60 30,-34 23,-10 14,6",                # the same hand hanging from the second joint
                thumb="-11,-28 -34,-52 -45,-74 -46,-95", order=('thumb', 'little', 'fingers'), gaps=["-10,-140 -13,-112", "8,-147 7,-124"], back=True,
                pieces=dict(fingers="-27,-74 -32,-106! -25,-129! -14,-143 -7,-143! -3,-138! 5,-150 14,-151! 17,-141! 27,-140 32,-131! 25,-110! 20,-74", little="15,-70 25,-97! 38,-112 48,-112! 47,-102 36,-86! 31,-62")),
    s_offer=dict(palm="-15,6 -18,-8 -29,-26 -37,-46 -35,-68 -31,-78! -10,-84 10,-82 30,-73! 36,-56 33,-32 25,-11 15,6",                # the palm: the index finger apart and straight, two fingers in one shape, the little finger tucked behind
                 thumb="-14,-26 -40,-48 -54,-67 -61,-88", index="-23,-70 -32,-102 -36,-125 -36,-145", order=('little', 'pair', 'index', 'thumb'), gaps=["8,-145 3,-112"], creases=["-35,-64 -14,-53 -4,-35 -8,-13"], hollow="-24,-72! -4,-84 14,-82 35,-64! 35,-34 23,-13 6,-15 -3,-35!",
                 pieces=dict(pair="-12,-68 -10,-106! -4,-130! 5,-148 12,-149! 14,-142! 22,-142 27,-133! 23,-108! 21,-66", little="18,-64 28,-88! 38,-104 46,-107! 47,-97 39,-78! 34,-56")),
    s_edge=dict(palm="-11,6 -14,-10 -23,-27 -22,-52 -16,-74! -3,-84 9,-78! 15,-58 15,-30 12,-8 11,6",                                  # from the thumb's side: the index finger, one shape of the others behind it
                thumb="-3,-24 -17,-50 -28,-70 -42,-85", index="1,-72 3,-106 -3,-129 -14,-147", order=('others', 'index', 'thumb'), gaps=["-31,-129 -17,-108"], creases=[],
                pieces=dict(others="4,-70 -2,-104! -14,-126! -27,-137 -34,-134! -33,-127! -42,-124 -47,-116! -40,-107! -26,-92! -16,-62")),
    s_fist=dict(curled=True, palm="-15,6 -18,-9 -28,-26 -36,-46 -36,-66 -31,-76! -12,-83 8,-82 27,-74! 37,-60 35,-34 25,-12 15,6",                   # a loose fist, the palm towards us
                thumb="-10,-22 -37,-41 -34,-61 -10,-69", order=('fingers', 'thumb'), gaps=["-13,-96 -14,-74", "7,-97 6,-64"], creases=[], far=(.40, .26, .30, .24, .24),
                pieces=dict(fingers="-33,-60 -36,-82! -29,-95! -14,-97! -6,-100 7,-98! 14,-95 26,-90! 38,-78! 38,-60 31,-46! 14,-50! 8,-55! -8,-55! -14,-58! -28,-56!")),
    s_grip=dict(palm="-15,6 -19,-10 -31,-30 -36,-54 -34,-72! -16,-80 6,-81 25,-74 36,-64! 34,-40 25,-12 15,6",                          # a fist from the back, closed round cloth
                thumb="-14,-30 -40,-48 -54,-70 -53,-93", order=('thumb', 'fingers'), gaps=["-12,-103 -12,-78", "11,-101 10,-80"], back=True,
                pieces=dict(fingers="-35,-64 -38,-86! -31,-99! -13,-104! -4,-105 9,-103! 14,-100 27,-94! 39,-82! 37,-58")),
    s_hang=dict(palm="-14,6 -17,-10 -25,-28 -30,-50! -28,-72 -23,-84! -6,-91 9,-88 23,-77! 29,-60 27,-34 21,-10 14,6",                  # at rest
                thumb="-11,-28 -29,-52 -33,-76 -26,-97", order=('little', 'fingers', 'thumb'), gaps=["-4,-143 -7,-112", "12,-146 10,-124"],
                pieces=dict(fingers="-24,-74 -28,-106! -23,-131! -13,-146 -6,-146! -2,-140! 5,-153 13,-153! 16,-143! 24,-141 28,-132! 23,-108! 19,-72", little="14,-68 21,-94! 32,-111 41,-111! 40,-101 32,-84! 28,-60")),
    s_fanhold=dict(curled=True, palm="-15,6 -18,-9 -28,-26 -36,-46 -35,-65 -30,-76! -11,-83 9,-81 28,-72! 36,-58 34,-34 24,-12 15,6",
                   thumb="-11,-24 -36,-48 -43,-72 -37,-97", order=('fingers', 'thumb'), gaps=["10,-90 8,-62", "26,-84 24,-58"], creases=[], far=(.40, .26, .30, .24, .24),
                   pieces=dict(fingers="-7,-58 -10,-79! -4,-91! 8,-92! 14,-89 25,-86! 30,-80 39,-75! 43,-64 39,-48 30,-43! 16,-47! 8,-50! -2,-50!")),
)
SIMPLE = dict(offer='s_offer', tender='s_offer', flat='s_flat', limp='s_limp', edge='s_edge', fist='s_fist', grip='s_grip', hang='s_hang', fanhold='s_fanhold')
POSES['fist_side'] = dict(palm="-15,6 -18,-9 -22,-26 -24,-40! -33,-47 -38,-61 -38,-78 -33,-90! -19,-97 3,-93 19,-82! 23,-62 21,-34 15,6", order=(), gaps=[], pieces={}, far=(.30, .22, .22, .24, .30),                    # a closed hand from the side of the little finger, the back on the right: one finger rolled up, the next one shows behind it (she pulls at his cuff; the joints alone gave a knot of strokes)
                          rolls=["-24,-41 -16,-44 -11,-51 -14,-60", "-14,-60 -19,-68 -12,-72.5 3,-70", "-29,-51 -32,-64 -31.5,-77 -26,-86 -14,-90 2,-86"])
HOLD = dict(s_fanhold=(-9, -64), fanhold=(-9, -64), rod=(0, -71), pinch=(-55, -99), dish=(-31, -112), point=(-26, -160))                                                      # where the thing lies that the hand holds
BLOCKS = dict(                                                                                                        # hands whose fingers are not seen from the side: pieces drawn as rows
    grip=dict(palm="-15,6 -19,-10 -31,-30 -35,-56 -34,-74! -16,-81 6,-82 25,-75 35,-66! 34,-40 25,-12 15,6",
              pieces=dict(thumb="-26,-30 -41,-46! -47,-66 -44,-84! -36,-90 -28,-82 -30,-64 -22,-48", little="20,-62 21,-82 24,-93! 35,-92! 39,-82 37,-62", ring="3,-66 3,-90 6,-101! 20,-100! 24,-90 22,-66", middle="-16,-68 -17,-94 -13,-105! 1,-105! 5,-94 4,-68", index="-35,-66 -37,-88 -33,-99! -19,-101! -15,-92 -15,-68"),
              order=('thumb', 'little', 'ring', 'middle', 'index'), gaps=["-15,-98 -14,-66", "4,-100 4,-68", "22,-94 21,-66"], back=True),
)


def _frame(at, s, turn, flip, squash=1.):
    a = math.radians(turn); C_, S_ = math.cos(a), math.sin(a)
    def f(K): K = np.asarray([p[:2] for p in K], float) * [s, s * squash]; x = -K[:, 0] if flip else K[:, 0]; y = K[:, 1]; return np.stack([at[0] + x * C_ - y * S_, at[1] + x * S_ + y * C_], 1)
    return f


def _rows(p):
    """Every closed row of a path."""
    out, k = [], []
    for v, q in p:
        if v == skia.Path.kMove_Verb: k = [q[0]]
        elif v == skia.Path.kLine_Verb: k.append(q[1])
        elif v == skia.Path.kClose_Verb: len(k) > 2 and out.append(np.array([(a.x(), a.y()) for a in k])); k = []
        elif v == skia.Path.kDone_Verb: break
    if len(k) > 2: out.append(np.array([(a.x(), a.y()) for a in k]))
    return out


def _area(K): x, y = K[:, 0], K[:, 1]; return abs(float(np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1)))) / 2


def simple(pose, size): return SIMPLE.get(pose, pose) if new('simple') and size * 160 < 330 else pose                                   # longer than 330 points of the frame: a close-up, there every finger is drawn


def draw(c, P, pose='offer', at=(0, 0), size=1., turn=0., flip=False, limb=None, dark=(), kind='woman', glove=None, mix=None, light=(-.55, -.84), arm=120, shade=True, only=None, lines=True, thing=None, front=('thumb',), squash=1.):
    """limb: the two sides of the forearm up to the wrist, in the picture. mix: (another pose, 0..1), both with fingers."""
    if new('whole'): limb = whole.own(limb)                                                                              # forearm and hand are one skin: this hand paints the end of the arm
    pose = simple(pose, size); lit, sh, dk, ln = HA.tones(P, glove or 'skin'); D = POSES.get(pose) or BLOCKS[pose]; k, fat, tip = KIND[kind]; s = size * k; T = _frame(at, s, turn, flip, squash); L = np.array(light, float); sg = -1 if flip else 1; g = lambda f: J_(D[f])
    if mix and mix[1] > 0 and pose in POSES and not pose.startswith('s_'): E, t = POSES[mix[0]], mix[1]; g = lambda f: J_(D[f]) * (1 - t) + J_(E[f]) * t; pal = [(x + (u - x) * t, y + (v - y) * t, q) for (x, y, q), (u, v, _) in zip(row(D['palm']), row(E['palm']))]
    else: pal = row(D['palm'])
    r_ = 1.
    if limb is not None:
        r_ = float(np.clip(np.linalg.norm(np.asarray(limb[0][-1][:2], float) - np.asarray(limb[1][-1][:2], float)) / (30 * s), .80, 1.25)); near_ = lambda y: float(np.clip((y + 40) / 40, 0, 1)); pal = [(x * (1 + (r_ - 1) * near_(y)), y, q) for x, y, q in pal]
    palm = T(HA.trace(pal)[0]); ends = (palm[0], palm[-1])
    # ---- the pieces, back to front
    F = {}
    for f in D['order']:
        if f in D.get('pieces', ()): r = row(D['pieces'][f]); K = T(HA.trace(r, True)[0]); F[f] = (K, None); continue
        j = g(f); w = [v * W_[f] * fat * (1.04 if glove else 1) for v in ((1.10, 1.14, 1.02, tip * 1.14) if f == 'thumb' else (1.0, .97, .86, tip))]; e = j[-1] - j[0]; bend = float((j[1] - j[0])[0] * (j[-1] - j[1])[1] - (j[1] - j[0])[1] * (j[-1] - j[1])[0]); R, i = HA.straight(j, w, -1 if bend < 0 else 1); K, a_ = HA.trace(R); F[f] = (T(K), a_[i])
    # ---- the end of the forearm belongs to it
    if limb is None: a = np.array([math.sin(math.radians(turn)), -math.cos(math.radians(turn))]); n = np.array([-a[1], a[0]]); l = arm * s; m = (ends[0] + ends[1]) / 2; h = np.linalg.norm(ends[0] - ends[1]) / 2; A, B = (np.array([m + v * n * h * (1 + .34 * t) - a * l * t for t in np.linspace(1, 0, 40)]) for v in (-1, 1))
    else: A, B = (GR.dense(x) for x in limb)
    WH_ = new('whole') and limb is not None; A0, B0 = A, B; l = (48 if WH_ else 26) * s; A, B = (x[np.r_[np.cumsum(np.hypot(*np.diff(x[::-1], axis=0).T))[::-1], 0] <= (l if limb is not None else 1e9)] for x in (A, B)); swap = np.hypot(*(A[-1] - ends[0])) > np.hypot(*(A[-1] - ends[1])); A, B, A0, B0 = (B, A, B0, A0) if swap else (A, B, A0, B0)
    body_ = np.concatenate([A[:-max(2, len(A) // 5)], palm, B[:-max(2, len(B) // 5)][::-1]]); S = polygon(body_)
    e_ = lambda X: X[-1 - min(len(X) - 1, max(1, int(np.searchsorted(np.r_[0, np.cumsum(np.hypot(*np.diff(X[::-1], axis=0).T))], 9 * s))))]
    joint = np.concatenate([T([(x, y) for x, y, _ in pal if y > -13]), [A[-1], B[-1], e_(A), e_(B)]]); S = skia.Op(S, polygon(cv2.convexHull(joint.astype(np.float32))[:, 0].astype(float)), skia.PathOp.kUnion_PathOp) or S; S = skia.Simplify(S) or S; S = whole.joint(S, [(A[-1] + B[-1]) / 2, T([(0, 6)])[0]], s) if WH_ else S; U = S          # skin round the joint: a hand that stands square to its arm has a corner there and no gap
    for f, (K, _) in F.items(): U = skia.Op(U, polygon(K), skia.PathOp.kUnion_PathOp) or U
    U = skia.Simplify(U) or U
    for q in whole.pinholes(U, 70 * s * s) if WH_ and new('crook') else (): S, U = (pen._op(p, q, skia.PathOp.kUnion_PathOp, lambda a: a) for p in (S, U))      # in the crook of a bent wrist thumb, palm and forearm left a hole
    R = [GR.dense(np.concatenate([q, q[:1]]), 1.)[:-1] for q in _rows(U) if _area(q) > 9]
    lw = INN * 1.02; near = lambda q, p: int(np.hypot(*(q - p).T).argmin()); back = bool(D.get('back'))
    ax = T([(0, -100)])[0] - T([(0, 0)])[0]; ax /= np.linalg.norm(ax); nn = np.array([-ax[1], ax[0]]); nn = nn if nn @ L < 0 else -nn          # along the hand; across it, away from the light
    order = [f for f in D['order'] if f == 'thumb'] + [f for f in D['order'] if f != 'thumb'] + ['palm'] if back else ['palm'] + list(D['order'])
    shape = {f: polygon(K) for f, (K, _) in F.items()}; shape['palm'] = S
    over = {}                                                                                                          # what lies in front of each piece
    for i, f in enumerate(order):
        q = skia.Path()
        for h in order[i + 1:]: q = skia.Op(q, shape[h], skia.PathOp.kUnion_PathOp) or q
        over[f] = q
    def behind(f, smooth=True): c.save(); c.clipPath(over[f], skia.ClipOp.kDifference, smooth)
    # ---- 1 paint
    front_ = getattr(limb, 'shape', None) if WH_ else None                                                               # an arm that comes towards us: the hand is a closed form in front of it and throws its shadow on it
    on = np.asarray(A0[-1], float) + B0[-1] - A0[0] - B0[0]; goes_on = front_ is not None and new('meets') and float(on @ ax) > .5 * float(np.hypot(*on))      # it comes towards us, but in the picture hand and forearm still go the same way: then nothing ends at the wrist, no line runs across it and no shadow begins there (the hand began with a cut like a mitten)
    if front_ is not None and shade and not goes_on: whole.cast(c, U, front_, -L * 8 * s, (12 * s) ** 2, sh)
    c.drawPath(U, paint(lit))
    if thing and only is None: return thing_between(c, P, thing, front, shape, order, dict(pose=pose, at=at, size=size, turn=turn, flip=flip, limb=limb, dark=dark, kind=kind, glove=glove, mix=mix, light=light, arm=arm, shade=shade, squash=squash), T, s)
    # ---- 2 shadow: one shape on the side away from the light
    def side(K, i, y):
        u, v = HA._even(K[:i + 1], 60), HA._even(K[i:][::-1], 60); q, o = (u, v) if np.dot((u - v).mean(0), nn) > 0 else (v, u); y = np.interp(np.linspace(0, 1, 60), *y)[:, None]; return polygon(np.concatenate([q + (q - o) * .2, (q + (o - q) * y)[::-1]]))
    if shade:
        for f in order:
            behind(f, False); c.clipPath(shape[f], skia.ClipOp.kIntersect, False)                                      # hard clips: two shadows that meet leave no hairline of light between them
            with contextlib.nullcontext():
                if f == 'palm':
                    apart = WH_ and (front_ is not None or dark and not _runs_on(dark, A, B, nn, s))
                    if apart: front_ is None and whole.run_out(c, dark, A, B, S, s, sh)
                    else: [c.drawPath(q, paint(sh)) if isinstance(q, skia.Path) else area(c, q, sh) for q in dark]
                    m = T([(0, -45)])[0]; u, v = (palm - m) @ ax, (palm - m) @ nn; hi = v.max(); wide = hi - v.min(); far = D.get('far', (.40, .26, .34, .24, .30))
                    x = np.array([-46, -30, -8, 18, 60]) * s; K = [m + ax * p + nn * (hi - wide * q) for p, q in zip(x, far)]; low = m - ax * 56 * s + nn * hi; K[0] = m + ax * x[0] + nn * (hi - wide * (.30 if limb is not None else far[0]))
                    if apart: c.drawPath(_tapered(S, m, ax, nn, hi, wide, x, far, s), paint(sh))      # the arm is dark on its other side: the shadow of the hand grows out of a point, it ended in a square block at the wrist
                    else: c.drawPath(polygon(np.array([*([low] if limb is not None else [K[0] - ax * 60 * s]), *K, K[-1] + ax * 40 * s, K[-1] + ax * 40 * s + nn * wide, *([low + nn * 20 * s] if limb is not None else [K[0] - ax * 60 * s + nn * wide])])), paint(sh))
                    if D.get('hollow') and not back: c.drawPath(polygon(T(HA.trace(row(D['hollow']), True)[0])), paint(sh))
                else:
                    K, i = F[f]
                    if i is not None: c.drawPath(side(K, i, ([0, .30, .36, .90, 1], [0, .34, .52, .16, 0]) if f == 'thumb' else ([0, .10, .30, .46, .52, .92, 1], [1.05, 1.0, .72, .50, .56, .14, 0]) if D.get('hollow') and not back and f != 'index' else ([0, .46, .52, .92, 1], [.70, .50, .56, .14, 0])), paint(sh))
                    elif D.get('cres'):                                                                              # a crescent along the edge away from the light, not one half of every finger
                        v = (K - K.mean(0)) @ nn; m_ = skia.Matrix(); d_ = -nn * (v.max() - v.min()) * D['cres'] - ax * 2.2 * s; m_.setTranslate(*map(float, d_)); q_ = skia.Path(); shape[f].transform(m_, q_); c.save(); c.clipPath(q_, skia.ClipOp.kDifference, True); c.drawPath(shape[f], paint(sh)); c.restore()
                    else:
                        v = (K - K.mean(0)) @ nn; hi, lo = v.max(), v.min(); q = K.mean(0) + nn * (hi - (hi - lo) * .40)
                        if D.get('hollow') and not back: u_ = (K - K.mean(0)) @ ax; r0 = K.mean(0) + ax * (u_.min() + (u_.max() - u_.min()) * .40); c.drawPath(polygon(np.array([r0 + nn * 60 * s + ax * 10 * s, r0 - nn * 60 * s - ax * 8 * s, r0 - nn * 60 * s - ax * 120 * s, r0 + nn * 60 * s - ax * 120 * s])), paint(sh))          # the root lies in the shadow of the palm: one connected shape
                        if back and new('ptail'):                                                        # the back of a finger grows out of the hand: its shadow runs out in a point there, it ended in a square block
                            u_ = (K - K.mean(0)) @ ax; r0, l_ = u_.min(), u_.max() - u_.min(); on_ = lambda u, v: K.mean(0) + ax * u + nn * v; edge_ = f == max((g for g in order if g not in ('palm', 'thumb')), key=lambda g: float(F[g][0].mean(0) @ nn)); m = T([(0, -45)])[0]; pv = float(((palm - m) @ nn).max()); pw = pv - float(((palm - m) @ nn).min()); at_ = float((m - K.mean(0)) @ nn) + pv - pw * float(np.interp((float((K.mean(0) - m) @ ax) + r0) / s, (-46, -30, -8, 18, 60), D.get('far', (.40, .26, .34, .24, .30))))
                            inner = [on_(r0 + l_ * (.10 + .78 * x), hi - (hi - lo) * .40 * x ** 1.5) for x in (0, .2, .4, .6, .8, 1.)] if not edge_ else [on_(r0 + l_ * x, at_ + (hi - (hi - lo) * .40 - at_) * (3 * x * x - 2 * x ** 3)) for x in (0, .15, .3, .45, .6, .8, 1.)]      # the outermost one goes on in the shadow of the hand
                            c.drawPath(polygon(np.array([on_(r0 - 9 * s, hi + 40 * s), *([on_(r0 - 9 * s, at_)] if edge_ else []), *inner, on_(r0 + l_ + 9 * s, hi - (hi - lo) * .40), on_(r0 + l_ + 9 * s, hi + 40 * s)])), paint(sh))
                        else: c.drawPath(polygon(np.array([q - ax * 90 * s, q + ax * 90 * s, q + ax * 90 * s + nn * 40 * s, q - ax * 90 * s + nn * 40 * s])), paint(sh))
            c.restore()
    if WH_ and shade and dark and front_ is None: whole.stitch(c, dark, A0, B0, 48 * s, sh)
    # ---- 3 lines: the sides of the fingers, gaps with their wedge, creases
    for f in order:
        if f == 'palm': continue
        K, i = F[f]; behind(f)
        if i is not None: a, b = ((.42, .30) if back else (.10, .52)) if f == 'thumb' else (.26, .26); con(c, K[int(a * i):len(K) - int(b * (len(K) - i))], ln, lw, .16, .16, .35)
        else:
            if not D.get('curled'): c.clipPath(S, skia.ClipOp.kDifference, True)                                          # fingers that grow out of the palm have no line round their root
            con(c, np.concatenate([K, K[:len(K) // 9]]), ln, lw, .1, .1, .3)
        c.restore()
    if lines:
        for q in D.get('folds', ()): inn(c, T(HA.trace(row(q))[0]), ln, INN * .8, .12, .55)                                 # the bend of a finger that is rolled up
        with inside(c, U):
            for q in D['gaps']:
                K = T(HA.trace(row(q))[0]); w = 3.6 * s; h = len(K) // 3; area(c, [(*(K[0] + nn * w), 1), (*(K[h] + nn * w * .7), 0), (*K[-1], 1), (*K[h], 0), (*K[0], 1)], sh); inn(c, K, ln, INN * .85, .3, .6)
            if not glove: [inn(c, T(HA.trace(row(q))[0]), ln, INN * .85, .12, .55) for q in D.get('creases', ())]
            [inn(c, T(HA.trace(row(q))[0]), ln, INN, .10, .45) for q in D.get('rolls', ())]                                      # the edges of rolled-up fingers: one sees them in a glove as well
    # ---- 4 one outline, open only where the forearm goes on
    ia, ib = len(A) // 8, len(B) // 8; lead = lambda X0, X, i: X0[max(0, len(X0) - len(X) - max(3, int(5 * s))):len(X0) - len(X) + i]                                    # the arm's own line, a little way back: there the two outlines overlap
    for q in R:
        i, j = near(q, A[ia]), near(q, B[ib])
        if goes_on and q is max(R, key=len) and i != j:
            N = len(q); v = max((np.take(q, range(m, m + (n - m) % N + 1), 0, mode='wrap') for m, n in ((i, j), (j, i))), key=lambda v: float(((v - np.array(at)) @ ax).max())); con(c, v, ln, CON, .10, .10, .3); continue
        if front_ is not None or np.hypot(*(q[i] - A[ia])) > 9 * s or np.hypot(*(q[j] - B[ib])) > 9 * s: con(c, np.concatenate([q, q[:1]]), ln, CON * (.85 if front_ is None else 1), .02, .02); continue
        N = len(q); ways = [np.take(q, range(i, i + (j - i) % N + 1), 0, mode='wrap'), np.take(q, range(j, j + (i - j) % N + 1), 0, mode='wrap')]; v = max(ways, key=lambda v: float(((v - np.array(at)) @ ax).max()) if len(v) else -1e9); a_, b_ = lead(A0, A, ia), lead(B0, B, ib); a_, b_ = (a_, b_) if np.hypot(*(v[0] - A[ia])) < np.hypot(*(v[0] - B[ib])) else (b_, a_); con(c, np.concatenate([a_, v, b_[::-1]]), ln, CON, .01, .01, .7)
    return U


def _runs_on(dark, A, B, nn, s):
    """Does the shadow of the forearm reach the wrist on that side on which the hand is dark?"""
    i, j = (max(0, len(X) - 1 - max(2, int(9 * s))) for X in (A, B)); p, q = np.asarray(A[i], float), np.asarray(B[j], float); e, o = (p, q) if (p - q) @ nn > 0 else (q, p); y = e * .8 + o * .2
    return any((d if isinstance(d, skia.Path) else path(d)).contains(*map(float, y)) for d in dark)


def _tapered(S, m, ax, nn, hi, wide, x, far, s):
    """The dark side of the palm along its real edge, out of a point at the wrist."""
    R = max(whole.rings(S, max(1., s)), key=len); v, u = (R - m) @ nn, (R - m) @ ax; edge = lambda p: float(v[np.abs(u - p) < 5 * s].max()) if (np.abs(u - p) < 5 * s).any() else hi
    K = [m + ax * p + nn * (edge(p) - wide * q * t) for p, q, t in zip(x, far, (0., .45, .9, 1., 1.))]; K = [m + ax * x[0] + nn * (edge(x[0]) + 1.)] + [k for k in K[1:]]
    return polygon(np.concatenate([np.asarray(pen.line([(*k, 0) for k in K], step=2.), float)[:, :2], [K[-1] + ax * 40 * s, K[-1] + ax * 40 * s + nn * wide, K[0] + nn * (wide + 20 * s)]]))


def thing_between(c, P, thing, front, shape, order, k, T, s):
    """The whole hand, then the thing it holds, then once more the fingers that lie in front of the thing."""
    U = draw(c, P, only='all', **k); q = skia.Path()
    for f in [f for f in front if f in shape] + ([f for f in ('fingers', 'pair', 'others') if f in shape] if any(f not in shape for f in front) else []): q = skia.Op(q, shape[f], skia.PathOp.kUnion_PathOp) or q
    h = T([HOLD.get(k['pose'], (0, -100))])[0]; thing(c, h, s); D = POSES.get(k['pose']) or {}; D.get('gapfill') and c.drawPath(polygon(T(HA.trace(row(D['gapfill']), True)[0])), paint(HA.tones(P, k['glove'] or 'skin')[1])); c.save(); st = skia.Paint(Style=skia.Paint.kStrokeAndFill_Style, StrokeWidth=CON * .9); w = skia.Path(); st.getFillPath(q, w); c.clipPath(w, skia.ClipOp.kIntersect, True); draw(c, P, only='all', **k); c.restore(); return U


def choose(b, side):
    """The drawing that belongs to this posed hand: (pose, flip, squash), or None where the joints themselves must be drawn (grown.py)."""
    h = b.d['hands'][side + ' hand']; W = np.array(h['wrist'], float); g, n, a = (np.array(h[k], float) for k in ('fingers', 'palm', 'thumb_side')); v = np.asarray(b.c['at'], float) - W; v /= np.linalg.norm(v); see, rim, along = float(n @ v), float(a @ v), float(g @ v)
    J = {f: [np.array(b.J3[f'{side} {f} {i}'], float) for i in (1, 2, 3)] for f in F4}; curl = float(np.mean([math.degrees(math.acos(np.clip((q[2] - q[1]) @ g / np.linalg.norm(q[2] - q[1]), -1, 1))) for q in (J['middle'], J['ring'])]))
    pic = lambda q: b.at(W + .1 * q) - b.at(W); f, t, m = pic(g), pic(a), pic(n); squash = max(.62, min(1., math.sqrt(max(0., 1 - along ** 2)) * 1.06)); cross = lambda p, q: float(p[0] * q[1] - p[1] * q[0])
    if curl > 105: return ('fist' if see > 0 else 'grip'), cross(f, t) > 0, 1.
    if abs(see) < .42 and rim > .45: return 'edge', cross(f, m) > 0, squash
    if abs(see) < .24: return None
    near = see < 0 and min(np.linalg.norm(W + g * .09 - np.asarray(b.J3[k], float)) for k in ('spine top', 'spine middle') if k in b.J3) < .24               # on the own breast or waist: the hand lies there, it does not claw
    return (('offer' if curl < 34 else 'tender') if see > 0 else ('flat' if curl < 40 or near else 'limp')), cross(f, t) > 0, squash


def carry(c, P, at, size, right=True, limb=None, dark=(), kind='man', tilt=0., thing=None, light=(-.55, -.84), **k):
    """A saucer (or a tray, a book) carried on the fingers, level however the arm lies. right: the hand points to the right of the picture. thing(c, (x, y), unit) draws it."""
    return draw(c, P, 'dish', at, size, (90 if right else -90) + tilt, not right, limb, dark, kind=kind, light=light, thing=thing, front=('thumb',), **k)


def closed_fan(c, P, at, size, turn, flip, m='ivory', reach=172, swing=0., tail=0):
    """A closed fan that lies across the fist `rod`: from the rivet below the little finger out over the index finger."""
    T0 = _frame(at, size, turn, flip); w_ = math.radians(swing); px, py = 2, -66; T = lambda K: T0([(px + (x - px) * math.cos(w_) - (y - py) * math.sin(w_), py + (x - px) * math.sin(w_) + (y - py) * math.cos(w_)) for x, y in [q[:2] for q in K]]); L_, S_, _, N_ = HA.tones(P, m); red = HA.tones(P, 'ribbon')[0]; f = lambda *K: [(*T([(x, y)])[0], q) for x, y, q in K]
    S = f((38 + tail, -63, 1), (30 + tail, -58, 0), (-60, -68, 0), (-reach, -78, 0), (-reach - 12, -86, 1), (-reach, -95, 0), (-60, -83, 0), (30 + tail, -72, 0), (38 + tail, -68, 1)); S = S if not tail else f((35 + tail, -61.6, 1), (28 + tail, -61.4, 0), (-10, -63, 0), (-60, -68, 0), (-reach, -78, 0), (-reach - 12, -86, 1), (-reach, -95, 0), (-60, -83, 0), (-10, -73, 0), (28 + tail, -69.6, 0), (35 + tail, -69.4, 1), (37.5 + tail, -65.5, 0), (35 + tail, -61.6, 1)); fill(c, S, L_)
    with inside(c, S): area(c, f((40, -65, 1), (-60, -73, 0), (-reach - 14, -84, 1), (-reach, -60, 1), (40, -50, 1)), S_); area(c, f((-reach * .80, -100, 1), (-reach * .74, -100, 1), (-reach * .74, -50, 1), (-reach * .80, -50, 1)), red)
    for y in (0, 1): inn(c, f((20, -66 + 1.5 * y, 0), (-60, -76 + 2.6 * y, 0), (-reach + 6, -90 + 4.5 * y, 0)), N_, INN * .7, .1, .1)
    con(c, S, N_, CON * .95, .02, .02)
    if tail:
        g_ = HA.tones(P, 'gold')                                                                                        # a gold cap on the other side of the fist
        with inside(c, S): area(c, f((27 + tail, -80, 1), (50 + tail, -80, 1), (50 + tail, -50, 1), (27 + tail, -50, 1)), g_[0]); area(c, f((27 + tail, -65, 1), (50 + tail, -65, 1), (50 + tail, -50, 1), (27 + tail, -50, 1)), g_[1]); inn(c, f((27 + tail, -72, 0), (28 + tail, -65.5, 0), (27 + tail, -59, 0)), N_, INN * .8, .02, .02)
        con(c, S, N_, CON * .95, .02, .02)      # its rivet, on the other side of the fist


def with_fan(c, P, at, size, turn, flip, limb=None, dark=(), kind='woman', glove=None, light=(-.55, -.84), swing=0., **k):
    """The closed fan as a baton: a fist round it, the fan points to the side of the thumb."""
    return draw(c, P, 'rod', at, size, turn, flip, limb, dark, kind=kind, glove=glove, light=light, thing=lambda c, h, z: closed_fan(c, P, at, size * KIND[kind][0], turn, flip, swing=swing), front=('thumb', 'index', 'middle', 'ring', 'little'))


def spot(pose, at, size, turn, flip=False, kind='woman', p=None): pose = simple(pose, size); return _frame(at, size * KIND[kind][0], turn, flip)([p or HOLD[pose]])[0]


OTHER_SIDE = dict(offer=-1, tender=-1, flat=1, limp=1)      # an open hand and the side of the posed hand that it cannot be: -1 the back, 1 the palm


def of_this_side(b, side, pose):
    """An open hand asked for by name, while the arm shows its other side: the drawing of that side (choose). A shot names one hand for a whole movement, and on the way there the arm still shows the back (a palm on it, the thumb on the wrong side)."""
    s = OTHER_SIDE.get(pose)
    if not s or not new('side'): return pose
    h = b.d['hands'][side + ' hand']; v = np.asarray(b.c['at'], float) - np.array(h['wrist'], float); see = float(np.array(h['palm'], float) @ v / np.linalg.norm(v))
    if see * s <= .35: return pose                                                                                      # nearly on edge: both are right (handside.py refuses from .35 on)
    return (choose(b, side) or (pose,))[0]


@whole.at_arm
def give(c, b, P, side, limb, dark, pose='offer', size=1.12, turn=0, flip=None, **k):
    """At the end of a posed forearm, in the direction in which the posed hand points."""
    if not k.get('thing'): pose = of_this_side(b, side, pose)
    if flip is None: W = np.array(b.d['hands'][side + ' hand']['wrist'], float); f, t = (b.at(W + .1 * np.array(b.d['hands'][side + ' hand'][k], float)) - b.at(W) for k in ('fingers', 'thumb_side')); flip = bool(f[0] * t[1] - f[1] * t[0] > 0)
    return draw(c, P, pose, tuple(b.J[side + ' wrist']), b.u * size, b.hand_turn(side) + turn, flip, limb, dark, light=(.55 if b.mirror else -.55, -.84), **k)


if __name__ == '__main__':                                                                                             # handwork.py OUT.jpg [SIZE] [POSE ...]: every pose upright, turned to both sides, flipped
    import cv2; o, z = sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 1.7; names = sys.argv[3:] or [*POSES, *BLOCKS]; T = []
    import ladies; from parts import Pal
    P = Pal(ladies.LADY, 'gold')
    for n in names:
        r = []
        for tu, fl in ((0, False), (70, False), (-100, True), (150, False)):
            sf = surface(440, 440); c = sf.getCanvas(); c.clear(skia.ColorSetRGB(118, 96, 104)); a = math.radians(tu); o_ = (220 - math.sin(a) * 70 * z * .8, 220 + math.cos(a) * 70 * z * .8)
            if n == 'dish': carry(c, P, (110 if tu != -100 else 330, 270), z, tu != -100, None, kind='man', thing=lambda c, h, u: (HA.saucer(c, P, tuple(h), u), HA.teacup(c, P, (h[0], h[1] + 4 * u), u)))
            elif n == 'rod': with_fan(c, P, o_, z, tu, fl)
            else: draw(c, P, n, o_, z, tu, fl)
            r.append(arr(sf))
        T.append(np.hstack(r))
    im = np.vstack(T); im = im[..., :3] if im.dtype == np.uint8 else (im[..., :3] * 255).clip(0, 255).astype(np.uint8); cv2.imwrite(o, im, [1, 92]); print(o, im.shape)
