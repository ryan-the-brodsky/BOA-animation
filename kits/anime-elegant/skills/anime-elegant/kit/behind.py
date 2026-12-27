"""behind.py: people seen from behind, for the foreground: a tail coat with its high collar and its seamed back, a lady's bare nape, and the back of a head turned a little away. Drawn over the rings of body.py, in points of the frame.
They stand between us and the light: `against(P)` gives them the shadow colours as their ground, and one hard, narrow shape of light on the side `edge` (-1 left, 1 right)."""
from dress import *
import sys, whole


def against(P, keep=()):
    """The colours of somebody in front of the light: every cloth one step darker; 'x+' is what the light still catches."""
    Q = dict(P)
    for m in [k for k in P if k + '2' in P and k + '_' in P]:
        if m not in keep: Q[m + '+'], Q[m], Q[m + '2'], Q[m + '3'] = P[m], P[m + '2'], blend(P[m + '2'], P.get(m + '3', P[m + '_']), .62), P.get(m + '3', P[m + '_'])
    for m in keep: Q[m + '+'] = P[m]
    return Q


def edge_light(c, K, colour, edge, w, top=.45, cut=()):
    """The narrow shape of light along one side of a form. cut: shapes that keep it off."""
    S = K if isinstance(K, skia.Path) else path(R0(K)); c.save()                                                            # the canvas cuts it out: minus() gives the whole shape back where it fails, and a coat would flash bright
    for q in (moved(S, -edge * w, w * top), *cut): c.clipPath(q, skia.ClipOp.kDifference, True)
    c.drawPath(S, paint(colour)); c.restore()


def back_of_head(c, P, edge=1, long=0.):
    """Units of parts.py, turned away, a last piece of cheek on the left. Cropped hair as men wore it, in loose pointed locks. edge: where the light comes from."""
    S = "-82,-20! -92,4 -95,24 -89,42 -92,58 -86,84 -70,106 -48,118 %s 40,60! -40,20! -60,-20!" % ('-30,120! -22,116! 60,110! 66,100' if new('mid') else '-30,122! -24,150! 68,150! 66,100'); fill(c, S, P['skin']); shade(c, S, "-66,20! -58,60 -60,96 -44,126! -20,160! 100,160! 100,20!", P['skin2']); cline(c, "-86,-6 -94,14 -94,28 -89,42 -92,58 -86,84 -70,106 -48,118 -34,121", P['skin_'], None, .1, .15)
    edge < 0 and shade(c, S, "-110,-20! -84,0 -86,30 -80,50 -84,80 -66,104! -90,130! -120,60!", P['skin+'])
    H = "-78,-22! -91,-50 -88,-82 -62,-108 -22,-123 26,-122 70,-103 98,-66 108,-20 105,24 97,58! 90,52 86,90! 73,76 50,96! 44,94 18,134! 7,112 -6,110! -17,88 -29,62! -30,40 -34,10! -44,-2 -57,5! -61,-10 -72,24! -76,-2!"; fill(c, H, P['hair']); D = "30,-70! 60,-20 62,30 44,74! 70,40 78,0! 86,40 76,96! 40,130! 130,120! 130,-100! 60,-70!" if edge < 0 else "20,-76! -20,-40 -30,20 -20,70! -4,20 4,-10! 6,50 20,104! -30,130! -120,60! -110,-80! -40,-100!"; shade(c, H, D, P['hair2'])
    p = path(row(H)); edge_light(c, p, P['hair+'], edge, 11, .5)
    for q in ("26,-80 -12,-62 -46,-18", "32,-78 38,-22 22,48", "42,-76 80,-32 84,28", "18,-86 -30,-94 -68,-72", "30,-70 8,-14 0,52", "36,-74 60,-20 54,46"): inner(c, q, P['hair_'], .9, .3, .6)
    cline(c, H, P['hair_'], None, .0, .0, closed=True); E = "-32,8! -45,-1 -57,9 -60,27 -54,46 -43,54! -33,44 -29,26!"; fill(c, E, P['skin']); shade(c, E, "-44,2! -36,24 -44,56! -20,60! -20,0!", P['skin2']); cline(c, E, P['skin_'], None, .0, .0, closed=True); inner(c, "-38,8 -50,14 -52,32 -44,46", P['skin_'], .8, .1, .4)


def nape(b, x0, part=.30):
    """A point of the neck from behind in units of the head: part of the way it follows the head, the rest stays with the shoulders."""
    B = back_cut(b); return lambda x, y: np.asarray(b.H(x, y, x0)) * part + np.asarray(B(x, y)[:2]) * (1 - part)


