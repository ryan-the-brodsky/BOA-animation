"""wear.py: clothes, drawn over a body of body.py. Everything in points of the frame. Cloth hangs and wraps: the body only says where it is held."""
from body import *
from pen import _area
import pen, whole, tube
from parts import new
import importlib, contextlib


def cloth(P, m): return P[m], P[m + '2'], P[m + '3'], P[m + '_']
def calm(b): return b.u < float(os.environ.get('BOA_CALM', .5))                                                                                            # a whole figure in the frame: one shadow, few folds, plain faces (style critics)


class Chest:
    """The cut of the bust pictures (units of parts.py) laid on a posed chest: B(x, y) gives the point of the frame. In those units the pit of the neck lies at (20), the shoulders carry the cloth at (-80, 226) and (164, 232)."""
    def __init__(s, b, pit=None, cut=((20, 216), (-80, 226), (164, 232)), lift=.030):
        s.b, s.u, s.cut = b, b.u, cut; s.pit = b.on('trunk', .965, 0) if pit is None else np.asarray(pit, float); L, R = sorted((b.J['right shoulder'], b.J['left shoulder']), key=lambda p: p @ b.rt); s.L, s.R = L + lift * b.m1 * b.up, R + lift * b.m1 * b.up

    def __call__(s, x, y):
        (px, py), l, r = s.cut; q, to = (r, s.R) if x >= px else (l, s.L); f = (x - px) / (q[0] - px); return s.pit + f * (to - s.pit) - s.b.up * (y - py - f * (q[1] - py)) * s.u

    def row(s, t): return [(*s(x, y), k) for x, y, k in row(t)]


class Throat:
    """The chest near the pit of the neck: there one unit is one unit of the HEAD, so a broad lady has no broader neck than a slim one (it was 1.07 wide, real frames at most .93); from the shoulders on it is the cut of the chest again."""
    def __init__(s, B): s.B, s.b, s.pit = B, B.b, B.pit

    def __call__(s, x, y):
        p = s.B(x, y); q = s.pit + s.b.rt * (x - 20) * s.b.u + s.b.up * ((p - s.pit) @ s.b.up); w = min(1., max(0., (abs(x - 20) - 38) / 70)); w = w * w * (3 - 2 * w); return q * (1 - w) + p * w

    def row(s, t): return [(*s(x, y), k) for x, y, k in row(t)]


def by_depth(b, everybody=False):
    """Three repairs of arms that the picture alone decides wrongly, each asked of the depth instead: which arm is the far one (beside), a forearm that comes back over its own upper arm without a hook in the crook, and that forearm in front of its puffed sleeve. All three with b.by_depth = True  or BOA_DEPTH=1, none with BOA_DEPTH=0. Without either (every cut compared): the forearm for everybody, the far arm only where a shot asks, because the breast swallowed the near arm."""
    return getattr(b, 'by_depth', os.environ.get('BOA_DEPTH', '1' if everybody else '0') == '1')


def set_in(b, side):
    """How much this arm hangs beside the body (1) or is raised or held before the chest (0); and whether it is the arm on the right of the picture. While it hangs, the sleeve sits on the seam of the armhole, and the far arm is covered by the breast."""
    S, E = b.J3[side + ' shoulder'], b.J3[side + ' elbow']; v = (E - S) / np.linalg.norm(E - S); f = float(v @ (b.c['fwd'] / np.linalg.norm(b.c['fwd']))); k = lambda x: max(0., min(1., x)); return k((-v[2] - .42) / .28) * k((.62 - f) / .26), bool(b.J[side + ' shoulder'] @ b.rt > b.J['spine top'] @ b.rt)


def stays_behind(b, side):
    """Does this arm stay behind the body from the elbow to the hand? Then nothing of it comes before the skirt. A forearm comes forward only if the wrist is nearer to us than the middle of the body at that height (3 cm for the error of the pose; half a body is 10 and more)."""
    J3 = b.J3; N, H = np.asarray(b.J3['spine top'], float), (np.asarray(b.J3['left hip'], float) + b.J3['right hip']) / 2
    for j, least in ((' elbow', .04), (' wrist', -.03)):
        p = np.asarray(J3[side + j], float); t = min(1., max(0., float((p[2] - H[2]) / max(1e-6, N[2] - H[2])))); m = H + (N - H) * t
        if float(b.far(p) - b.far(m)) < least: return False
    return True


def under_skirt(b, behind):
    """Which of the arms staged on the far side are painted before the skirt: those that stay behind the body altogether. The skirt used to come first and the bodice last, so the glove of a lady began with a straight cut in the middle of her skirt, although her hand hung 5 cm behind the middle of her body."""
    b.under = [s for s in behind if new('sewn') and stays_behind(b, s)]; return b.under