def stock_behind(c, b, P, x0):
    """What a gentleman's nape shows between the hair and the collar: skin, and a white band of neckcloth."""
    if new('mid'):                                                                                                     # the neck grows out of the shoulders and only its upper end goes with the head: fastened to the head it stood out sideways like a block when he leaned
        N, H = nape(b, x0), lambda x, y: b.H(x, y, x0); K_ = [(*H(-34, 92), 0), (*H(68, 88), 0), (*N(64, 150), 1), (*N(-34, 150), 1)]; area(c, K_, P['skin2']); new('whole') and con(c, K_, P['skin_'], CON, 0, 0, closed=True); L = [(*N(-46, 128), 1), (*N(-10, 119), 0), (*N(34, 117), 0), (*N(82, 126), 1), (*N(86, 166), 1), (*N(-48, 168), 1)]; area(c, L, P['linen'])
        with inside(c, L): area(c, [(*N(30, 110), 1), (*N(26, 170), 1), (*N(100, 170), 1), (*N(100, 110), 1)], P['linen2'])
        con(c, L[:4], P['linen_'], CON, .1, .1); return
    with b.head(c, x0=x0): fill(c, "-36,96! 70,92! 74,160! -40,160!", P['skin2']); L = "-46,128! -10,119 34,117 82,126! 86,166! -48,168!"; fill(c, L, P['linen']); shade(c, L, "30,110! 26,170! 100,170! 100,110!", P['linen2']); cline(c, "-46,128 -10,119 34,117 82,126", P['linen_'], None, .1, .1); inner(c, "-40,140 0,132 44,130", P['linen_'], .8, .1, .5)


def legs_behind(c, b, P, top=.40, **k):
    """Breeches and stockings without the coat's tails of the front view."""
    k_, m = tapered(b, .06), sum(b.ends('trunk', .06, .012)) / 2; x, y = map(float, b.rt); q = k_ - 1; c.save()                # as narrow as the seat of the coat, else the breeches stand out beside it
    c.concat(skia.Matrix.MakeAll(1 + q * x * x, q * x * y, -q * x * float(m @ b.rt), q * x * y, 1 + q * y * y, -q * y * float(m @ b.rt), 0, 0, 1))
    hips(c, b, P, top=top, contour=False); flanks(c, b, P, top); [leg(c, b, s, P, **dict(dict(flank=True), **k)) for s in sorted(('left', 'right'), key=lambda s: -b.far(b.J3[s + ' knee']))]; flanks(c, b, P, top, line_=True); c.restore()      # flanks: the line from the waist into the thigh, as in the front view


def back_cut(b): return Chest(b, pit=b.on('trunk', .985, 180), cut=((4, 200), (-122, 236), (126, 236)), lift=.034)


TAPER = (.06, .30, .44, .54, .66, .78, .88, 1.), (.76, .74, .72, .72, .77, .82, .86, .90)                               # how wide a coat may be from behind, shoulders = 1: waist .72, seat .75


def tapered(b, t):
    """The factor that brings the back at this height down to a man's build; 1 = he is slim enough by himself. The posed body of a big man is as wide at the seat as at the shoulders: from behind that is a pear."""
    S = [b.J[s + ' shoulder'] for s in ('left', 'right')]; ws = abs(float((S[0] - S[1]) @ b.rt)) + .11 * b.m1; e = b.ends('trunk', t, .012); return min(1., float(np.interp(t, *TAPER)) * ws / max(1., float((e[1] - e[0]) @ b.rt)))


def edge_of(K, i, j):
    """The outline of area(c, K) from its point i to its point j, for the pen. A line through these points alone begins and ends in another direction than the closed shape goes there: down the tails of a coat it lay up to 3.5 points beside its paint."""
    Q = pen.line(R0(K), True, 1.); a, z = (int(np.hypot(*(Q - np.array(K[n][:2], float)).T).argmin()) for n in (i, j)); return [(*p, 0) for p in whole.even(Q[a:z + 1], 8.)]


STRIP = (1.5, .45)                                                                                                      # the strip of light along a coat from behind: its breadth in cm, and how far it also comes from above


def coat_behind(c, b, P, edge=1, m='coat', collar='collar', x0=14, tails=True, hidden=('left', 'right'), low=.44, free=(), over=None, hand=1.2):
    """hidden: arms whose hands lie before the body; there the sleeve goes under the back. free: arms that hang beside the body, so that one sees their hand (the scene needs fingers=True): without it the sleeve ends in nothing."""
    lit, sh, dk, ln = cloth(P, m); B, u, cm = back_cut(b), b.u, b.m1 / 100; nar = lambda p, t: (lambda e, k: np.asarray(p, float) + b.rt * float((np.asarray(p, float) - (e[0] + e[1]) / 2) @ b.rt) * (k - 1))(b.ends('trunk', t, .012), tapered(b, t)); on = lambda t, d, k=0: (*nar(b.on('trunk', t, 180 + d, .014), t), k); E = [([nar(p, t) for p in b.ends('trunk', t, .012)], o) for t, o in ((.88, .6), (.78, 1.0), (.66, .8), (.54, .5), (low, .6))]; L, R = [e[0] - b.rt * o * cm for e, o in E], [e[1] + b.rt * o * cm for e, o in E]
    laid = [s for s in hidden if new('sewn') and new('whole')]; S = {s: Sleeve(b, s, B(-56, 208) if hangs(b, s) < 0 else B(62, 208), off=.015, bag=.010, **(dict(laid=True) if s in laid else {})) for s in ('left', 'right')}      # laid: the back lies over this arm
    for s, Q in ((s, L if hangs(b, s) < 0 else R) for s in S):                                                            # the edge of the back begins under the armpit; a point beside or above it made a loop in the seam of the sleeve
        while len(Q) > 2 and (Q[0] - S[s].armpit) @ b.up > -1.5 * cm and (Q[0] - S[s].armpit) @ b.rt * hangs(b, s) > -.5 * cm: Q.pop(0)
    [S[s].body_over(L if hangs(b, s) < 0 else R) for s in laid]
    along = lambda p: moved(p, -edge * STRIP[0] * cm, STRIP[0] * STRIP[1] * cm)      # what one piece of the coat leaves of the other one's light: both together have ONE strip, over the seam (broad on the sleeve and cut off upright, thin and with a hook on the back)
    def arm(s):
        if s in free:
            from inked import inked                                                                                    # not that of grown.py, whose outline is frayed when one looks closely
            inked(c, b, P, s, wrist_limb(b, s, 1.80), (), size=hand, kind='man'); p = S[s].at; w = [(*p(1.86, .04), 1), (*p(1.975, .02), 1), (*(p(1.975, .5) + unit(p(1.97, .5) - p(1.86, .5)) * .5 * cm), 0), (*p(1.975, .98), 1), (*p(1.86, .96), 1)]; area(c, w, P['linen'] if 'linen' in P else P['skin']); con(c, w, P['linen_'] if 'linen_' in P else ln, INN, .02, .02)
        away = s in laid and hangs(b, s) != edge; S[s].paint(c, P, m, folds=not away)
        if away:                                                                             # the shadow of the back goes on over the sleeve as over one cloth; it stopped at the seam, and the lighter sleeve was a patch of its own
            far = lambda p, k: (*(np.asarray(p[:2], float) - b.up * 90 * cm - b.rt * edge * k * cm), 1)
            with inside(c, S[s].shape): area(c, [on(.97, -edge * 30, 1), far(on(low, -edge * 14), 0), far(on(low, -edge * 60), 60), (*(np.array(on(.95, -edge * 60)[:2]) - b.rt * edge * 40 * cm), 1)], sh); S[s].folded or S[s].pulls(c, ln, dk)
        if hangs(b, s) == edge and one: edge_light(c, S[s].shape, P[m + '+'], edge, STRIP[0] * cm, STRIP[1], cut=[along(G)])
        elif hangs(b, s) == edge:                                                            # where the sleeve goes in under the shoulder its shape ends in a straight cut: no light along that (a loose stroke in the middle of a shoulder)
            g_ = np.concatenate(whole.rings(S[s].shape, 3.)); o_ = b.rt * edge; hi = g_[g_ @ b.up > (g_ @ b.up).max() - .8 * cm]; k_ = hi[int((hi @ o_).argmax())] - o_ * 1.5 * cm; edge_light(c, S[s].shape, P[m + '+'], edge, 1.5 * cm, cut=[polygon([k_ + b.up * 9 * cm, k_ - b.up * 3 * cm, k_ - b.up * 3 * cm - o_ * 60 * cm, k_ + b.up * 9 * cm - o_ * 60 * cm])])
        if s in free:                                                                        # the colour of the sleeve goes as far as the round line of its end; between the two one saw the cuff
            p = S[s].at; e = unit(p(1.9, .5) - p(1.8, .5)) * .7 * cm; area(c, [(*p(1.90, 0), 1), (*(p(1.90, .5) + e), 0), (*p(1.90, 1), 1), (*p(1.87, 1), 1), (*p(1.87, 0), 1)], P[m + '+'] if hangs(b, s) == edge else lit)
        S[s].contour(c, ln)
        if s in free: con(c, [(*p(1.90, 0), 0), (*(p(1.90, .5) + e), 0), (*p(1.90, 1), 0)], ln, CON, .02, .02)
    sl, sr = sorted(('left', 'right'), key=lambda s: hangs(b, s)); cap = lambda s: [(*S[s].cap[0], 1), (*(S[s].cap[0] * .5 + S[s].armpit * .5 + b.rt * hangs(b, s) * 1.6 * cm), 0)]
    tl_, tr_ = (shoulder(S[sl])[::-1], shoulder(S[sr])) if new('whole') else ([(*B(-56, 208), 0)], [(*B(62, 208), 0)])                      # from the round of the sleeve up to the collar as the pen draws it: there was air between line and coat
    K = tl_ + cap(sl) + [(*p, 0) for p in L[:-1]] + [(*L[-1], 1), on(low - .015, -40), on(low - .03, 0), on(low - .015, 40), (*R[-1], 1)] + [(*p, 0) for p in R[:-1][::-1]] + cap(sr)[::-1] + tr_; side = lambda s, Q: S[s].body_side() if s in laid else cap(s) + [(*p, 0) for p in Q[:-1]]
    if laid: K = tl_ + side(sl, L) + [(*L[-1], 1), on(low - .015, -40), on(low - .03, 0), on(low - .015, 40), (*R[-1], 1)] + side(sr, R)[::-1] + tr_
    G = path(R0(K))
    if laid:                                                                                                              # each half of the back by itself, from the spine to its edge: of somebody seen almost from the side the two edges cross, and in ONE outline the crossed part was a hole
        spine = [on(t, 0) for t in np.linspace(low - .03, .97, 9)]; half = [path(R0(spine + [(*B(4, 208), 0)] + (t_ if s == sl else t_[::-1]) + side(s, Q) + [(*Q[-1], 1), on(low - .015, d)])) for s, t_, Q, d in ((sl, tl_, L, -40), (sr, tr_, R, 40))]; G = together(G, *half)
    K_, one = K, new('strip') and new('sewn') and new('whole')
    stock_behind(c, b, P, x0); [arm(s) for s in hidden]
    if tails:
        # two tails, cut away at the sides: they hang from the hips and grow narrow to the hollow of the knee
        lg = sorted(('left', 'right'), key=lambda s: b.at(b.ring(s + ' leg', .6)[1]) @ b.rt); g = [sorted((b.ends(s + ' leg', t, .045)[j] for j in (0, 1)), key=lambda p: p @ b.rt)[i] + b.rt * (1 - 2 * i) * n * cm for s, i in zip(lg, (0, 1)) for t, n in ((.25, 1.5), (.60, 6.0), (.98, 10.5))]; h = [nar(p, .06) for p in b.ends('trunk', .06, .022)]; mid_ = float((h[0] + h[1]) @ b.rt) / 2; half = float((h[1] - h[0]) @ b.rt) / 2; g = [p + b.rt * (max(mid_ - half * v, float(p @ b.rt)) - float(p @ b.rt) if i < 3 else min(mid_ + half * v, float(p @ b.rt)) - float(p @ b.rt)) for i, (p, v) in enumerate(zip(g, (.98, .84, .62) * 2))]; w0 = on(low, 0); up_ = b.up * 4 * cm; K = [(*(L[-1] + b.rt * .4 * cm + up_), 1), (*(L[-1] + b.rt * .4 * cm), 0), (*h[0], 0), (*g[0], 0), (*g[1], 0), (*g[2], 1), (*((g[2] + g[5]) / 2 - b.rt * 2.6 * cm - b.up * 2.5 * cm), 1), (*((g[1] + g[4]) / 2 + b.rt * .3 * cm + b.up * 6 * cm), 1), (*((g[2] + g[5]) / 2 + b.rt * 2.4 * cm - b.up * 1.5 * cm), 1), (*g[5], 1), (*g[4], 0), (*g[3], 0), (*h[1], 0), (*(R[-1] - b.rt * .4 * cm), 0), (*(R[-1] - b.rt * .4 * cm + up_), 1)]; T_ = path(R0(K)); area(c, K, lit); v = np.array(w0[:2]); e = (g[2] + g[5]) / 2
        with inside(c, T_): area(c, [(*v, 1), (*((v + e) / 2 - b.rt * edge * 3.4 * cm), 0), (*(e - b.rt * edge * 6 * cm), 1), (*(e - b.rt * edge * 60 * cm), 1), (*(v - b.rt * edge * 50 * cm), 1)], sh)
        edge_light(c, T_, P[m + '+'], edge, 1.5 * cm, .1); fork = np.array(K[7][:2]); inn(c, [w0, (*((v + fork) / 2 + b.rt * .3 * cm), 0), (*fork, 0)], ln, INN * 1.2, .02, .02)      # the seam of the back ends where the two tails part; it ran on through the air between the legs (seamcheck.py)
        for x, d in ((-9, -3), (8, 4)): inn(c, [(*(v + b.rt * x * cm), 0), (*(v * .6 + e * .4 + b.rt * (x + d * .5) * cm), 0), (*(v * .25 + e * .75 + b.rt * (x + d) * cm), 0)], ln, INN, .03, .8)
        con(c, edge_of(K, 1, 5), ln, CON, .05, .02); con(c, edge_of(K, len(K) - 6, len(K) - 2), ln, CON, .02, .05); con(c, K[5:10], ln, CON, .02, .02)
    c.drawPath(G, paint(lit)) if laid else area(c, K_, lit); o = -edge                                    # o: the side in the shadow
    with inside(c, G):
        area(c, [on(.97, o * 30, 1), on(.88, o * 34), on(.80, o * 22, 1), on(.74, o * 40), on(.62, o * 30), on(.52, o * 14, 1), on(low, o * 34, 1), (*(np.array(on(low, o * 60)[:2]) + b.rt * o * 40 * cm), 1), (*(np.array(on(.95, o * 60)[:2]) + b.rt * o * 40 * cm), 1)], sh)
        area(c, [on(.86, edge * 70, 1), on(.80, edge * 44), on(.755, edge * 24, 1), on(.765, edge * 50), on(.74, edge * 74, 1)], sh); area(c, [on(.50, edge * 66, 1), on(.515, edge * 30), on(.54, edge * 6, 1), on(.49, edge * 26), on(.45, edge * 62, 1)], sh)                       # what pulls from the armpit, what gathers at the waist
        area(c, [(*B(-60, 222), 0), (*B(4, 250), 0), (*B(64, 222), 0), (*B(64, 190), 1), (*B(-60, 190), 1)], sh)                                                        # under the collar
    with inside(c, G):
        for d0, d1, t0, w_ in ((edge * 50, edge * 20, .80, 3.2), (edge * 27, edge * 7, .73, 2.0), (o * 44, o * 17, .78, 2.8)): p, q = np.array(on(t0, d0)[:2]), np.array(on(low + .012, d1)[:2]); v = unit(q - p); n = np.array([-v[1], v[0]]) * (1 if np.array([-v[1], v[0]]) @ b.rt * o > 0 else -1); area(c, [(*p, 1), (*(p * .5 + q * .5 + n * .3 * cm), 0), (*q, 1), (*(p * .28 + q * .72 + n * w_ * cm), 0)], dk if d0 * o > 0 else sh)
    if one: y_, x_ = b.up * 90 * cm, on(.97, 0)[:2]; edge_light(c, G, P[m + '+'], edge, STRIP[0] * cm, STRIP[1], cut=[polygon([x_ + y_, x_ - y_, x_ - y_ - b.rt * edge * 90 * cm, x_ + y_ - b.rt * edge * 90 * cm])] + [along(S[s].shape) for s in S if hangs(b, s) == edge] + [q for s in S if hangs(b, s) != edge for q in (S[s].shape, moved(S[s].shape, -edge * 2.2 * cm, 0))])
    else: edge_light(c, G, P[m + '+'], edge, 1.7 * cm, .0, cut=[q for s in ('left', 'right') for q in (S[s].shape, moved(S[s].shape, -edge * 2.2 * cm, 0))])
    inn(c, [on(t, 0) for t in np.linspace(.95, low, 8)], ln, INN, .02, .02)
    from pen import line
    own = lambda K: K if not laid else (lambda Q: Q[::3] + Q[-1:] if len(Q) > 6 else [])([(*p, 0) for p in whole.even(line(K, step=2.), cm) if G.contains(*map(float, p))])      # what is sewn into the back ends at the seam of the sleeve; it began out on the shoulder
    for s in (-1, 1): Q1, Q2 = own([on(.86, s * 74), on(.76, s * 50), on(.64, s * 28), on(.54, s * 17), on(low, s * 12)]), own([on(.83, s * 66), on(.795, s * 48), on(.775, s * 30)]); Q1 and inn(c, Q1, ln, INN, .02, .02); Q2 and inn(c, Q2, ln, INN, .03, .8); stud(c, on(low + .012, s * 12), .85 * cm, P, 'gold')
    for s, t_, E_ in ((sl, tl_, L), (sr, tr_[::-1], R)): S[s].body_line(c, ln, G) if s in laid else con(c, t_ + cap(s) + [(*p, 0) for p in E_], ln, CON, .04, .02)
    con(c, [(*L[-1], 0), on(low - .015, -40), on(low - .03, 0), on(low - .015, 40), (*R[-1], 0)], ln, CON * .8, .02, .02)
    if over: over(G)                                                                                                    # something that is worn over the back and under the arms
    [arm(s) for s in ('left', 'right') if s not in hidden]
    n_ = nape(b, x0) if new('mid') else lambda x, y: b.H(x, y, x0); H = lambda x, y, k=0: (*n_(x, y), k); C = [H(-54, 138, 1), H(-14, 128), H(38, 126), H(92, 134, 1), (*B(78, 196), 0), (*B(74, 222), 1), (*B(40, 234), 0), (*B(4, 238), 0), (*B(-36, 234), 0), (*B(-68, 222), 1), (*B(-70, 196), 0)]; q = path(R0(C)); cl = lambda x: P[collar + x]; area(c, C, cl(''))
    with inside(c, q): area(c, [H(20 - edge * 14, 110, 1), H(16 - edge * 16, 160), (*B(4 - edge * 26, 250), 1), (*B(4 - edge * 200, 250), 1), H(20 - edge * 200, 110, 1)], cl('2')); edge_light(c, q, cl('+'), edge, 1.4 * cm, .5); inn(c, [H(-52, 150), H(-10, 141), H(40, 139), H(90, 146)], cl('_'), INN, .05, .05)
    con(c, C + [C[0]], cl('_'), CON, .02, .02); return G