def flank_hides(b, side, i, s_, band):
    """The far arm that is drawn back lies behind the body not only as far as the band below the breast but down to its elbow: once a glove began with a straight cut in the middle of her breast. Only the forearm that comes forward again stands before the skirt."""
    J3, J = b.J3, b.J; S, E, W = (np.asarray(J3[side + k], float) for k in (' shoulder', ' elbow', ' wrist')); away = float(b.far(E) - b.far(S))
    if away < getattr(b, 'flank_from', .04): return None                                                                  # flank_from: with folded hands the far elbow hangs level with its shoulder, and the gown covers the arm down to the forearm all the same (a glove stepped over the belt)
    cm = b.m1 / 100; edge = np.asarray(band[-1 if i else 0], float); mid = np.asarray(band[len(band) // 2], float); low = float((J[side + ' elbow'] - edge) @ b.up); Q = [edge]
    for n, t in enumerate((.60, .46, .30)):                                                                              # the flank of the skirt, as wear.gown draws it
        q = np.asarray(b.ends('trunk', t)[i], float); d_ = edge + (q - edge) @ b.up * b.up; Q.append(d_ + (q - d_) * .45 + s_ * b.rt * (.9 + .45 * n) * cm)
        if (q - edge) @ b.up < low: break
    B = Chest(b); e80, e75 = b.ends('trunk', .80)[i], b.ends('trunk', .75)[i]; hole = [(*q[:2], 0) for q in (B.row("136,214 139,244 145,280 153,318") if i else B.row("-76,218 -80,244 -86,280 -94,318"))]; hole[0] = (*hole[0][:2], 1)
    K = hole + [(*(e80 + s_ * b.rt * .8 * cm), 0), (*(e75 + s_ * b.rt * 1.7 * cm), 0), (*edge, 1)] + [(*q, 0) for q in Q[1:]] + [(*(Q[-1] - s_ * b.rt * ((Q[-1] - mid) @ b.rt) * s_), 1), (*mid, 1), (*B(20, 218), 1)]; body_ = path(K)      # from the strap down: `beside` draws its own cover narrower the more the arm points away, and a wedge of glove stayed
    if b.far(W) < b.far(E) - .03:
        fore = [b.at(b.ring(side + ' arm', t, .01)[0]) for t in np.linspace(1.12 if away >= .04 else .93, 2., 7)]; p = skia.Path()      # an elbow beside the body comes before the gown together with its forearm, else it lies there like a knob without an arm
        for x, y in zip(fore[:-1], fore[1:]):
            try: p = skia.Op(p, polygon(hull_line([x, y])), skia.kUnion_PathOp) or p
            except Exception: p.addPath(polygon(hull_line([x, y])))
        try: body_ = skia.Op(body_, p, skia.kDifference_PathOp) or body_
        except Exception: pass
    return body_


@contextlib.contextmanager
def beside(c, b, side):
    """The arm turned away from us goes behind the breast. Which one that is: the shoulder that stands nearer to the neck in the picture."""
    c.save()
    if new('bodice'):
        w, right = set_in(b, side); o = 'left' if side == 'right' else 'right'; n = b.J['spine top']; far = abs((b.J[side + ' shoulder'] - n) @ b.rt) < abs((b.J[o + ' shoulder'] - n) @ b.rt); deep = float(b.far(b.J3[side + ' shoulder']) - b.far(b.J3[o + ' shoulder']))
        if abs(deep) > .03: far = deep > 0 if by_depth(b) else far and deep > 0         # the near arm is never cut off (an open hand with no forearm behind it). Before, only where it was                  # asked for by b.by_depth or BOA_DEPTH=1; an arm that reaches forward takes its shoulder with it, past the neck: a young lady's near forearm was cut off along the breast. The depth is sure
        if new('sewn') and deep > .10 and float(b.far(b.J3[side + ' elbow']) - b.far(b.J3[side + ' shoulder'])) > .04 and (b.J[side + ' wrist'] - b.J[side + ' elbow']) @ b.up < 0: far = True      # ten centimetres farther away and drawn back, the hand low: it is the far arm, whatever a bent neck says in the picture (an old lady)
        b.covered = {**getattr(b, 'covered', {}), side: bool(far and w > .02)}                                            # sewn.py asks: does the breast lie over this arm, or does it stand before the breast?
        if far and w > .02 and side not in getattr(b, 'under', ()):
            B = Chest(b); band = b.front('trunk', .70, .012); m = np.array(B(20, 280)); e80, e75 = b.ends('trunk', .80), b.ends('trunk', .75); i, s_ = (1, 1) if right else (0, -1); cm = b.m1 / 100
            K = [(*q, 0) for q in (B.row("136,214 139,244 145,280 153,318") if right else B.row("-76,218 -80,244 -86,280 -94,318"))]; K = [(*q[:2], 0) for q in K] + [(*(e80[i] + s_ * b.rt * .8 * cm), 0), (*(e75[i] + s_ * b.rt * 1.7 * cm), 0), (*band[-1 if right else 0], 1), (*band[len(band) // 2], 1), (*B(20, 218), 1)]; K = [(*(m + (np.array(q[:2]) - m) * (w, 1)), q[2]) for q in K]; K[0] = (*K[0][:2], 1); over = [_area(K)]; c.clipPath(over[0], skia.ClipOp.kDifference, True)
            if new('sewn'): g = flank_hides(b, side, i, s_, band); g is not None and (over.append(g), c.clipPath(g, skia.ClipOp.kDifference, True))
            if STARTS is not None: STARTS.append(dict(b=b, who=b.who, side=side, over=over))
    yield
    c.restore()


def raised(c, b, B, P, s):
    """An arm that goes up takes its shoulder with it: the skin between the root of the neck and the sleeve."""
    S, E = b.J[s + ' shoulder'], b.J[s + ' elbow']; d = E - S
    if d @ b.up < .10 * np.hypot(*d): return
    e = sorted(b.ends(s + ' arm', .16), key=lambda p: p @ b.up); L_ = S @ b.rt < b.J['spine top'] @ b.rt
    if tubes(): K = tube.climb(b, not L_); K is not None and area(c, [(*p, 0) for p in K[::max(1, len(K) // 6)]] + [(*e[1], 1), (*e[0], 1), (*(B(-66, 290) if L_ else B(130, 290)), 1)], P['skin']); return      # its outline belongs to the neck (tube.over): one line, no second one inside the skin
    root, low = (B(-26, 180) if new('throat') else B(-5, 160), B(-66, 290)) if L_ else (B(59, 188) if new('throat') else B(76, 180), B(130, 290)); K = [(*root, 1), (*((root + e[1]) / 2 - b.up * .6 * b.m1 / 100), 0), (*e[1], 1), (*e[0], 1), (*low, 1)]
    area(c, K, P['skin' if L_ else 'skin2']); con(c, K[:3], P['skin_'], CON, .1, .02)


NOTES = None                                                                                                              # rulers/look.py lays a list here: every bare neck that is drawn leaves its outlines in it
STARTS = None                                                                                                             # rulers/look.py lays a list here: every far arm that goes behind the gown, and what covers it


def tubes(): return new('tube') and new('throat')


def bones(): return new('bones') and new('throat') and os.environ.get('BOA_BONES') == '1'


def tubular(c, b, B, P, x0=10, tilt=0):
    """The bare neck in three-quarter view, drawn as one tube: tube.py says where it goes, this pen draws it. Returns the shape."""
    q = tube.of(b, x0, tilt); b.low = q['low']; H = lambda x, y: b.H(x, y, x0, tilt); B = Throat(B); far, near, up_ = q['far'], q['near'], {r: tube.over(b, r) for r in (False, True)}; throat_, out_ = (far[:4], far[3:]) if up_[False] is None else up_[False]; near_ = near if up_[True] is None else up_[True][0] + up_[True][1][1:]
    if NOTES is not None: NOTES.append(dict(who=b.who, pic=b.pic, H=H, near=[p[:2] for p in near_], far=[p[:2] for p in throat_ + out_[1:]], raised=tuple(up_[r] is not None or b.J3[(s_ := tube.side(b, r)) + ' elbow'][2] > b.J3[s_ + ' shoulder'][2] - .075 for r in (False, True)), edge=[p[:2] for p in q['edge']], pit=B.pit, b=b, lift=max(min(1., max(0., (b.J3[s_ + ' elbow'][2] - b.J3[s_ + ' shoulder'][2] + .12) / .15)) for s_ in ('left', 'right'))))
    S = q['S_'] = whole.drawn(throat_)[:-1] + whole.drawn(out_) + [(*B(-78, 256), 0), (*B(-66, 350), 1), (*B(20, 420), 0), (*B(128, 350), 1), (*B(136, 256), 0)] + whole.drawn(near_)[::-1] + [(*H(62, 50), 1), (*H(20, 60), 1)]
    band = b.front('trunk', .70, .012); up, side = b.up * 2 * b.m1, b.rt * .6 * b.m1; c.save(); c.clipPath(path([(*p, 1) for p in band] + [(*(band[-1] + side), 1), (*(band[-1] + side + up), 1), (*(band[0] - side + up), 1), (*(band[0] - side), 1)]), skia.ClipOp.kIntersect, True)      # nothing of it below the breast
    [raised(c, b, B, P, s) for s in ('left', 'right')]; area(c, S, P['skin']); at = q['at']
    shade = q['edge'] + [(*at(150, 200), 1), (*at(130, 160), 1), (*H(84, 90), 1), (*H(120, 20), 1), (*H(0, 60), 1), (*H(-60, 88), 1)]
    with inside(c, S), (contextlib.nullcontext() if up_[False] is None else inside(c, whole.drawn(far[:4]) + [(*at(q['fx'], 260), 1), (*at(260, 260), 1), (*H(190, 0), 1), (*H(0, 0), 1)])): area(c, shade, P['skin2'])      # a raised far shoulder lies in the light, the shadow stays on the neck
    con(c, far[:4], P['skin_'], CON, .1, .02); con(c, out_, P['skin_'], CON, .02, .1); con(c, near_, P['skin_'], CON, .1, .1); c.restore(); inn(c, q['tick'], P['skin_'], INN, .02, .85)      # the neck stands before the far shoulder: its line goes on to the corner also when that shoulder is raised
    for K in ("38,222.5 50,218.5 65,216.5 81,217.5", "3,223.5 -7,221 -20,220.5"): inn(c, B.row(K), P['skin_'], INN, .35, .75)      # the collar bones leave the pit free, the far one is short: its shoulder turns away
    return S


def neck(c, b, B, P, x0=10, tilt=0):
    """Neck, shoulders and what the neckline leaves free, one shape. Returns it."""
    if tubes(): return tubular(c, b, B, P, x0, tilt)
    th = new('throat'); b.low = 0; H = lambda x, y: b.H(x, y, x0, tilt); r = lambda *K: [(*p, 0) for p in K]
    if th: B0, B = B, Throat(B); b.low = min(26., max(-16., (H(-24, 144) - B(64, 196)) @ b.up / b.u - 38)); b.low = min(40., b.low + 13.) if trial('short') else b.low      # the head sits so high that the outline turns into the shoulder .40 E below the chin, as in the real frames; at most 26 units lower, 16 higher than the body says
    left = r(H(-9, 122), H(-8, 142), B(-5, 172), B(-13, 195), B(-44, 212), B(-80, 226)); right = r(H(60, 112), B(64, 160), B(82, 191), B(124, 213), B(164, 232))
    if th:                                                                                                                # between the jaw and the chest the sides of the neck are one easy curve, however far the head is bent
        way = lambda p, q, f, bow: p + (q - p) * f + b.rt * bow * b.u; j, k = H(-24, 122), B(-25, 172); left = r(j, way(j, k, .5, 1.0), k, B(-27, 187), B(-33, 199), B(-46, 209), B(-62, 216), B(-80, 224)); j, k = H(50, 84), B(54, 168); right = r(j, way(j, k, .33, -1.6), way(j, k, .68, -1.4), k, B(57, 183), B(64, 196), B(77, 207), B(97, 216), B(128, 224), B(166, 234))
    if th and bones(): left[3:] = r(B(-25.5, 184), B(-28, 195), B(-37, 203), B(-51, 209), B(-66, 216), B(-80, 223)); right[4:] = r(B(55.5, 182), B(58, 194), B(67, 203), B(83, 209.5), B(105, 217), B(132, 225), B(166, 235))      # a corner, not a curve
    if NOTES is not None: NOTES.append(dict(who=b.who, pic=b.pic, H=H, near=[p[:2] for p in right], far=[p[:2] for p in left], lift=max(min(1., max(0., (b.J3[s_ + ' elbow'][2] - b.J3[s_ + ' shoulder'][2] + .12) / .15)) for s_ in ('left', 'right'))))
    l_, r_ = (whole.drawn(left), whole.drawn(right)) if new('whole') else (left, right); S = l_ + [(*B(-78, 256), 0), (*B(-66, 350), 1), (*B(20, 420), 0), (*B(128, 350), 1), (*B(136, 256), 0)] + r_[::-1] + [(*H(62, 50), 1), (*H(20, 60), 1)]; band = b.front('trunk', .70, .012); up = b.up * 200 * b.m1 / 100; c.save(); c.clipPath(path([(*p, 1) for p in band] + [(*(band[-1] + b.rt * 60 * b.m1 / 100), 1), (*(band[-1] + b.rt * 60 * b.m1 / 100 + up), 1), (*(band[0] - b.rt * 60 * b.m1 / 100 + up), 1), (*(band[0] - b.rt * 60 * b.m1 / 100), 1)]), skia.ClipOp.kIntersect, True)      # nothing of it below the breast (seen from below the band stands higher)
    [raised(c, b, B, P, s) for s in ('left', 'right')]; area(c, S, P['skin'])
    if th:                                                                                                                # the head's shadow: a shallow step under the chin, then down the near side of the neck to the foot of the trapezius; the shoulders stay in the light
        with inside(c, S): area(c, [(*H(-60, 88), 1), (*H(-24, 141), 1), (*H(-6, 153), 0), (*H(16, 160), 0), (*(H(28, 158) * .5 + B(28, 167) * .5), 0), (*B(38, 180), 0), (*B(48, 192), 0), (*B(61, 199), 1), (*B(96, 190), 1), (*B(100, 160), 1), (*H(84, 90), 1), (*H(120, 20), 1), (*H(0, 60), 1)], P['skin2'])
    with inside(c, S) if not th else contextlib.nullcontext():
        th or area(c, [(*H(-60, 88), 1), (*H(-18, 146), 1), (*H(4, 162), 0), (*H(28, 168), 0), (*H(50, 160), 0), (*H(70, 140), 0), (*H(84, 108), 1), (*H(120, 20), 1), (*H(0, 60), 1)], P['skin2'])      # the head's shadow on the neck
        th or area(c, [(*B(58, 146), 1), (*B(61, 172), 0), (*B(82, 197), 0), (*B(124, 219), 0), (*B(150, 236), 0), (*B(158, 262), 0), (*B(150, 300), 0), (*B(140, 345), 1), (*B(240, 345), 1), (*B(230, 200), 1), (*B(100, 140), 1)], P['skin2'])      # the side turned away from the window
    con(c, left, P['skin_'], None or CON, .1, .1); con(c, right, P['skin_'], CON, .1, .1); c.restore()
    if th and bones():                                                                                                    # the line of the neck runs on under the shoulder; the long muscle from behind the ear to the pit; collar bones that begin at the pit with a hook and rise to the shoulder, a small shadow in the hollow above the near one
        with inside(c, S): area(c, B.row("37,229! 58,225! 47,218 41,211!"), P['skin2'])
        inn(c, B.row("57,184 58,197 55,209"), P['skin_'], INN, .02, .75); inn(c, B.row("-26,185 -26,197 -22,207"), P['skin_'], INN, .02, .75); inn(c, B.row("43,170 40,186 36,201 32,214"), P['skin_'], INN, .30, .55)
        inn(c, B.row("31,239 36,231 48,227 72,227 101,221"), P['skin_'], INN, .10, .60); inn(c, B.row("10,238 6,231 -6,227 -26,226 -49,219"), P['skin_'], INN, .10, .60)
    elif th and new('ndet'): inn(c, B.row("38,179 36,187 32,195"), P['skin_'], 1.5, .45, .8); inn(c, B.row("41,222 53,217 68,214 84,214"), P['skin_'], INN, .35, .75); inn(c, B.row("-3,222 -12,219 -22,217 -31,218"), P['skin_'], INN, .35, .75)      # the throat line fades out above the pearls, the collar bones leave the pit free, the far one is shorter
    elif th: inn(c, B.row("37,181 32,199 25,213"), P['skin_'], 1.7, .7, .3); inn(c, B.row("31,222 45,217 68,213 97,211"), P['skin_'], INN, .10, .7); inn(c, B.row("11,223 -3,218 -21,216 -36,217"), P['skin_'], INN, .10, .7)
    elif new('bodice'): inn(c, B.row("35,193 30,204 24,214"), P['skin_'], 1.6, .6, .5); inn(c, B.row("31,224 47,217 68,215 80,218"), P['skin_'], INN, .16, .75); inn(c, B.row("12,226 1,221 -16,221"), P['skin_'], INN, .16, .75)
    else: inn(c, B.row("37,184 31,200 24,213"), P['skin_'], 1.7, .5, .6); inn(c, B.row("36,221 60,213 96,216 122,225"), P['skin_'], INN, .3, .6); inn(c, B.row("10,223 -10,219 -38,227"), P['skin_'], INN, .3, .6)
    return S


def strung(c, k, P, u, neck=None):
    """A string of pearls with a drop. k: where it lies, from one side of the neck to the other (dense points). neck: the outline of the neck, for the shadow. The same on a posed body and in a portrait (ladies.py)."""
    r = 3.9 * u; n = max(9, int(round(len(k) / (1.94 * r)))); at = [k[int((i + .5) / n * (len(k) - 1))] for i in range(n)]
    if new('ndet') and new('throat'):                                                                                 # the string goes round the neck: towards its ends the beads stand closer, overlap and get smaller; each throws a small shadow on the skin
        n += 4; z = np.linspace(-1.13, 1.13, n); at = [(*k[int((math.sin(q) / math.sin(1.13) + 1) / 2 * (len(k) - 1))], .74 + .26 * math.cos(q) ** .8) for q in z]; at.sort(key=lambda q: q[2])
        with inside(c, neck) if neck is not None else contextlib.nullcontext():                  # a pearl at the edge of the neck throws its shadow on the neck, not into the room
            for x, y, f in at: c.drawPath(oval(x + 1.3 * u, y + 3.0 * u, r * f, r * f * .92), paint(P['skin2']))
        for x, y, f in at: R_ = r * f; c.drawPath(oval(x, y, R_, R_), paint(P['pearl_'])); c.drawPath(oval(x, y, R_ * .80, R_ * .80), paint(P['pearl2'])); c.drawPath(oval(x - .16 * R_, y - .16 * R_, R_ * .60, R_ * .60), paint(P['pearl']))
        at = [q[:2] for q in at]; low_ = max(at, key=lambda q: q[1]); c.drawPath(oval(low_[0] + 2.0 * u, low_[1] + r + 14.5 * u, 4.9 * u, 6.6 * u), paint(P['skin2']))
    else:
      for x, y in at: c.drawPath(oval(x, y, r, r), paint(P['pearl_'])); c.drawPath(oval(x, y, r * .80, r * .80), paint(P['pearl2'])); c.drawPath(oval(x - .16 * r, y - .16 * r, r * .60, r * .60), paint(P['pearl']))
    x, y = max(at, key=lambda q: q[1]); o = lambda dx, dy, a, d, m, al=None: c.drawPath(oval(x + dx * u, y + dy * u, a * u, d * u), paint(m, al)); y += r
    o(0, 1.6, 2.5, 2.7, P['gold_']); o(0, 1.6, 1.5, 1.7, P['gold']); fill(c, [(x, y + 2.8 * u, 1), (x + 3.4 * u, y + 8.6 * u, 0), (x + 5.4 * u, y + 13.4 * u, 0), (x, y + 19.4 * u, 0), (x - 5.4 * u, y + 13.4 * u, 0), (x - 3.4 * u, y + 8.6 * u, 0)], P['gold_'])
    fill(c, [(x, y + 4.6 * u, 1), (x + 2.6 * u, y + 9.2 * u, 0), (x + 4.3 * u, y + 13.3 * u, 0), (x, y + 18.1 * u, 0), (x - 4.3 * u, y + 13.3 * u, 0), (x - 2.6 * u, y + 9.2 * u, 0)], P['gold']); o(0, 13.0, 2.9, 3.6, P['gem']); o(.9, 14.4, 1.9, 2.0, P['gem2']); o(-1.0, 11.6, .9, 1.1, '#ffffff', .85)


def pearls(c, B, P, u):
    if new('throat'): B = Throat(B)
    if new('bodice'):                                                                                                     # bead beside bead, and the drop hangs by a ring from the lowest one, straight down in the picture
        k = line(tube.string(B.b, 213), step=1.) if tubes() else line(B.row("-26,186 -17,205 0,222 19,229 38,222 50,204 57,185" if bones() else "-26,186 -15,200 2,211 19,216 36,211 49,200 57,185" if new('throat') else "-13,187 -3,202 12,213 26,217 44,213 62,202 77,185"), step=1.); strung(c, k, P, u, tube.of(B.b).get('S_') if tubes() else None); return
    k = line(B.row("-14,188 4,206 28,212 56,201 75,184"), step=1.); n = 15
    if new('mid'): ink(c, k, 1.5, P['pearl_'], .02, .02, .9, weight=0)                                                       # the string between the beads
    for i in range(n):
        x, y = k[int((i + .5) / n * (len(k) - 1))]; c.drawPath(oval(x, y, 4.3 * u, 4.3 * u), paint(P['pearl_'])); c.drawPath(oval(x, y, 3.4 * u, 3.4 * u), paint(P['pearl2'])); c.drawPath(oval(x - .8 * u, y - .8 * u, 2.3 * u, 2.3 * u), paint(P['pearl']))
    x, y = B(22, 224); o = lambda dx, dy, a, d, m, al=None: c.drawPath(oval(x + dx * u, y + dy * u, a * u, d * u), paint(m, al)); o(0, 0, 5.8, 8.2, P['gold_']); o(0, 0, 4.8, 7.1, P['gold']); o(0, .4, 3.2, 5.2, P['gem']); o(1, 2.4, 2.3, 3.0, P['gem2']); o(-1.2, -2.2, .9, 1.4, '#ffffff', .85)


def puff(c, b, side, *a, **k):
    if new('sewn'): import sewn; one = sewn.puff                                                                          # sewn to the strap, not an egg on the chest
    else: one = puff_
    front = getattr(b, 'front_arm', {}).get(side)                                                                         # (shape, strokes, colour of the line) of a forearm that comes back towards us in front of this sleeve
    with beside(c, b, side):
        if front is None: return one(c, b, side, *a, **k)
        c.save(); c.clipPath(front[0], skia.ClipOp.kDifference, True); r = one(c, b, side, *a, **k); c.restore(); [con(c, [(*p, 0) for p in k], front[2], CON, x, y) for k, x, y in front[1]]; return r


def puff_(c, b, side, P, m='dress', trim='gold', long=.33, big=.040, over=None):
    """A short full sleeve, half a head long: held at the shoulder and at the hem, full of air between. Returns its shape. over: a shape that lies in front of it (an open fan)."""
    kind = side + ' arm'; lit, sh, dk, ln = cloth(P, m); S, E = b.J[side + ' shoulder'], b.J[side + ' elbow']; d = unit(E - S); n = np.array([-d[1], d[0]]); out = 1 if (S - b.J['spine top']) @ n > 0 else -1; n = n * out; L = float(np.hypot(*(E - S))) * long; e = b.ends(kind, long); a = abs((e[1] - e[0]) @ n) / 2; mid = (e[0] + e[1]) / 2; g = big * b.m1; L = max(L, .055 * b.m1)
    X = lambda x, y, k=0: (*(S + d * L * y + (mid - S - (mid - S) @ d * d) * y + n * x), k); lift = .030 * b.m1 / L
    set_ = new('bodice'); hang, right = set_in(b, side) if set_ else (0., True)
    K = [X(-a * .98, -.36, 1), X(-a * .45, -.40 - lift * .8), X(a * .35, -.42 - lift), X(a * .98 + g * .55, -.16), X(a + g * 1.02, .32), X(a + g * .86, .74), X(a + g * .10, 1.0, 1), X(a * .45, 1.17 if set_ else 1.10), X(-a * .40, 1.17 if set_ else 1.10), X(-a - g * .05, 1.0, 1), X(-a - g * .66, .72), X(-a - g * .70, .32), X(-a - g * .26, -.08)]
    if set_ and hang > 0:                                                                                                  # its inner side lies on the armhole, the seam that runs from the strap down to the armpit; as the arm rises it leaves it
        B = Chest(b); hole = B.row("135,218! 139,240 145,276 153,316" if right else "-75,223! -80,244 -86,280 -94,318"); p0, v = np.array(hole[0][:2]), np.array(K[3][:2]) - np.array(hole[0][:2]); r_ = float(np.hypot(*v)); mixed = lambda p, q, k_=0: (*(np.array(p[:2]) * (1 - hang) + np.array(q[:2]) * hang), k_)
        K[0] = mixed(K[0], hole[0], 1); K[1] = mixed(K[1], p0 + v * .20 + b.up * .24 * r_); K[2] = mixed(K[2], p0 + v * .58 + b.up * .33 * r_); K[12] = mixed(K[12], hole[1]); K[11] = mixed(K[11], hole[2]); K[10] = mixed(K[10], hole[3])
    moved_ = False; lines = [K[1:7], K[9:] + [K[0]]]
    if new('whole'):
        if set_ and hang > 0:                                                                                              # an arm that hangs before the breast: the sleeve covers it down to the band, until now a triangle of skin looked out beside the armhole
            for i, x_, y_ in ((10, -a - g * .22, .74), (11, -a - g * .16, .42), (12, -a * .92, .08)):
                p = X(x_, y_)
                if (np.array(K[i][:2]) - np.array(p[:2])) @ n > .004 * b.m1: K[i] = p; moved_ = True
        lines = [K[:7], K[9:] + [K[0]]]; k0, k1 = (whole.drawn(q) for q in lines); K = k0 + K[7:9] + k1                  # the paint ends where the pen goes
    import sewn; sewn.NOTES is not None and sewn.note(b, side, line(list(K) + [K[0]], step=2.))
    c.save(); over is not None and c.clipPath(over, skia.ClipOp.kDifference, True)
    area(c, K, lit); L_ = np.array(pen.LIGHT); far = -1 if n @ L_ > 0 else 1                                             # far: the side in the shadow, in the direction of n
    with inside(c, R0(K)):
        w = a + g; q = lambda x, y, k=0: X(far * x * w, y, k)
        area(c, [q(1.4, -.6, 1), q(.50, -.36, 1), q(.60, .06), q(.34, .34, 1), q(.74, .30, 1), q(.62, .54), q(.10, .60, 1), q(.40, .74, 1), q(-.30, .90, 1), q(-.44, 1.2, 1), q(1.4, 1.2, 1)] if new('mid') else [q(1.4, -.6, 1), q(.62, -.30, 1), q(.70, .02), q(.50, .20, 1), q(.72, .38), q(.30, .56, 1), q(.52, .70), q(-.06, .82, 1), q(.10, .93), q(-.62, 1.0, 1), q(-.6, 1.2, 1), q(1.4, 1.2, 1)], sh)
        calm(b) or area(c, [q(1.3, .50, 1), q(.86, .64), q(.60, .92, 1), q(.62, 1.15, 1), q(1.3, 1.15, 1)], dk, .55)
    con(c, lines[0], ln, CON, .04 if new('whole') else .1, .06); con(c, lines[1], ln, CON, .06, .04 if new('whole') else .1); new('whole') and (c.save(), c.clipPath(path(R0(K)), skia.ClipOp.kIntersect, True))      # no fold sticks out over the edge
    for x0, x1, y1 in ((-.74, -.88, .74), (-.46, -.56, .50), (-.20, -.24, .80), (.10, .12, .38), (.36, .46, .78), (.62, .86, .52), (.82, 1.0, .84)) if set_ else ((-.62, -.80, .56), (-.18, -.24, .34), (.22, .30, .50), (.58, .84, .60)): inn(c, [X(x0 * a, 1.03), X((x0 * .7 + x1 * .3) * (a + g * .3), .82), X(x1 * (a + g * .6), y1)], ln, INN, .04, .75)
    if set_ and hang > .5 and not moved_:
        for t in (("131,222 148,212 170,216 184,228", "134,238 150,234 166,240", "139,262 152,262 162,270") if right else ("-71,222 -86,212 -106,216 -118,228", "-75,238 -90,234 -104,240", "-80,262 -92,262 -100,270")): inn(c, B.row(t), ln, INN, .03, .8)
    for x0, x1, y1 in () if set_ and hang > .5 and not moved_ else ((-.40, -.52, .06), (.12, .20, -.06), (.55, .82, .10)): inn(c, [X(x0 * a, -.38 - lift * .8), X((x0 + x1) / 2 * a, -.2), X(x1 * (a + g * .5), y1)], ln, INN, .04, .75)
    new('whole') and c.restore(); h = .016 * b.m1 / L; w_ = 1.16 if set_ else 1.08                                                                     # the cuff goes round the arm
    band = [X(a * .98 + g * .10, .985, 1), X(a * .45, w_), X(-a * .40, w_), X(-a * .98 - g * .06, .985, 1), X(-a * .96, .985 + h, 1), X(-a * .42, w_ + h), X(a * .46, w_ + h), X(a * .98 + g * .03, .985 + h, 1)]; area(c, band, P[trim])
    with inside(c, R0(band)): area(c, [X(far * a * .1, .9, 1), X(far * a * 1.9, .9, 1), X(far * a * 1.9, 1.6, 1), X(far * a * .02, 1.6, 1)], P[trim + '2'])
    con(c, band[:4], P[trim + '_'], INN, .02, .02); con(c, band[4:], P[trim + '_'], INN, .02, .02); c.restore(); return path(R0(K))


def gown(c, b, B, P, m='dress', trim='gold', t0=.70, hang=.45, throw=(), long=None, gem=True):
    """The high-waisted column: a wide shallow neckline, the breast held above a narrow band, and from the band everything hangs. As far down as the rings go. hang: how much of the hip shows through the cloth."""
    lit, sh, dk, ln = cloth(P, m); u = b.u; cm = b.m1 / 100; b.strap = trim; band = b.front('trunk', t0, .012); l0, r0 = band[0], band[-1]; bd = lambda f: band[int(round(min(max(f, 0), 1) * (len(band) - 1)))]; ax = unit(r0 - l0)
    set_ = new('bodice'); neckl = B.row("-70,222! -73,248 -62,281 -40,304 -13,313 26,313 70,303 106,279 125,248 %s!" % ("130,224.5" if new('sewn') else "130,217") if set_ else "-86,240! -74,272 -50,300 -16,313 26,313 76,301 116,276 142,238!"); e80, e75 = b.ends('trunk', .80), b.ends('trunk', .75); sewn_ = None
    if new('sewn') and set_: import sewn; sewn_ = sewn.band(b); neckl = sewn_[0] if sewn_ else neckl
    bl, br = [e80[0] - b.rt * 1.0 * cm, e75[0] - b.rt * 1.9 * cm], [e80[1] + b.rt * .6 * cm, e75[1] + b.rt * 1.5 * cm]                    # the breast stands out a little past the band
    bust = neckl + [(*B(176, 262), 0), (*br[0], 0), (*br[1], 0), (*r0, 1)] + [(*p, 0) for p in band[::-1][5:-5:6]] + [(*l0, 1), (*bl[1], 0), (*bl[0], 0), (*B(-104, 270), 0)]
    if new('whole'): bust = neckl + whole.drawn([(*r0, 0), (*br[1], 0), (*br[0], 0), (*B(176, 262), 0), (*B(142, 238), 0)])[::-1] + [(*p, 0) for p in band[::-1][5:-5:6]] + whole.drawn([(*l0, 0), (*bl[1], 0), (*bl[0], 0), (*B(-104, 270), 0), (*B(-86, 240), 0)])      # the cloth ends at the drawn flank, also under the arm
    if long is None:
        # the skirt: held by the band, a little of belly and hip, then straight down
        T = [.60, .46, .30, .14, 0, -.18]; Lx, Rx = [l0], [r0]
        for i, t in enumerate(T):
            l, r = b.ends('trunk', t); down = lambda p, q: p + (q - p) @ b.up * b.up; l_, r_ = down(l0, l), down(r0, r); Lx.append(l_ + (l - l_) * hang - b.rt * (.9 + .45 * i) * cm); Rx.append(r_ + (r - r_) * hang + b.rt * (.9 + .55 * i) * cm)
        skirt = [(*p, 0) for p in band[::6]] + [(*r0, 1)] + [(*p, 0) for p in Rx[1:]] + [(*Rx[-1], 1), (*Lx[-1], 1)] + [(*p, 0) for p in Lx[1:][::-1]] + [(*l0, 1)]; area(c, skirt, lit)
        def at_(f, y): k = min(max(y, 0), 1) * (len(Lx) - 1); i = min(int(k), len(Lx) - 2); w = k - i; return (Lx[i] * (1 - w) + Lx[i + 1] * w) * (1 - f) + (Rx[i] * (1 - w) + Rx[i + 1] * w) * f
        z = lambda f, y, k=0: (*(at_(f, y) + (bd(f) - at_(min(max(f, 0), 1), 0)) * max(0, 1 - y * 2.2)), k)
        with inside(c, R0(skirt)):
            area(c, [z(.60, -.0, 1), z(.655, .10), z(.62, .26), z(.68, .46), z(.655, .72), z(.69, 1, 1), z(1.3, 1, 1), z(1.3, 0, 1)], sh)
            for f, y0, y1, w, d in ((.10, .0, .70, .035, .0), (.27, .0, .40, .03, .0), (.42, .0, .98, .045, .01)): area(c, [z(f, y0, 1), z(f + w + d, (y0 + y1) * .45), z(f + d, y1, 1), z(f + d * .3, (y0 + y1) * .4)], sh)
            area(c, [z(.80, .0, 1), z(.86, .2), z(.83, .5), z(.88, 1, 1), z(.95, 1, 1), z(.90, .5), z(.92, .2)], dk, .55)
            area(c, [(*p, 0) for p in band[::6]] + [(*(p - b.up * (1.5 + 1.2 * math.sin(i * 1.9)) * cm), 0) for i, p in list(enumerate(band[::6]))[::-1]], sh)      # the band's shadow
        for q in throw: thrown(c, [R0(skirt)], q, P, m, b=b)
        for f, y1, d in ((.06, .36, .0), (.19, .20, .01), (.29, .55, .01), (.44, .94, .012), (.56, .30, .01), (.655, .62, .01), (.78, .26, .01), (.88, .75, .01)): inn(c, [z(f, .0), z(f + d * .6, y1 * .5), z(f + d, y1)], ln, INN, .03, .8)
        con(c, [(*l0, 0)] + [(*p, 0) for p in Lx[1:]], ln, CON, .05, .02); con(c, [(*r0, 0)] + [(*p, 0) for p in Rx[1:]], ln, CON, .05, .02)
    else: skirt = long
    # the breast: two soft forms, gathered into the band. M(f, h): f along the band, h from the band (0) to the neckline (1)
    area(c, bust, lit); nk = line(neckl, step=2.); nx = (nk - l0) @ ax / max(1, np.hypot(*(r0 - l0)))
    def M(f, h, k=0): p = bd(f) + ax * (f - min(max(f, 0), 1)) * np.hypot(*(r0 - l0)); q = nk[int(np.abs(nx - min(max(f, .02), .93)).argmin())]; q = q + ax * ((p - q) @ ax) * (0 if .02 < f < .93 else 1); return (*(p + (q - p) * h), k)
    with inside(c, R0(bust)):
        two = [[M(.40, .56, 1), M(.45, .30), M(.54, .17), M(.63, .15), M(.675, .60, 1), M(.70, .30), M(.79, .34), M(.855, .62), M(.87, 1.0), M(.88, 1.4, 1), M(1.5, 1.4, 1), M(1.5, -.4, 1), M(.40, -.4, 1)] if new('mid') else [M(.40, .50, 1), M(.435, .33), M(.50, .25), M(.555, .27), M(.575, .46, 1), M(.60, .24), M(.68, .25), M(.70, .52, 1), M(.735, .30), M(.81, .42), M(.862, .66), M(.885, 1.0), M(.90, 1.4, 1), M(1.5, 1.4, 1), M(1.5, -.4, 1), M(.40, -.4, 1)],
               [M(.40, .56, 1), M(.36, .26), M(.27, .13), M(.17, .10), M(.125, .28, 1), M(.09, .08), M(-.02, .10, 1), M(-.4, .1, 1), M(-.4, -.4, 1), M(.40, -.4, 1)] if new('mid') else [M(.40, .50, 1), M(.37, .32), M(.30, .23), M(.255, .25), M(.235, .42, 1), M(.20, .22), M(.11, .24), M(.04, .36), M(-.03, .54, 1), M(-.4, .5, 1), M(-.4, -.4, 1), M(.40, -.4, 1)]]
        whole.shade(c, two + [[M(.394, .36, 1), M(.406, .36, 1), M(.406, -.4, 1), M(.394, -.4, 1)]], sh) if new('whole') else [area(c, q, sh) for q in two]      # the shadows of the two breasts are one: laid side by side they left a hair of light
        calm(b) or area(c, [M(1.0, .60, 1), M(.94, .30), M(.80, .12), M(.62, .06, 1), M(.62, -.3, 1), M(1.4, -.3, 1), M(1.4, .6, 1)], dk, .55)
    for q in throw: thrown(c, [R0(bust)], q, P, m, b=b)
    for f, g_, h in ((.12, .15, .46), (.27, .30, .22), (.335, .355, .34), (.52, .525, .24), (.60, .63, .56), (.72, .72, .28), (.86, .83, .48)) if set_ else ((.10, .12, .34), (.20, .225, .52), (.31, .30, .30), (.47, .48, .34), (.545, .565, .60), (.655, .675, .40), (.715, .705, .66), (.83, .80, .36)): inn(c, [M(f, .02), M((f + g_) / 2, h * .5), M(g_, h)], ln, INN, .03, .8)
    inn(c, [M(.40, .98), M(.405, .80), M(.40, .62)], ln, INN, .1, .7); inn(c, [M(.925, .90 if new('sewn') else 1.02), M(.90, .74 if new('sewn') else .78), M(.855, .52)], ln, INN, .05, .7)      # it begins under the band: its end stood above the shoulder like a hair
    con(c, [(*l0, 0), (*bl[1], 0), (*bl[0], 0), (*B(-104, 270), 0), (*B(-86, 240), 0)], ln, CON, .05, .1); con(c, [(*r0, 0), (*br[1], 0), (*br[0], 0), (*B(176, 262), 0), (*B(142, 238), 0)], ln, CON, .05, .1)
    # band and neckline in gold
    w = .85 * cm; bandK = [(*(p + b.up * w), 0) for p in band[::4]] + [(*(band[-1] + b.up * w), 1), (*(band[-1] - b.up * w), 1)] + [(*(p - b.up * w), 0) for p in band[::-4]] + [(*(band[0] - b.up * w), 1), (*(band[0] + b.up * w), 1)]; area(c, bandK, P[trim])
    with inside(c, R0(bandK)): area(c, [(*(bd(.60) + b.up * 3 * cm), 1), (*(bd(.62) - b.up * 3 * cm), 1), (*(r0 + b.rt * 9 * cm - b.up * 4 * cm), 1), (*(r0 + b.rt * 9 * cm + b.up * 4 * cm), 1)], P[trim + '2'])
    for s in (1, -1): con(c, [(*(p + b.up * w * s), 0) for p in band[::4]] + [(*(band[-1] + b.up * w * s), 0)], P[trim + '_'], INN, .02, .02)
    T_ = neckl + B.row(("138.5,226.5! 133,252" if new('sewn') else "138,221! 133,252") + " 112,287 74,312 27,322 -16,322 -46,312 -70,286 -81,250 -78,226!" if set_ else "148,243! 121,282 79,309 27,322 -19,322 -56,309 -82,277 -93,244!"); T_ = sewn_[1] if sewn_ else T_; c.save(); sewn_ and c.clipPath(sewn.above(b), skia.ClipOp.kDifference, True); area(c, T_, P[trim])
    with inside(c, R0(T_)): area(c, B.row("48,300! 76,300 116,275 142,230! 170,240! 124,300 80,320 46,330!"), P[trim + '2'])
    con(c, T_, P[trim + '_'], INN, .02, .02, closed=True); c.restore(); x, y = bd(.40); o = lambda dx, dy, a, d, m, al=None: gem and c.drawPath(oval(x + dx * u, y + dy * u, a * u, d * u), paint(P[m] if m in ('gold', 'gold_', 'gem', 'gem2') else m, al)); o(0, 0, 9.4, 11.4, 'gold_'); o(0, 0, 8.2, 10.2, 'gold'); o(0, .3, 5.6, 7.6, 'gem'); o(1.6, 3.2, 4.0, 4.6, 'gem2'); o(-2, -3.0, 1.5, 2.2, '#ffffff', .85)
    b.gown_ = path(R0(bust)), skirt if isinstance(skirt, skia.Path) else path(R0(skirt)); return b.gown_


def skirt(c, b, P, m='dress', trim='gold', t0=.70, hem=.02, flare=.10, inward=.12, sway=0., length=None, throw=(), waves=9, knee=True, grips=(), own=None, hems=((.905, .945), (.962, .975))):
    """From the band down to the floor: cloth that hangs from the body, is pushed out where a hip, a knee or a heel stands, and falls straight from there. sway: metres at the hem, to the right of the picture.
    What the body sinks (a curtsy) lies round it as more cloth: length = metres of cloth from the band to the hem. Returns its shape; then gown(..., long=this).
    own(g): somebody else's shadow and folds, in place of a lady's: (shapes, strokes) in the places g(f, y), f across, y from the band to the hem. hems: the ribbons above the hem."""
    import skirt as SK
    if new('fall') and not (own or grips or throw or length) and SK.quiet(b): s = SK.Skirt(b, b.front('trunk', t0, .012), SK.carries(b), full=.95, train=.08, m=m, sway=sway + b.cloth('hem'), seed=sum(map(ord, b.who))); return s.draw(c, P, hems, trim, shoes=False)      # whoever stands wears the quiet one
    lit, sh, dk, ln = cloth(P, m); cm = b.m1 / 100; band = b.front('trunk', t0, .012); l0, r0 = band[0], band[-1]; bd = lambda f: band[int(round(min(max(f, 0), 1) * (len(band) - 1)))]
    H = b.J3['hips middle']; X3, F3 = b.c['right'] * (-1 if b.mirror else 1), b.c['fwd'] * (1, 1, 0); F3 = F3 / np.linalg.norm(F3); T_, _, R_ = b.R['trunk']; q = np.concatenate([R_[np.array(T_) < t0].reshape(-1, 3), b.R['left leg'][2].reshape(-1, 3), b.R['right leg'][2].reshape(-1, 3)]); x = (q - H) @ X3; z0 = float(b.ring('trunk', t0)[1][2]); n = 15; Z = np.linspace(z0, hem, n); dz = Z[0] - Z[1]
    r_ = (b.ring('trunk', t0, .012)[0] - H) @ X3; eL, eR = [r_.min()], [r_.max()]
    for z in Z[1:]:
        k = np.abs(q[:, 2] - z) < dz * .75; eL.append(min((x[k].min() - .018) if k.any() else 9, eL[-1] + inward * dz)); eR.append(max((x[k].max() + .018) if k.any() else -9, eR[-1] - inward * dz))
    v = np.linspace(0, 1, n); more = max(0, (length or .71 * PEOPLE[b.who]['height']) - (z0 - hem)); fl = (flare + .85 * more) * v ** (1.7 + 1.5 * min(1, more * 3)); eL, eR = np.array(eL) - fl, np.array(eR) + fl
    for _ in range(2): eL[1:-1], eR[1:-1] = (np.convolve(e, [.25, .5, .25], 'valid') for e in (eL, eR))
    sway = sway + b.cloth('hem')                                                                                       # the hem comes after the hips and swings on
    eL, eR = eL + sway * v ** 1.5, eR + sway * v ** 1.5; pt = lambda X, z, d=0.: b.at(H * (1, 1, 0) + X3 * X + (0, 0, z) - F3 * d); Lx, Rx = [np.array([pt(X, z) for X, z in zip(e, Z)]) for e in (eL, eR)]; Lx[0], Rx[0] = l0, r0
    for p, a in grips:                                                                                                  # (place of the hand, how firmly it holds 0..1)
        E = Lx if p[0] < b.at(H)[0] else Rx; j = int(np.abs(E[:, 1] - p[1]).argmin()); j = min(max(j, 2), n - 4); w = np.array([max(0, 1 - ((j - i) / max(1, j - .3)) ** 1.1) if i <= j else max(0, 1 - (i - j) / (n - 1 - j)) ** 1.6 for i in range(n)]); E += (np.asarray(p, float) - E[j]) * (w * a)[:, None]
        sg = -1 if E is Lx else 1; x_ = p[0] + sg * np.linspace(0, 9 * cm, n - j) ; E[j:, 0] = E[j:, 0] * (1 - a) + a * (np.maximum if sg > 0 else np.minimum)(E[j:, 0], x_)
    xc, w = (eL[-1] + eR[-1]) / 2, (eR[-1] - eL[-1]) / 2; hp = lambda f: (lambda a, r: pt(xc + w * math.cos(a), hem, .78 * w * math.sin(a) * r))(math.acos(max(-1, min(1, 2 * f - 1))), 1 + .05 * math.sin(f * waves * 2 * math.pi + 1)); hemline = np.array([hp(f) for f in np.linspace(0, 1, 28)])
    def g(f, y, k=0):
        y_ = min(max(y, 0), 1) * (n - 1); i = min(int(y_), n - 2); a = y_ - i; f_ = min(max(f, 0), 1); p = (Lx[i] * (1 - a) + Lx[i + 1] * a) * (1 - f) + (Rx[i] * (1 - a) + Rx[i + 1] * a) * f; return (*(p + (hp(f_) - (Lx[-1] * (1 - f_) + Rx[-1] * f_)) * max(y, 0) ** 2.2 + (bd(f) - (l0 * (1 - f_) + r0 * f_)) * max(0, 1 - y * 3)), k)
    K = [(*p, 0) for p in band[::6]] + [(*r0, 1)] + [(*p, 0) for p in Rx[1:-1]] + [(*Rx[-1], 1)] + [(*p, 0) for p in hemline[1:-1][::-1]] + [(*Lx[-1], 1)] + [(*p, 0) for p in Lx[1:-1][::-1]] + [(*l0, 1)]; shape = path(R0(K)); area(c, K, lit)
    # a knee that pushes the cloth: folds run from it to the hem behind
    kn = None
    if knee:
        ks = [(b.J3[s + ' knee'] - H) for s in ('left', 'right')]; k3 = max(ks, key=lambda p: abs(p @ X3) - .3 * (p @ F3)); kx = k3 @ X3
        if abs(kx) > .09: zk = (k3 + H)[2]; y = (z0 - zk) / (z0 - hem); i = int(y * (n - 1)); kn = ((kx - eL[i]) / (eR[i] - eL[i]), y, -1 if kx < 0 else 1)
    with inside(c, shape):
        shades, strokes = own(g) if own else ((), ()); [area(c, K_, sh) for K_ in shades]
        own or area(c, [g(.60, 0, 1), g(.645, .08), g(.62, .20), g(.67, .36), g(.63, .52, 1), g(.70, .60), g(.66, .78), g(.70, 1.02, 1), g(1.4, 1.02, 1), g(1.4, 0, 1)], sh)
        for f, y0, y1, w_, d in () if own else ((.10, .0, .34, .035, .0), (.27, .0, .22, .03, .0), (.43, .0, .46, .04, .01)): area(c, [g(f, y0, 1), g(f + w_ + d, (y0 + y1) * .45), g(f + d, y1, 1), g(f + d * .3, (y0 + y1) * .4)], sh)
        for f, y0, w_, d in () if own else ((.12, .56, .045, .03), (.30, .40, .06, .02), (.50, .62, .05, .0)): area(c, [g(f + d, y0, 1), g(f + d * .4 + w_ * .55, (y0 + 1) * .55), g(f + w_, 1.02, 1), g(f - w_ * .6, 1.02, 1), g(f + d * .3, (y0 + 1) * .52)], sh)
        own or calm(b) or area(c, [g(.80, .0, 1), g(.86, .2), g(.82, .5), g(.90, 1.02, 1), g(.97, 1.02, 1), g(.91, .5), g(.93, .2)], dk, .6)
        area(c, [(*p, 0) for p in band[::6]] + [(*(p - b.up * (1.5 + 1.2 * math.sin(i * 1.9)) * cm), 0) for i, p in list(enumerate(band[::6]))[::-1]], sh)
        if kn: f, y, s_ = kn; area(c, [g(f - s_ * .02, y - .02, 1), g(f - s_ * .16, y + .10), g(f - s_ * .30, 1.02, 1), g(f - s_ * .10, 1.02, 1), g(f - s_ * .07, y + .14)], sh)
        for t in throw: thrown(c, [shape], t, P, m, b=b)
        for y0, y1 in hems:
            q = [g(f, y0) for f in np.linspace(-.05, 1.05, 14)] + [g(f, y1) for f in np.linspace(-.05, 1.05, 14)[::-1]]; area(c, q, P[trim])
            with inside(c, R0(q)): area(c, [g(.66, .8, 1), g(.69, 1.05, 1), g(1.4, 1.05, 1), g(1.4, .8, 1)], P[trim + '2'])
    for K_ in strokes: inn(c, K_, ln, INN, .03, .8)
    for f, y1, d in () if own else ((.06, .20, .0), (.19, .12, .01), (.29, .32, .01), (.44, .50, .012), (.56, .18, .01), (.655, .36, .01), (.78, .15, .01), (.88, .44, .01)): inn(c, [g(f, .0), g(f + d * .6, y1 * .5), g(f + d, y1)], ln, INN, .03, .8)
    held = max([a for _, a in grips], default=0) > .3
    for f, y0, d in () if own else ((.09, .60, .03), (.27, .44, .02), (.40, .74, .01), (.57, .52, .0), (.70, .66, -.01), (.86, .50, -.03)):
        if kn and (.2 < f < .5 if kn[2] < 0 else .5 < f < .8) or held and (f < .35 or f > .8): continue
        inn(c, [g(f, .99), g(f + d * .5, (y0 + 1) / 2), g(f + d, y0)], ln, INN, .03, .8)
    if held:
        c.save(); c.clipPath(shape, True)
        for p, a in grips: e = -1 if p[0] < b.at(H)[0] else 1; p = np.asarray(p, float); [inn(c, [(*(p + (-e * .5 * cm, 1.0 * cm)), 0), (*((p + q[:2]) / 2 + np.array([-e * 1.5 * cm, 0])), 0), (*q[:2], 0)], ln, INN, .03, .7) for q in (g(.5 + e * .41, .86), g(.5 + e * .25, .92))]
        c.restore()
    if kn: f, y, s_ = kn; [inn(c, [g(f - s_ * .03, y + a), g(f - s_ * .15, y + a + .16), g(f - s_ * e, 1 - q_)], ln, INN, .25, .5) for a, e, q_ in ((.0, .34, .10), (.06, .22, .02))]
    con(c, [(*p, 0) for p in Lx], ln, CON, .04, .02); con(c, [(*p, 0) for p in Rx], ln, CON, .04, .02); con(c, [(*p, 0) for p in hemline], ln, CON, .02, .02); return shape


ARM = ((0, .6, .95, 1.25, 1.6, 1.9), (.268, .260, .238, .226, .184, .150))                                              # how wide a woman's bare arm is, in heights of the drawn head: shoulder 0, elbow 1, wrist 2. Measured on two real frames, reading error .015


WRIST = ((0, .6, .95, 1.25, 1.6, 1.9), (.272, .264, .240, .222, .170, .130))                                            # the same with two more frames: .31 and .34 of E at 1.85, upper arm up to .75


def arm_scale(b, kind, slim=(1., 1., 1.)):
    """By how much the rings of the posed arm grow so that the drawn arm has those widths; what is nearer to us stays larger. slim: a factor for shoulder, elbow, wrist."""
    T, F = (.55, .78, 1.24, 1.6, 1.86), []; q = [b.J[kind.split()[0] + j] for j in (' shoulder', ' elbow', ' wrist')]; far_ = sum(float(np.hypot(*(z - a))) for a, z in zip(q, q[1:])) / (HEAD * b.u); more = float(np.interp(far_, (1.3, 2.1), (1., 1.17)))        # the arms of the two frames are a third shorter: a long arm of the same width would look like a stick
    for t in T: e = b.ends(kind, t, 0.); near = b.metre(np.mean(b.ring(kind, t)[0], 0)) / b.m1; F.append(float(np.clip(np.interp(t, *(WRIST if trial('wrist') else ARM)) * more * HEAD * b.u * near / max(1e-6, float(np.hypot(*(e[1] - e[0])))), .80, 1.45)))
    return lambda t: float(np.interp(t, T, F) * np.interp(t, (0, 1, 2), slim))


def together(a, *more):
    """One shape out of several. Now and then Skia cannot join two that touch along an edge, and the work stops there with an error; moved by a hair it can (pen._op)."""
    for q in more:
        a, q = path(a), path(q); want = _inner(a) + _inner(q)
        for d in (0, .017, -.031, .083):
            r = skia.Path(q); r.offset(d, d * .7); r = pen._op(a, r, skia.PathOp.kUnion_PathOp, lambda a: a)
            if all(r.contains(*p) for p in want): break                                                               # sometimes a piece is missing and no error is reported: an elbow without skin
        else: r = _by_mask(a, q)
        a = r
    return a


def _rings(p, n=70):
    """Every closed line of a path as points."""
    m, R = skia.PathMeasure(p, True), []
    while True:
        L = m.getLength()
        if L > 2: R.append(np.array([(q.x(), q.y()) for q in (m.getPosTan(L * i / n)[0] for i in range(n))]))
        if not m.nextContour(): return R


def _inner(p):
    """Some points that surely lie inside this shape."""
    return [tuple(map(float, x)) for R in _rings(p, 12) for k in (.45, .85) for x in R.mean(0) + (R - R.mean(0)) * k if all(p.contains(float(x[0] + u), float(x[1] + v)) for u, v in ((1, 1), (-1, 1), (1, -1), (-1, -1)))]


def _by_mask(a, q, Z=3):
    """The union by painting both and going round the paint: slower, never wrong."""
    A = [_rings(p, 160) for p in (a, q)]; P = np.concatenate([r for x in A for r in x]); lo = np.floor(P.min(0)) - 4; w, h = ((np.ceil(P.max(0)) + 4 - lo) * Z).astype(int); m = np.zeros((min(h, 9000), min(w, 9000)), np.uint8)
    for x in A: cv2.fillPoly(m, [np.round((r - lo) * Z * 16).astype(np.int32) for r in x], 255, cv2.LINE_AA, 4)
    return path([(*map(float, p), 0) for p in max(cv2.findContours((m > 127).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea)[::2 * Z, 0] / Z + lo])


def over_itself(b, side):
    """Do the two halves of this arm lie over each other in the picture, with less than 30 degrees between them? Then no single outline runs round both: Body.limb() from shoulder to wrist gives two short arcs, and the arm is gone. Draw the halves one after the other."""
    S, E, H = (b.J[side + k] for k in (' shoulder', ' elbow', ' wrist')); return float(unit(E - S) @ unit(H - E)) < -.86


def once_round(shape, start, n=90):
    """n points once round a closed shape, beginning and ending where it comes nearest to start."""
    m = skia.PathMeasure(shape, True); L = m.getLength(); K = np.array([(q.x(), q.y()) for q in (m.getPosTan(L * i / n)[0] for i in range(n))]); return np.roll(K, -int(np.hypot(*(K - start).T).argmin()), 0)


def comes_back(b, side):
    """Does the forearm fold back over its upper arm, and in front of it (nearer to us)?"""
    kind = side + ' arm'; m = lambda t: float(b.far(b.ring(kind, t)[0]).mean()); return float(b.axis(kind, .7) @ b.axis(kind, 1.4)) < -.25 and m(1.45) < m(.55) - .01


def from_the_hem(up, U, n=160):
    """The outline of an upper arm with its elbow, from the sleeve down, round the elbow and up to the sleeve again: one line, without the edge under the sleeve."""
    u, v = (np.asarray(k[0], float) for k in U); K = once_round(path(up), (u + v) / 2, n); step = float(np.hypot(*np.diff(K, axis=0).T).mean()); i = int(np.hypot(*(u - v)) / 2 / step) + 1; return [K[i:-i]]      # float: two edges with the same number of points come as an array of objects, on which hypot fails


def strokes(b, side, K, up):
    """The outline of a forearm with its elbow (K, once round from the wrist) that lies in front of its upper arm: where it crosses the skin of the upper arm it is one thing with it, so the line comes from the crook and runs out before it reaches the elbow."""
    E, n = b.J[side + ' elbow'], len(K); up = path(up); on = [up.contains(*map(float, p)) for p in K]; run = [i for i, x in enumerate(on) if x]
    if len(run) < 4: return [(sparse(K, 12), .02, .02)]
    cut = max(range(len(run) - 1), key=lambda i: run[i + 1] - run[i]) if len(run) > 1 else 0; run = max((run[:cut + 1], run[cut + 1:]), key=len) if run[cut + 1] - run[cut] > 3 else run; i, j = run[0], run[-1]
    if np.hypot(*(K[i] - E)) < np.hypot(*(K[j] - E)): K = K[::-1]; i, j = n - 1 - j, n - 1 - i
    m = i + max(3, int((j - i) * .38)); return [(sparse(K[:m + 1], 12), .02, min(.5, (m - i) / max(1, m))), (sparse(K[j:], 12), .02, .02)]


def below_edge(b, side, thin, T):
    """The rings of an elbow whose forearm comes back over the upper arm, cut off at the straight run of the forearm's upper edge: in the crook they stand up to 2 cm above it (a bump, then a hook in the outline)."""
    kind = side + ' arm'; e1, e2 = (np.array(b.ends(kind, t, 0., thin(t))) for t in (1.66, 1.44)); n = e2.mean(0) - e1.mean(0); n = unit(np.array([-n[1], n[0]])); n = n if (b.J[side + ' shoulder'] - e1.mean(0)) @ n > 0 else -n; p, q = (max(e, key=lambda x: x @ n) for e in (e1, e2)); v = unit(q - p); m = np.array([-v[1], v[0]]); m = m if m @ n > 0 else -m
    return [K - np.maximum(0., (K - p) @ m)[:, None] * m for K in (b.at(b.ring(kind, t, 0., thin(t))[0]) for t in T)]


def LIMBS_():
    import body; return body.LIMBS if body.LIMBS is not None else []


def bare_arm(c, b, side, *a, **k):
    bit = whole.last_bit(b, side) if new('whole') and side not in getattr(b, 'arm_end', {}) else None
    if bit is None:
        with beside(c, b, side): limb, dark = bare_arm_(c, b, side, *a, **k)
        if not new('whole') or side in getattr(b, 'arm_end', {}): return limb, dark
        L = whole.Limb(limb, lambda: None); L.shape = getattr(b, 'arm_shape', {}).get(side) if np.linalg.norm(np.subtract(b.J3[side + ' wrist'], b.c['at'])) < np.linalg.norm(np.subtract(b.J3[side + ' elbow'], b.c['at'])) else None; return whole.painted(c, b, side, L, dark)
    with beside(c, b, side):
        c.save(); c.clipPath(bit, skia.ClipOp.kDifference, True); limb, dark = bare_arm_(c, b, side, *a, **k); c.restore(); front = getattr(b, 'front_arm', {}).get(side)
        if front is not None and new('sewn'):                                                                             # the forearm comes back over its upper arm: only the forearm waits for the hand. The upper arm under that last bit was left out too, and one saw the room there
            notes, wide, g, over_ = len(LIMBS_()), skia.Paint(Style=skia.Paint.kStrokeAndFill_Style, StrokeWidth=3.), skia.Path(), skia.Path(); wide.getFillPath(bit, g); wide.setStrokeWidth(max(.5, pen.onpaper(c, CON) - .6)); wide.getFillPath(path(front[0]), over_)
            c.save(); c.clipPath(g, skia.ClipOp.kIntersect, False); c.clipPath(over_, skia.ClipOp.kDifference, True); bare_arm_(c, b, side, *a, **k); c.restore(); del LIMBS_()[notes:]
    def rest(bit=bit, soft=not new('sewn')):                                                                              # with a hard edge the same picture lies on itself; the soft one left a hair of light where the edge ran through the shadow
        notes, st, g = len(LIMBS_()), skia.Paint(Style=skia.Paint.kStrokeAndFill_Style, StrokeWidth=3.), skia.Path(); st.getFillPath(bit, g)
        with beside(c, b, side): c.save(); c.clipPath(g, skia.ClipOp.kIntersect, soft); bare_arm_(c, b, side, *a, **k); c.restore()
        del LIMBS_()[notes:]
    t = whole.before_head(b, side)                                                                                        # painted a second time with a hard edge: the same picture lies on itself; a soft edge left a hair across the shadow
    return whole.painted(c, b, side, whole.Limb(limb, whole.Rest(rest, None if t is None or t > 1.78 else lambda: rest(whole.last_bit(b, side, t, 1.80), False))), dark)


def sliver(K, n, dark, wide):
    """A crease that runs along the shadow of its arm leaves a hair of light between the two. -> that strip, or None. n: from the crease away from its own wedge; dark: the shadows; wide: up to so many points it is a hair and no longer cloth."""
    Q = np.asarray(pen.line([(*p, 0) for p in K], step=3.), float)[:, :2]; D = np.arange(1., wide * 2.2, 1.); gap = np.array([next((d for d in D if any(s.contains(*map(float, q + n * d)) for s in dark)), 99.) for q in Q]); on = np.flatnonzero((gap > 1.5) & (gap <= wide))
    if len(on) < max(4, .6 * len(Q)) or (gap[on[0]:on[-1] + 1] > wide).any(): return None                                                                      # only at one end: there the light runs out between the two by itself
    far = np.abs(np.arange(len(Q))[:, None] - on[None]).min(1) * 3.; f = np.where(gap <= wide, gap + 1.5, np.minimum(gap, wide) * np.clip(1 - far / (5 * wide), 0, 1) ** 1.6)      # where the gap opens the strip runs out along the crease into a point: cut off there it was a square end
    k = np.flatnonzero(f > .05); i, j = max(0, k[0] - 1), k[-1] + 2; return [(*p, 1) for p in Q[i:j]] + [(*p, 0) for p in (Q + n * f[:, None])[i:j][::-1]]


def crease(c, K, ln, sh, w=0., side=1, a=.05, b_=.75, later=None, dark=None):
    """A crease in thin cloth: a line, and on one side of it a pointed wedge of shadow (coats.fold). later: a list that keeps both, to be painted together."""
    if new('bareline'): w = 0.
    K = [np.asarray(p, float) for p in K]; m = K[len(K) // 2]; d = unit(K[-1] - K[0]); n = np.array([-d[1], d[0]]) * side
    V = [(*K[0], 1), (*m, 0), (*K[-1], 1), (*(K[-1] * .4 + m * .6 + n * w * .8), 0), (*(m * .6 + K[0] * .4 + n * w), 0)]
    if later is not None: later.append((V if w else None, [(*p, 0) for p in K], a, b_)); return
    w and area(c, V, sh); hair = sliver(K, -n, *dark) if dark and new('hair') else None; hair and area(c, hair, sh); inn(c, [(*p, 0) for p in K], ln, INN, a, b_)


def gloved(c, b, side, P, all_, darkU, thin, edge=.66, hem=.40, upper=None, darkF=None):
    """A long glove over the arm that has just been painted in its colour: skin from the sleeve down to its edge, the edge itself, creases in the crook of the elbow and at the wrist."""
    kind = side + ' arm'; cm = b.m1 / 100; ln, sh = P['glove_'], P['glove2']; e = b.ends(kind, edge, .004, thin(edge)); ax = b.axis(kind, edge - .08); w = e[1] - e[0]; W_ = float(np.hypot(*w)); g = lambda f, d: e[0] + w * f + ax * d * cm; bow = .16 * W_ / cm * (1 if b.far(b.ring(kind, edge)[1]) else 1)
    rim = [g(-.10, 0), g(.22, bow * .72), g(.5, bow), g(.78, bow * .72), g(1.10, 0)]
    with inside(c, all_):
        c.save(); upper and (c.clipPath(upper[0], skia.ClipOp.kIntersect, True), c.clipPath(upper[1], skia.ClipOp.kDifference, True))
        with inside(c, R0([(*p, 0) for p in rim] + [(*g(1.6, -60), 1), (*g(-.6, -60), 1)])):
            c.drawPath(all_, paint(P['skin'])); area(c, darkU, P['skin2']); h0, h1, h2 = (b.ends(kind, t, .01) for t in (hem - .18 * new('sewn'), hem + .08, hem + .15)); area(c, [(*(h0[0] + (h0[0] - h0[1]) * .3), 1), (*(h1[0] + (h1[0] - h1[1]) * .3), 1), (*((h2[0] + h2[1]) / 2), 0), (*(h1[1] + (h1[1] - h1[0]) * .3), 1), (*(h0[1] + (h0[1] - h0[0]) * .3), 1)], P['skin2'])
        c.restore()
        inn(c, [(*(p + ax * .9 * cm), 0) for p in rim], ln, INN * .8, .02, .02)
        later = [] if darkF is not None and whole.last_bit(b, side) is None else None                                   # an arm that comes towards us: strip and creases lie so close that hairs of light stay between them, they become one shadow
        dark = ([path(R0(q)) for q in (darkU, darkF)], .5 * cm) if darkF is not None else None
        tiny = b.m1 < 600                                                                                                # a small glove has one crease under its edge, one in the crook of the elbow, one at the wrist; nine of them were a tangle
        for f, l, s_ in ((.30, 4.6, 1), (.62, 3.0, -1))[:1 if tiny else 2]: crease(c, [g(f, bow + 1.0), g(f + .05 * s_, bow + 1.0 + l * .55), g(f + .13 * s_, bow + 1.0 + l)], ln, sh, .5 * cm, s_, later=later, dark=dark)
        f0, f1 = b.axis(kind, .7), b.axis(kind, 1.4); bend = f0[0] * f1[1] - f0[1] * f1[0]; n = np.array([-f0[1], f0[0]]) * (np.sign(bend) if abs(bend) > .12 else -np.sign(f0[0]) or 1); q = b.ends(kind, 1.0, 0., thin(1.0)); i_, o_ = q if (q[0] - q[1]) @ n > 0 else q[::-1]; v = o_ - i_; u_ = unit(f0 + f1); L = float(np.hypot(*v)); sharp = min(1., .45 + abs(bend))
        if f0 @ f1 > -.25:
            E_ = lambda t: (lambda q: q[0] if (q[0] - q[1]) @ n > 0 else q[1])(b.ends(kind, t, 0., thin(t)))             # the edge on the inner side of the bend, where every crease begins
            for t0_, r, t_, w_, s_ in ((.90, .50, -.26, .8, 1), (1.03, .74, .04, 1.0, 1))[1 if tiny else 0:] if new('whole') else ((.93, .56, -.26, .8, 1), (1.0, .74, .02, 1.0, 1), (1.07, .44, .24, .7, -1))[1 if tiny else 0:2 if tiny else 3]: p = E_(t0_) - v * .04; crease(c, [p, p + v * r * .5 * sharp + u_ * t_ * .35 * L, p + v * r * sharp + u_ * t_ * L], ln, sh, w_ * cm, s_ * (1 if bend * v[0] > 0 else -1), later=later, dark=dark)
        for t0_, r, t_, k in () if new('whole') else ((1.90, .70, .12, 1), (1.84, .40, .10, 1), (1.76, .52, -.10, -1))[:1 if tiny else 3]:                                 # three round the wrist, from alternate sides
            q = b.ends(kind, t0_, 0., thin(t0_)); i_, o_ = q if ((q[0] - q[1]) @ n > 0) == (k > 0) else q[::-1]; v = o_ - i_; L = float(np.hypot(*v)); d = b.axis(kind, 1.8); p = i_ - v * .05; crease(c, [p, p + v * r * .5 + d * t_ * L, p + v * r + d * t_ * .7 * L], ln, sh, .4 * cm)
        if later: c.save(); c.clipPath(path(R0([(*p, 0) for p in rim] + [(*g(1.6, -60), 1), (*g(-.6, -60), 1)])), skia.ClipOp.kDifference, True); whole.one_shadow([darkF] + [path(R0(V)) for V, *_ in later if V], all_, .45 * cm, sh, c); c.restore(); [inn(c, K, ln, INN, a, b_) for _, K, a, b_ in later]
    with inside(c, all_): con(c, [(*p, 0) for p in rim], ln, INN * 1.15, .02, .02)


def fuller(b, kind, thin):
    """A bent forearm is fullest just below the elbow and grows narrower from there to the wrist; the two measured arms are stretched, there one does not see it."""
    k = float(np.clip((.93 - b.axis(kind, .7) @ b.axis(kind, 1.4)) / .6, 0, 1)); return lambda t: thin(t) * (1 + k * (.075 * math.exp(-((t - 1.27) / .17) ** 2) - .035 * math.exp(-((t - 1.0) / .10) ** 2)))


def elbow_tip(p, d, q, e, E, w, r=.30, far=.66):
    """The outer line round a bent elbow, from p on the upper arm to q on the forearm: two nearly straight edges (d and e: their directions towards the elbow) and between them the bone, one tight curve with a radius of r times the width w of the arm. Measured on two real frames with bare bent arms: .28 and .32; before the corner fell between points that lay evenly along the arm, and a bent pipe with a flat end came out. far: so many widths from the joint E the bone may reach at most: half a width in an arm that hardly bends (27 degrees: with .66 the elbow was .71 wide, real arms .49 to .68), .66 from 70 degrees on (between, at 35 to 45 degrees, an elbow that came out earlier was .70 to .73)."""
    den = d[0] * e[1] - d[1] * e[0]; v = q - p; X = p + d * ((v[0] * e[1] - v[1] * e[0]) / den) if abs(den) > .15 else (p + q) / 2; out = X - E; l = max(1e-6, float(np.hypot(*out)))
    def curve(X):
        a, b = p - X, q - X; la, lb = max(1e-6, float(np.hypot(*a))), max(1e-6, float(np.hypot(*b))); a, b = a / la, b / lb; half = math.acos(float(np.clip(a @ b, -1, 1))) / 2; T = min(r * w / max(.2, math.tan(half) * math.sin(half)), .7 * la, .7 * lb); s = np.array([0, .25, .5, .75, 1])[:, None]; return (X + a * T) * (1 - s) ** 2 + X * 2 * s * (1 - s) + (X + b * T) * s ** 2
    for _ in range(12):
        K = curve(X); high = float(np.hypot(*(K[2] - E)))
        if high <= far * w: break
        X = E + (X - E) * .93
    return np.concatenate([[p], K, [q]])


MOST, BONE = .15, None                                                                                               # so many squares of the arm's breadth may stand out over the line of the bone; a list in BONE gets what every elbow lost


def area_of(p): return float(sum(abs(np.sum(K[:, 0] * np.roll(K[:, 1], -1) - np.roll(K[:, 0], -1) * K[:, 1])) / 2 for K in whole.rings(p, 2.)))


def elbow_bone(b, side, A, D, t0, thin, up, fo, q, tip, step, dr):
    """The tip of a bent elbow for all three shapes of an arm (upper arm, forearm, the joint between them): what stands out over the new outline is taken away, what lacks is added to the joint. A or D, whichever runs round the outside, gets the same points, and tip[] keeps them for the pen."""
    kind = side + ' arm'; E = np.asarray(b.J[side + ' elbow'], float)[:2]; ends = lambda x: np.asarray(b.ends(kind, x, 0., thin(x)), float)[:, :2]; way = unit(b.axis(kind, .7) - b.axis(kind, 1.4)); e = ends(.76), ends(1.28); s_ = int(np.argmax([(e[0][x] + e[1][x]) @ way for x in (0, 1)])); o = (A, D)[s_]; w = float(np.mean([np.hypot(*(x[1] - x[0])) for x in e]))
    k = lambda x: int(np.hypot(*(o - ends(x)[s_]).T).argmin()); i, j = k(.76), k(1.28); a, z = k(max(t0 + .06, .54)), k(1.54)      # the sides are outlines with a point every pixel: the place that belongs to a ring is found by its own end
    if not a < i < j < z: return up, fo, q
    up, fo, q = (whole.fewer(p, max(1.6, .025 * w)) for p in (up, fo, q))                                             # 35 cuts at 8 ms each: with a quarter of the points they cost a quarter
    step = min(step, .7 * w); turn = math.degrees(math.acos(float(np.clip(b.axis(kind, .7) @ b.axis(kind, 1.4), -1, 1)))); K = elbow_tip(o[i], unit(o[i] - o[a]), o[j], unit(o[j] - o[z]), E, w, far=.50 + .16 * float(np.clip((turn - 45) / 25, 0, 1))); tip[id(o)] = np.concatenate([sparse(o[:i + 1], step)[:-1], K, sparse(o[j:], step)[1:]])
    L = np.asarray(pen.line([(*p, 0) for p in tip[id(o)]], step=2.), float)[:, :2]; m, n = (int(np.hypot(*(L - p).T).argmin()) for p in (K[0], K[-1])); L = L[m:n + 1]; tip['line'], tip['w'] = L, w; v = unit(L[-1] - L[0]); out = np.array([-v[1], v[0]]); out = out if (K[3] - L[0]) @ out > 0 else -out; far = 4 * w
    over = pen.minus(polygon(np.array([L[0] - v * far, L[-1] + v * far, L[-1] + v * far + out * far, L[0] - v * far + out * far])), polygon(L))
    gone = area_of(pen.common(together(up, fo, q), over)) / (w * w)
    if BONE is not None: BONE.append((getattr(b, 'who', ''), b.pic, side, round(gone, 2), round(turn)))
    if gone > MOST: tip.clear(); return up, fo, q                                                                    # the forearm comes straight at us: beyond the line of the bone lies half the upper arm (three quarters of it were cut away)
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(K, axis=0).T))]; o[i:j + 1] = np.stack([np.interp(np.linspace(0, s[-1], j - i + 1), s, K[:, x]) for x in (0, 1)], 1)
    # only the strip outside the old outline is new. It belongs to the joint, but for the piece before its first ring (.92) on the side of the upper arm: so the shapes keep their old edges inside the arm, where the shadows and the line of the crook hang on them
    cap = pen.minus(polygon(L), pen.moved(path(together(up, fo, q)), *(-way * .06 * w))); u, v_ = unit(b.axis(kind, .7)), unit(b.axis(kind, 1.4)); g = unit(-u - v_); m_ = ends(.92).mean(0); lap = .05 * w; half_ = lambda p, n: polygon(np.array([p + y * far * np.array([-n[1], n[0]]) + x * far * n for x, y in ((0, -1), (0, 1), (1, 1), (1, -1))]))
    before = pen.common(half_(E, g), half_(m_, -u)); arm_ = pen.common(cap, pen.moved(path(before), *(u * lap))); fo_ = pen.minus(fo, over); fo_ = fo_ if dr else together(fo_, pen.common(cap, half_(E, -g))); return together(pen.minus(up, over), arm_), fo_, together(pen.minus(q, over), pen.minus(cap, before))      # not dr: the forearm's side of the bone is lit like the forearm (a dark spur on the edge towards the light)


def apart(b, n): return n * min(1., HEAD * b.u / 190.) if new('few') else n
# apart: so many points of the drawing lie between two points of an outline. It was the same number for everybody, and in a small figure 30 points are more than the arm is wide: the line in the crook of the elbow swung through the upper arm (.50 of E instead of .67)


def bare_arm_(c, b, side, P, t0=.26, m='skin', slim=(1., 1., 1.), hem=.40):
    """Upper arm and forearm, one outline, from under the sleeve to the wrist. A forearm that folds back over the upper arm keeps its own edge there. Returns (sides of the forearm, shadows) for armed(): the hand goes on where the arm ends."""
    END = getattr(b, 'arm_end', {}).get(side, 1.93)                                                                  # b.arm_end = {'left': 1.80}: a hand of handwork.py that hangs over takes the last bit of the arm itself
    kind = side + ' arm'; lit, sh, dk, ln = cloth(P, 'glove' if m == 'long' else m); thin = arm_scale(b, kind, slim); thin = fuller(b, kind, thin) if new('ulna') else thin; dr = by_depth(b, True) and comes_back(b, side); A, D = b.limb(kind, t0, END, thin=thin, n=26); U = np.array([(*b.limb(kind, t0, 1.0, thin=thin),)], dtype=object)[0]; f0, f1 = b.axis(kind, .7), b.axis(kind, 1.4); folded = f0 @ f1 < -.25; twice = over_itself(b, side) or dr; F = F_ = b.limb(kind, 1.05 if twice else 1.0, END, thin=thin); F = b.limb(kind, 1.32, END, thin=thin) if dr else F
    P_ = lambda s: polygon(np.concatenate([s[0], s[1][::-1]])); up, fo = P_(U), P_(F); up = together(up, polygon(hull_line([b.at(b.ring(kind, t, 0., thin(t))[0]) for t in np.linspace(.86, 1.06, 6)]))) if dr else up; exact = new('whole') and not twice and not folded; q = polygon(hull_line(below_edge(b, side, thin, np.linspace(.92, 1.52, 13)) if dr else [b.at(b.ring(kind, t, 0., thin(t))[0]) for t in np.linspace(.9, 1.1, 5)])); tip = {}; few = lambda K: tip[id(K)] if id(K) in tip else sparse(K, 12 if folded else apart(b, 30))
    if new('ulna') and new('whole') and f0 @ f1 < .93 and t0 < .6 and (dr or not twice): up, fo, q = elbow_bone(b, side, A, D, t0, thin, up, fo, q, tip, 12 if folded else 30, dr)
    exact or c.drawPath(up, paint(lit)); all_ = together(up, fo, q); b.front_arm = {**getattr(b, 'front_arm', {}), side: None}      # dr: the elbow runs on into the forearm, there the rings of the crook lie in a tangle
    darkU, darkF = b.strip(kind, t0 - .1, 1.12 if dr else 1.02, .34, thin), b.strip(kind, 1.10, 2.05, .40, thin, tip=.25) if folded else b.strip(kind, .98, 2.05, .40, thin); exact or c.drawPath(all_, paint(lit))           # folded: round the sharp elbow the strip would cross itself (an oval patch on the forearm)
    if f0 @ f1 < .93 and not folded and t0 < .6 and not tip:                                                                           # the elbow has a point: the lines of upper arm and forearm run on until they nearly meet
        tt = np.linspace(t0, END, 26); k = lambda t: int(np.abs(tt - t).argmin()); o_ = A if np.hypot(*np.diff(A[k(.8):k(1.25)], axis=0).T).sum() > np.hypot(*np.diff(D[k(.8):k(1.25)], axis=0).T).sum() else D; p0, d0, p1, d1 = o_[k(.78)], unit(o_[k(.90)] - o_[k(.70)]), o_[k(1.26)], unit(o_[k(1.18)] - o_[k(1.42)]); den = d0[0] * d1[1] - d0[1] * d1[0]
        if abs(den) > .2:
            r_ = p1 - p0; X = p0 + d0 * ((r_[0] * d1[1] - r_[1] * d1[0]) / den); i, j = k(.86), k(1.14); mid_ = o_[(i + j) // 2]; far_ = float(np.hypot(*(X - mid_))) + 1e-6
            X = mid_ + (X - mid_) * min(.62, .035 * b.m1 / far_); v = np.linspace(0, 1, j - i + 1)[:, None]; two = np.where(v < .5, o_[i] + (X - o_[i]) * v * 2, X + (o_[j] - X) * (v * 2 - 1)); o_[i:j + 1] = o_[i:j + 1] * .30 + two * .70; all_ = together(all_, polygon(o_[i:j + 1])); exact or c.drawPath(all_, paint(lit))
    if exact: e0, e1 = (np.asarray(pen.line([(*p, 0) for p in few(K)], step=2.), float)[:, :2] for K in (A, D)); all_ = polygon(np.concatenate([e0, e1[::-1]])); c.drawPath(all_, paint(lit))      # the paint ends where the pen went: in the crook of the elbow there was air between the two
    limb_note(b, side, 'folded' if folded else 'glove' if m == 'long' else 'bare', all_, t1=END); b.arm_shape = {**getattr(b, 'arm_shape', {}), side: all_}
    with inside(c, all_):
        c.save(); folded and c.clipPath(fo, skia.ClipOp.kDifference, True); twice and c.clipPath(q, skia.ClipOp.kDifference, True); area(c, darkU, sh); folded and (c.clipPath(q, skia.ClipOp.kDifference, True), c.drawPath(moved(fo, .012 * b.m1, .010 * b.m1), paint(sh))); c.restore()      # the shadow of the forearm on the upper arm ends at the elbow, there both are one
        with inside(c, (together(fo, q) if dr else fo) if folded else all_): area(c, darkF, sh)
        if getattr(b, 'flank_from', .04) < 0 and not folded: c.drawPath(whole.closed(together(polygon(np.array([p[:2] for p in line(darkU, step=3.)])), polygon(np.array([p[:2] for p in line(darkF, step=3.)]))), .012 * b.m1), paint(sh))      # the two shadows at the elbow nearly meet: no hair of light between them
        if dr:                                                                                                            # the elbow has a side away from the light too: one wedge of shadow, widest at the elbow, that runs out towards the wrist (forearm and elbow without the same shape turned a little towards the light)
            W_ = b.at(b.ring(kind, END)[1]); a_ = W_ - b.J[side + ' elbow']; L_ = max(1e-6, float(np.hypot(*a_))); a_ = a_ / L_; to = (.55 if b.mirror else -.55, -.84); w_ = .028 * b.m1; lit_ = skia.Matrix(); lit_.setRotate(float(np.degrees(w_ * (a_[1] * to[0] - a_[0] * to[1]) / L_)), *map(float, W_)); lit_.postTranslate(*(float(v) * w_ * max(0., float(a_ @ to)) for v in a_))
            low_ = together(fo, q); turned = skia.Path(low_); turned.transform(lit_); k = paint(sh); k.setStyle(skia.Paint.kStrokeAndFill_Style); k.setStrokeWidth(1.5); c.save(); c.clipPath(turned, skia.ClipOp.kDifference, True); c.drawPath(low_, k); c.restore()
            if 'line' in tip: c.save(); c.clipPath(low_, skia.ClipOp.kIntersect, True); c.drawPath(whole.closed(together(pen.minus(low_, turned), pen.common(polygon(darkF), low_)), .008 * b.m1), paint(sh)); c.restore()      # the wedge and the shadow from the crook nearly meet at the bone: no notch of light between them
        c.save(); dr and c.clipPath(together(fo, q), skia.ClipOp.kDifference, True); e = b.ends(kind, min(hem - .12, t0 - .04) if dr or new('sewn') else hem); g = b.ends(kind, hem + .16); h = b.ends(kind, hem + .09); area(c, [(*(e[0] + (e[0] - e[1]) * .3), 1), (*(h[0] + (h[0] - h[1]) * .3), 1), (*((g[0] + g[1]) / 2), 0), (*(h[1] + (h[1] - h[0]) * .3), 1), (*(e[1] + (e[1] - e[0]) * .3), 1)], sh); c.restore()      # the sleeve's shadow, from where the drawn arm begins: where one looks into the opening a strip of lit skin stood between the two (a lady)
    m == 'long' and gloved(c, b, side, P, all_, darkU, thin, hem=hem, upper=(P_(U), fo), darkF=darkF if new('whole') and not twice and not folded else None)      # upper: a forearm that comes back over the upper arm keeps its glove (it was painted bare)
    if twice:                                                                                                             # upper arm behind, forearm with the elbow in front, each with its own edge
        low_ = together(fo, q); start = (F[0][-1] + F[1][-1]) / 2; K_ = once_round(low_, start); S_ = strokes(b, side, K_, up) if dr else [(sparse(K_, 12), .02, .02)]
        if dr:                                                                                                            # one outline round both, in one stroke: two that meet at the tip of the elbow leave a hole there; inside it the line from the crook
            both = together(up, low_); [con(c, [(*p, 0) for p in sparse(K, 14)], ln, CON, .02, .02) for K in from_the_hem(both, U, 260)]; c.save(); c.clipPath(up, skia.ClipOp.kIntersect, True); k, x, y = S_[0]; con(c, [(*p, 0) for p in k], ln, CON, x, y); c.restore(); b.front_arm[side] = (low_, S_, ln)
        else: c.save(); c.clipPath(low_, skia.ClipOp.kDifference, True); [con(c, [(*p, 0) for p in sparse(K, apart(b, 30))], ln, CON, .02, .02) for K in U]; c.restore(); [con(c, [(*p, 0) for p in k], ln, CON, x, y) for k, x, y in S_]
    else: [con(c, [(*p, 0) for p in few(K)], ln, CON, .02, .02) for K in (A, D)]                   # round a sharp elbow the points stand closer, or skin shows outside the line
    if m != 'long' and not folded and hem < .9:                                                                                          # the elbow: the crease where the arm bends, and across from it the point of the bone (two short lines)
        bend_ = f0[0] * f1[1] - f0[1] * f1[0]; n = np.array([-f0[1], f0[0]]) * (np.sign(bend_) if abs(bend_) > .15 else -np.sign(f0[0]) or 1); q = b.ends(kind, 1.02, 0., thin(1.02)); i_, o_ = q if (q[0] - q[1]) @ n > 0 else q[::-1]; w = o_ - i_; v = unit(f0 + f1) * float(np.hypot(*w))
        with inside(c, all_):
          inn(c, [(*(i_ - v * .04), 0), (*(i_ + w * .20 + v * .12), 0), (*(i_ + w * .46 + v * .07), 0)], ln, INN, .04, .8)
          if 'line' in tip:                                                                                               # on the new outline, a third of a width on both sides of the bone, and in towards the crook
              L_, w_ = tip['line'], tip['w']; s = np.r_[0, np.cumsum(np.hypot(*np.diff(L_, axis=0).T))]; m_ = s[int(np.hypot(*(L_ - i_).T).argmax())]
              for a, e, k in ((-.30, -.10, .24), (.26, .12, .17)): p = np.array([np.interp(m_ + a * w_, s, L_[:, x]) for x in (0, 1)]); g_ = unit(i_ - p); u_ = unit(np.array([np.interp(m_ + e * w_, s, L_[:, x]) for x in (0, 1)]) - p); inn(c, [(*p, 0), (*(p + g_ * w_ * k * .6 + u_ * w_ * .04), 0), (*(p + g_ * w_ * k + u_ * w_ * .12), 0)], ln, INN, .04, .8)
          else:
            for a, e, k in ((-.30, -.10, .24), (.26, .12, .17)): inn(c, [(*(o_ + v * a), 0), (*(o_ - w * k * .6 + v * (a + e) / 2), 0), (*(o_ - w * k + v * e), 0)], ln, INN, .04, .8)
    if folded and not twice:
        O = np.concatenate([U[0], U[1][::-1]]).astype(np.float32)
        for K in F:
            k = [cv2.pointPolygonTest(O[:, None], (float(p[0]), float(p[1])), True) > 2 for p in K]
            if sum(k) > 12: i, j = k.index(True), len(k) - 1 - k[::-1].index(True); con(c, [(*p, 0) for p in sparse(K[i:j + 1], apart(b, 26))], ln, CON, .5, .04)
    if new('whole') and not twice:                                                                                        # the hand goes on exactly where the pen went, not along straight pieces between the points of the arm
        def drawn_(K): L = np.asarray(pen.line([(*p, 0) for p in few(K)], step=2.), float)[:, :2]; i = int(np.hypot(*(L - K[int(np.abs(np.linspace(t0, END, len(K)) - 1.3).argmin())]).T).argmin()); return L[min(i, len(L) - 12):]
        return (drawn_(A), drawn_(D)), [darkF]
    return tuple(sparse(K[int(len(K) * .30):], apart(b, 24)) for K in F_), [darkF]


def thrown(c, on, shape, P, m='dress', dx=1.6, dy=1.2, b=None):
    """The shadow of one thing on another: the same shape, moved away from the light, only where the other one is."""
    cm = b.m1 / 100
    with inside(c, *on): c.drawPath(moved(shape, dx * cm, dy * cm), paint(P[m + '2']))