def updo_behind(c, P, edge=1, sway=0.):
    """A lady's head turned away, a last piece of cheek on the left: hair gathered in a knot high at the back, a string of pearls, a few curls that have come loose. Units of parts.py."""
    S = "-78,-20! -88,2 -91,24 -86,46 -80,72 -62,98 -40,112 -22,112! -18,116! 38,116! 40,60! -40,20! -60,-20!"; fill(c, S, P['skin']); shade(c, S, "-52,20! -40,64 -44,100 -26,122! -6,160! 100,160! 100,20!", P['skin2']); cline(c, "-82,-6 -90,12 -90,28 -85,46 -80,72 -62,98 -40,112 -26,113", P['skin_'], None, .1, .15); edge < 0 and shade(c, S, "-110,-20! -80,0 -81,30 -74,60 -72,84! -60,110! -120,110!", P['skin+'])
    H = "-72,-16! -88,-44 -84,-78 -56,-102 -16,-112 30,-110 72,-92 98,-58 107,-18 100,22 80,50 54,68 28,76 0,72 -20,58! -28,36 -36,8! -46,-4 -58,0! -64,-12!"; fill(c, H, P['hair']); shade(c, H, ("60,-60! 74,-10 60,40 30,60! 40,90! 130,90! 130,-80! 80,-90!" if edge < 0 else "-10,-70! -30,-20 -24,30 0,56! -20,90! -110,60! -110,-90! -40,-110!"), P['hair2']); edge_light(c, path(row(H)), P['hair+'], edge, 10, .5)
    for q in ("-70,-20 -40,-58 10,-60", "-60,-70 -24,-86 18,-74", "0,68 6,40 22,14", "30,72 34,44 38,18", "60,60 58,34 50,10", "88,30 78,8 62,-4", "102,-30 84,-40 66,-38", "-26,40 0,18 14,-2"): inner(c, q, P['hair_'], .9, .1, .6)
    cline(c, H, P['hair_'], None, .0, .0, closed=True); K = "38,-84 66,-78 84,-54 84,-26 66,-4 38,2 10,-6 -6,-28 -4,-56 12,-76"; fill(c, K, P['hair']); shade(c, K, ("50,-90! 60,-50 44,-20 20,-2! 40,20! 100,20! 100,-90!" if edge < 0 else "20,-90! 22,-50 40,-20 60,0! 20,20! -20,10! -20,-90!"), P['hair2']); fill(c, ("0,-60! 10,-74 30,-82! 22,-66 14,-46!" if edge < 0 else "84,-50! 80,-28 66,-10! 70,-28 74,-46!"), P['hair+'])
    for q in ("40,-78 66,-66 70,-40 52,-20 28,-22 16,-40 24,-58 42,-58", "4,-52 14,-72 36,-80", "78,-22 60,-6 36,-4"): inner(c, q, P['hair_'], .9, .05, .4)
    cline(c, K + " 38,-84", P['hair_'], None, .0, .0); k = line(row("-10,-10 6,8 34,18 64,10 88,-10 94,-36"), step=1.)
    for i in range(11): x, y = k[int((i + .5) / 11 * (len(k) - 1))]; c.drawPath(oval(x, y, 5.6, 5.6), paint(P['pearl_'])); c.drawPath(oval(x, y, 4.6, 4.6), paint(P['pearl'])); c.drawPath(oval(x + 2 * edge, y - 1.6, 2.2, 2.0), paint(P['pearl+']))
    for x, y, l, o in ((-22, 56, 44, -1), (14, 72, 40, 1), (50, 68, 48, 1)): q = [(x - 4, y - 6, 1), (x + 6 * o + sway * 4, y + l * .35, 0), (x - 4 * o + sway * 8, y + l * .7, 0), (x + 5 * o + sway * 12, y + l, 1), (x + 5 + 1 * o + sway * 8, y + l * .66, 0), (x + 9 + 5 * o + sway * 4, y + l * .34, 0), (x + 7, y - 6, 1)]; fill(c, q, P['hair']); cline(c, q, P['hair_'], None, .0, .0, closed=True)
    E = "-34,6! -46,-2 -56,8 -58,26 -52,42 -43,50! -35,42 -31,24!"; fill(c, E, P['skin']); shade(c, E, "-46,2! -40,24 -46,52! -24,56! -24,0!", P['skin2']); cline(c, E, P['skin_'], None, .0, .0, closed=True); c.drawPath(oval(-48, 60, 4, 6.4), paint(P['gold'])); c.drawPath(oval(-48, 60, 4, 6.4), skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=1.2, Color=col(P['gold_'])))


HIPS = {}                                                                                                               # by name: who wears a skirt of her own over this gown, for example (1.4, 1.4, 2.4): so many cm it stands out at .56, .40 and .20 of the trunk, less than the skirt, else both edges are seen side by side


def from_the_back(c, b, side, *a, **k):
    """A puffed sleeve seen from behind. wear.beside cuts the far arm off along the breast; from behind no breast lies before it, and when the lady leaned one looked through between sleeve and strap."""
    kept = getattr(b, 'under', ()); b.under = ('left', 'right')
    try: return puff(c, b, side, *a, **k)
    finally: b.under = kept


def lady_behind(c, b, P, edge=1, m='dress', trim='gold', x0=10, sway=0., arm=None, nape=None):
    """nape: how high the neck goes up below the hair (units of the head): a lady's hair is pinned up and leaves it free, there it has to reach the hair (before, it ended 2 cm below, and one looked through between head and neck:).
    Bare nape and shoulders, two short puffed sleeves, a gown gathered high in the back. For somebody who sits behind a chair's back: it ends below the band."""
    import wear; wear.NOTES is None or wear.NOTES.append(dict(who=b.who, pic=b.pic, blind='a nape from behind, and no real one was measured'))
    lit, sh, dk, ln = cloth(P, m); B, u, cm = Chest(b, pit=b.on('trunk', .985, 180), cut=((4, 200), (-96, 236), (112, 236)), lift=.030), b.u, b.m1 / 100; H = lambda x, y, k=0: (*b.H(x, y, x0), k); on = lambda t, d, k=0: (*b.on('trunk', t, 180 + d, .010), k); holes = {k: np.array([p[:2] for p in B.row(t)]) for k, t in ((1, "93,226 100,248 108,280 116,320"), (-1, "-77,226 -84,248 -92,280 -100,320"))}
    for s in ('left', 'right') if new('sewn') else ():                                                                      # in the pit of a hanging arm it is dark: between sleeve, band and gown the bright room shone through, a speck
        k = 1 if b.J[s + ' shoulder'] @ b.rt > b.J['spine top'] @ b.rt else -1; v = b.J3[s + ' elbow'] - b.J3[s + ' shoulder']; o = b.rt * k * cm
        if -v[2] / np.linalg.norm(v) > .6: area(c, [(*holes[k][2], 1), (*(holes[k][2] + o * 4), 1), (*(holes[k][3] + o * 4 - b.up * 2 * cm), 0), (*(holes[k][3] - b.up * 5 * cm), 0), (*(holes[k][3] - o * 3 - b.up * 3 * cm), 1)], dk)
    arms = {s: (arm or bare_arm)(c, b, s, P) for s in ('left', 'right')}; [whole.done(q) for q in arms.values()]
    S = [H(-20, 96, 1), H(-14, 130), (*B(-22, 178), 0), (*B(-50, 212), 0), (*B(-96, 236), 0), (*B(-100, 330), 1), (*B(-60, 380), 1), (*B(4, 402), 1), (*B(72, 380), 1), (*B(118, 330), 1), (*B(112, 236), 0), (*B(66, 212), 0), (*B(40, 180), 0), H(44, 130), H(46, 96, 1)]
    if nape: S[0], S[1], S[13], S[14] = H(-36, nape, 1), H(-34, 122), H(43, 124), H(52, nape, 1)
    if new('whole'):                                                                                                    # the neck is one piece between head and back: when she leans and her head stays where it was, its root goes with it halfway. Before, only the upper end went, and the neck had a hollow like a goose's
        go = float((np.array(H(15, 130)[:2]) - (np.array(B(-22, 178)) + np.array(B(40, 180))) / 2) @ b.rt) - 6 * u; go = math.copysign(max(0., abs(go) - 8 * u), go)
        for i, f_ in ((2, .55), (3, .22), (12, .55), (11, .22)): S[i] = (*(np.array(S[i][:2]) + b.rt * go * f_), S[i][2])
    nk = [([H(-36, 100)] if nape else []) + S[1:5], S[10:14] + ([H(46, 98), H(52, nape)] if nape else [])]; S = S[:1] + as_drawn(nk[0]) + S[5:10] + as_drawn(nk[1]) + ([] if nape else S[14:]) if new('whole') else S; q = path(R0(S)); area(c, S, P['skin'])      # nape and shoulders end exactly at their drawn line
    with inside(c, q): area(c, ([H(20, 90, 1), H(16, 140), (*B(26, 200), 0), (*B(24, 250), 0), (*B(48, 276), 0), (*B(74, 420), 1), (*B(200, 420), 1), (*B(200, 150), 1), H(90, 90, 1)] if edge < 0 else [H(6, 90, 1), H(12, 140), (*B(-4, 200), 0), (*B(0, 250), 0), (*B(-26, 276), 0), (*B(-54, 420), 1), (*B(-190, 420), 1), (*B(-190, 150), 1), H(-60, 90, 1)]), P['skin2']); area(c, [H(-30, 90, 1), H(-10, 124), H(14, 132), H(40, 122), H(60, 90, 1)], P['skin2'])
    edge_light(c, q, P['skin+'], edge, .62 * cm, .3); con(c, nk[0], P['skin_'], CON, .1, .05); con(c, nk[1], P['skin_'], CON, .05, .1); inn(c, [on(t, 0) for t in (.95, .90, .85)], P['skin_'], INN, .3, .7)
    for s in (-1, 1): inn(c, [on(.93, s * 30), on(.88, s * 26), on(.84, s * 34)], P['skin_'], INN, .3, .7)
    hip = HIPS.get(getattr(b, 'who', None), (1.4, 2.6, 4.0)) if new('whole') else (1.4, 2.6, 4.0); e = [b.ends('trunk', t, .010) for t in (.80, .70, .56, .40, .20)]; top = [(*B(-92, 262), 1), on(.835, -36), on(.815, 0), on(.835, 36), (*B(108, 262), 1)]; sewn = new('sewn')
    if sewn:
        l_, r_, m0 = (np.array(q[:2], float) for q in (B(-54, 298), B(70, 298), on(.815, 0))); w_ = (r_ - l_) @ b.rt; m0 = m0 + b.rt * (float(np.clip((m0 - l_) @ b.rt, .3 * w_, .7 * w_)) - float((m0 - l_) @ b.rt))
        top = [(*B(-66, 222), 1), (*B(-65, 256), 0), (*l_, 0), (*(m0 - b.rt * .2 * w_ + b.up * .7 * cm), 0), (*(m0 + b.rt * .2 * w_ + b.up * .7 * cm), 0), (*r_, 0), (*B(81, 256), 0), (*B(82, 222), 1)]      # strap, neckline and armhole are one line with the sleeves; the strap was a loose patch beside the neck before
    K = top + [(*(p[1] + b.rt * o * cm), 0) for p, o in zip(e, (.4, .2, *hip))] + [(*(p[0] - b.rt * o * cm), 0) for p, o in zip(e[::-1], (*hip[::-1], .2, .4))]; n, m_ = len(e), len(top); side_r, side_l = K[m_:m_ + n], K[m_ + n:]
    if sewn:
        side_r, side_l = [(*holes[1][-1], 1)] + side_r, side_l + [(*holes[-1][-1], 1)]
        g = polygon(np.array([p[:2] for p in as_drawn(top)] + list(holes[1]) + [p[:2] for p in side_r + side_l] + list(holes[-1][::-1]), float)); side_ = {1 if b.J[s + ' shoulder'] @ b.rt > b.J['spine top'] @ b.rt else -1: s for s in ('left', 'right')}
        away = {k: g.contains(*(float(v) for v in b.J[side_[k] + ' shoulder'] * .62 + b.J[side_[k] + ' elbow'] * .38)) for k in side_}      # the arm goes away behind the back before its sleeve ends: the back lies over the sleeve too (a young lady: a sleeve with no arm in it lay on her gown)
        for k, q in ((1, e[0][1] + b.rt * .4 * cm), (-1, e[0][0] - b.rt * .4 * cm)):
            if away.get(k): d_ = q - holes[k][-1]; holes[k] = holes[k] + np.array([0, .35, .75, 1.])[:, None] * d_      # there the armhole runs on into the side of the gown, without a step
        side_r, side_l = [(*holes[1][-1], 1)] + side_r[1:], side_l[:-1] + [(*holes[-1][-1], 1)]
        under = {k: [(*p, 1) for p in np.asarray(line([(*(p + b.rt * k * o * cm), 0) for p, o in zip(holes[k], (0, 0, 0, 0) if away.get(k) else (0, 2.8, 3.8, 2.))], step=2.), float)[:, :2]] for k in (1, -1)}      # it goes on below the sleeve, so that nothing shines through between the two when a shoulder moves
        bare = polygon([p[:2] for p in as_drawn(top)] + [np.array(top[-1][:2]) + b.up * 40 * cm, np.array(top[0][:2]) + b.up * 40 * cm])      # what the neckline leaves free: a sleeve that goes away behind the back does not come out again on the other side of the strap
        for k in [k for k in side_ if away[k]]: from_the_back(c, b, side_[k], P, m, trim, hole=line([(*p, 0) for p in holes[k]], step=2.), over=bare); N_ = sys.modules['sewn'].NOTES; N_ and N_[-1].update(under=True)      # the gown is painted over this sleeve: what reaches over the armhole is not seen
    Kd = as_drawn(top) + (under[1] if sewn else []) + as_drawn(side_r) + as_drawn(side_l) + (under[-1][::-1] if sewn else []) if new('whole') else K; G = path(R0(Kd)); area(c, Kd, lit); o = -edge      # the gown ends where its three lines go (below the elbow the skirt stood out over its own edge)
    with inside(c, G): area(c, [on(.86, o * 26, 1), on(.74, o * 34), on(.66, o * 20, 1), on(.50, o * 34), on(.20, o * 24, 1), (*(np.array(on(.2, o * 80)[:2]) + b.rt * o * 40 * cm), 1), (*(np.array(on(.86, o * 80)[:2]) + b.rt * o * 40 * cm), 1)], sh)
    if sewn: H_ = holes[edge][-1] + b.up * cm; o_ = b.rt * edge * cm; q = H_ - o_ * 1.6 - b.up * 8 * cm; c.save(); c.clipPath(polygon([H_ + o_ * 60, H_, q, q - o_ * 12 - b.up * 10 * cm, q - o_ * 12 - b.up * 120 * cm, H_ + o_ * 60 - b.up * 120 * cm]), skia.ClipOp.kIntersect, True)      # the light begins in a point below the sleeve. It ran along the sleeve and round the neckline too, a stripe as if sewn on
    edge_light(c, G, P[m + '+'], edge, 1.4 * cm, .2); sewn and c.restore()
    con(c, top, ln, CON, .02, .02); con(c, side_r, ln, CON, .05, .02); con(c, side_l, ln, CON, .02, .05)
    for f, g, y in ((-30, -34, .78), (-10, -8, .80), (8, 9, .77), (28, 34, .79)): inn(c, [on(.70, f), on(.74, (f + g) / 2), on(y, g)], ln, INN, .03, .8); inn(c, [on(.67, f), on(.52, f * 1.2), on(.36, f * 1.5)], ln, INN, .03, .8)
    w = b.front('trunk', .69, .012); k = [(*(p + b.up * .9 * cm), 0) for p in w[::4]] + [(*(p - b.up * .9 * cm), 0) for p in w[::-4]]; area(c, k, P[trim]); [con(c, [(*(p + b.up * .9 * i * cm), 0) for p in w[::4]], P[trim + '_'], INN, .02, .02) for i in (1, -1)]
    for s in ('left', 'right'):
        if not new('sewn'): puff(c, b, s, P, m, trim); continue
        r = 1 if b.J[s + ' shoulder'] @ b.rt > b.J['spine top'] @ b.rt else -1; h = holes[r]; t = np.array(B(82, 222) if r > 0 else B(-66, 222)); con(c, [(*t, 0), (*h[0], 0)], ln, CON, .02, .02)
        if away[r]: con(c, [(*p, 0) for p in h], ln, CON, .02, .02); continue
        from_the_back(c, b, s, P, m, trim, hole=line([(*p, 0) for p in h], step=2.))      # over the shoulder the strap goes on to the front: only its short edge is seen
    return G


