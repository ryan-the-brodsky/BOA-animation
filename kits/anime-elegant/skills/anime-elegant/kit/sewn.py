"""sewn.py: a sleeve is sewn to the dress, it does not lie on it (a sleeve with an outline of its own looks tacked on).

Until then a puffed sleeve was an egg with a full outline: as soon as the arm rose or came forward it covered the strap, bulged over the bare chest, and the gold band of the neckline ended behind it.
Six real frames, looked at under a grid:
  - the sleeve begins at the strap of the dress; the strap lies ON it and runs over the shoulder
  - its inner edge is the armhole, from the strap down to the armpit: a thin line, never a contour, and never nearer to the neck than the strap
  - short gathers come out of that seam, others out of the hem
  - above the shoulder it rises by a small step only, .1 to .25 E
  - a full contour stands only where the sleeve lies before the chest (an arm that comes towards us) or before the room

Built in space: the rings of the posed upper arm, blown up, with a round cap; what lies on the neck's side of the armhole is hidden by the chest, unless the arm comes towards us so far that the sleeve really stands before it.

  puff(c, b, side, P, m, trim, long, big, over, hole)        for wear.puff; hole: another armhole (points of the picture from the strap down), for a lady seen from behind
  BOA_OLD=sewn                                                the egg, to compare"""
import math, cv2
import numpy as np, skia
from body import *
import pen, wear as W
from parts import new

AIR = .026                                   # metres of air between arm and cloth at the fullest place. .040 made the ladies 2.34 to 2.54 E broad from the neck to the edge of the sleeve; real frames 1.68 to 2.20
NOTES = None                                 # rulers/look.py lays a list here: every sleeve that is drawn leaves its seam and its outline in it
R_HOLE, L_HOLE = "138.5,226.5 140,243 145,275 153,314", "-79,223.5 -82,243 -87,278 -95,317"                             # the first point lies on the outline of the shoulder (wear.neck)
AT_SEAM, CAP = .16, .006                     # the cloth is flat at the seam and full in the middle: so much of the air stands at the seam, so many metres the cap rises over the strap. With .68 and .016 the sleeve stood .11 to .24 E above the shoulder, real ones at most .12 (shouldercheck.py)
RISE, TALL = 40, .10                          # degrees and head heights E: see Sleeve
FALL = 50                                    # degrees the sleeve may turn off the line of a shoulder that falls steeply (the far one of somebody turned away: 64 degrees). There the cloth goes on downwards; it left the strap level, a break of 71 degrees, real ones up to 55
ROUND = 2.4                                  # centimetres: no corner of a sleeve is sharper than this, except at the strap
BROAD = 2.26                                 # E from the middle of the neck to the outer edge, for an arm that hangs: see fitted
OUT = 3.                                     # centimetres that the outline may lie away from the hem before it counts as an outer curve of its own
SEAM = .62                                   # the pen along the seam against the pen of the outline
WIDE = 8.6                                   # of the strap, in units of the head
soft = lambda x: (lambda x: x * x * (3 - 2 * x))(min(1., max(0., x)))


def even(K, n):
    K = np.asarray(K, float)[:, :2]; s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(K, axis=0).T))]); u = np.linspace(0, s[-1], n); return np.stack([np.interp(u, s, K[:, i]) for i in (0, 1)], 1)


def root_at(b, right):
    """Where the shoulder leaves the neck, in the picture; with a raised arm it climbs."""
    if not W.tubes(): return np.array(W.Throat(W.Chest(b))(*((59, 188) if right else (-26, 180))))
    L = W.tube.climb(b, right); return np.array(W.tube.of(b)['near' if right else 'far'][4][:2]) if L is None else L[0]


def rim(b, x, right):
    """The point of the drawn outline of the shoulder over the place x of the chest: the same points as in wear.neck. The left strap's corner lay 3 to 4 units below that line, for every lady: a hair of skin between the strap and the outline."""
    if W.tubes(): K = line(W.tube.of(b)['near' if right else 'far'][4:], step=.5)[:, :2]; return K[int(np.abs((K - np.array(W.Chest(b)(x, 222))) @ b.rt).argmin())]
    H = W.Throat(W.Chest(b)); K = line(H.row("55.5,182 58,194 67,203 83,209.5 105,217 132,225 166,235" if right else "-25.5,184 -28,195 -37,203 -51,209 -66,216 -80,223"), step=.5)[:, :2]; return K[int(np.abs((K - np.array(W.Chest(b)(x, 222))) @ b.rt).argmin())]


def armhole(b, side, hole=None):
    """The seam in the picture from the strap down to the armpit, 24 points; is this the sleeve on the right of the picture; how far is the arm raised (0..1); the two corners of the strap on the outline of the shoulder, sleeve side and neck side."""
    S, E = b.J[side + ' shoulder'], b.J[side + ' elbow']; right = bool(S @ b.rt > b.J['spine top'] @ b.rt); d = (E - S) / max(1e-6, float(np.hypot(*(E - S))))
    if hole is not None: return even(hole, 24), right, 0., None
    B = W.Chest(b); K = np.array([p[:2] for p in B.row(R_HOLE if right else L_HOLE)], float); up = soft((float(d @ b.up) + .10) / .45); tip = [rim(b, 138.5 if right else -79, right), rim(b, 130 if right else -70, right)]; K[0] = tip[0]
    if up > 0:                                                                                                            # the arm goes up and takes the strap with it: it lies on the skin of the raised shoulder (wear.raised)
        root = root_at(b, right); e = sorted(b.ends(side + ' arm', .16), key=lambda p: p @ b.up); top = W.tube.climb(b, right) if W.tubes() else None; top = line([(*root, 0), (*((root + e[1]) / 2 - b.up * .6 * b.m1 / 100), 0), (*e[1], 0)], step=1.)[:, :2] if top is None else top; i = int(len(top) * .66); j = i - int((np.hypot(*(top[i] - top[:i + 1]).T) < WIDE * b.u).sum()); in_, top = top[max(0, j)], top[i]
        if top @ b.up > K[0] @ b.up: tip = [K[0] + (top - K[0]) * up, tip[1] + (in_ - tip[1]) * up]; K = K + (top - K[0]) * up * np.array([1, .70, .32, .10])[:, None]
    return even(line([(*p, 0) for p in K], step=2.), 24), right, up, tip


def note(b, side, C, hole=None, lines=()):
    """What shouldercheck.py asks of a puffed sleeve: the shape that is painted (points in the picture, closed), the seam it ought to begin at, the line of the shoulder that runs towards it."""
    K, right, up, tip = armhole(b, side, hole); v = b.J3[side + ' elbow'] - b.J3[side + ' shoulder']; v = v / max(1e-9, float(np.linalg.norm(v))); root = root_at(b, right)
    NOTES.append(dict(kind='puff', lines=[np.asarray(l, float)[:, :2] for l in lines], b=b, who=b.who, pic=b.pic, side=side, outline=np.asarray(C, float)[:, :2], seam=K, hole=np.asarray(K, float)[:, :2], shoulder=[] if tip is None else np.array([root, tip[1], tip[0]]), neck=np.array(W.Chest(b)(20, 216)), E=104 * b.u, up=b.up, rt=b.rt, right=right, raised=up,
                      toward=-float(v @ (b.c['fwd'] / np.linalg.norm(b.c['fwd']))), hangs=float(v[2]) < -.90, steep=-float(v[2]), across=float(v @ b.c['right']) * (-1 if b.mirror else 1) * (-1 if right else 1)))


def fitted(b, side, long, big, hole):
    """The sleeve of an arm that hangs reaches at most BROAD head heights from the middle of the neck: what is too much is taken out of the air in the cloth, never out of the arm (two ladies: 2.36 and 2.41; real ones up to 2.20)."""
    S = Sleeve(b, side, long, big, hole); v = b.J3[side + ' elbow'] - b.J3[side + ' shoulder']; w = soft((-float(v[2]) / max(1e-9, float(np.linalg.norm(v))) - .82) / .08)
    if hole is not None or w <= 0: return S
    more = (float(((S.C - np.array(W.Chest(b)(20, 216))) @ (np.array(b.rt) * (1 if S.right else -1))).max()) - BROAD * 104 * b.u) / b.m1 * w; return S if more <= 0 else Sleeve(b, side, long, max(.010, big - more), hole)


class Sleeve:
    """The shape of one sleeve and its ways: seam, upper side, lower side, hem; at(u, y): u 0 at the armpit to 1 at the strap, y 0 at the seam to 1 at the hem."""
    def __init__(s, b, side, long=.33, big=AIR, hole=None):
        kind = side + ' arm'; s.b, s.side, s.kind, s.long = b, side, kind, long; s.hole, s.right, s.up, s.tip = armhole(b, side, hole); S3, E3 = b.J3[side + ' shoulder'], b.J3[side + ' elbow']; v = E3 - S3; L = float(np.linalg.norm(v)); v = v / L; s.toward = -float(v @ (b.c['fwd'] / np.linalg.norm(b.c['fwd'])))
        thin = W.arm_scale(b, kind); cm = b.m1 / 100; full = lambda y: (1 - y ** 6) * (AT_SEAM + (1 - AT_SEAM) * math.sin(math.pi / 2 * min(1., y / .50)) - .22 * max(0., (y - .50) / .50) ** 2) + .34 * y ** 6; T = np.linspace(0, long, 9); sag = np.array([0, 0, -1.]) * big * .30 * (1 - abs(v[2]))
        ring = lambda t: b.ring(kind, t, big * full(t / long), 1 + (max(1., thin(t)) - 1) * (t / long))[0] + sag * full(t / long); r0, c0 = ring(0.), b.ring(kind, 0.)[1]; rad = float(np.linalg.norm(r0 - c0, axis=1).mean()); high = .030 + CAP                             # the cap stands this far over the joint: 3 cm of shoulder and the air
        caps = [c0 + (r0 - c0) * math.cos(a) - v * high * math.sin(a) for a in (1.45, 1.15, .80, .42)]; Q = [b.at(q) for q in caps + [ring(t) for t in T]]; s.rad = rad
        inner = np.array(b.rt) * (-1 if s.right else 1); k = max(1., min(4., 1500 / b.m1)); A = np.concatenate(Q + [s.hole]); lo = np.floor(A.min(0)) - 14 * cm; w, h = (np.ceil(A.max(0) + 14 * cm - lo) * k).astype(int)
        w, h = min(w, 6000), min(h, 6000); put = lambda m, K: cv2.fillPoly(m, [np.round((np.asarray(K) - lo) * k * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); blow = lambda q: cv2.convexHull(np.concatenate(q).astype(np.float32))[:, 0]
        M, F, N = (np.zeros((h, w), np.uint8) for _ in range(3)); [put(M, blow(q)) for q in zip(Q[:-1], Q[1:])]; put(M, blow([s.hole[:-3], Q[5]]))
        T0, low = s.hole[0], s.hole[-1]; lean = unit(b.up * 1. - inner * .75); away = unit(low - s.hole[-5]); v_ = np.linspace(0, 1, 24); under_ = s.hole + inner * (3.8 * b.u * np.clip(1 - v_ / .32, 0, 1))[:, None]; hem = b.front(kind, long, 0., max(1., thin(long)), 21); e_in = hem[-1] if np.hypot(*(T0 - hem[0])) + np.hypot(*(low - hem[-1])) < np.hypot(*(T0 - hem[-1])) + np.hypot(*(low - hem[0])) else hem[0]; near_ = 1. if getattr(b, 'covered', {}).get(side) is False else soft((s.toward + .30) / .30); low = low + inner * max(0., float((e_in - low) @ inner) + .4 * cm) * near_;      # an arm that is drawn back lies behind the chest: there the seam stays where it is (a young lady, an old lady: the sleeve lay on the neckline). Only if the breast covers it (wear.beside): an arm that stands before the breast showed a wedge of skin between sleeve and bodice (a lady)
        under_ = under_ + (low - s.hole[-1]) * (lambda x: x * x * (3 - 2 * x))(np.clip((v_ - .15) / .85, 0, 1))[:, None]      # where the arm lies before the chest the inner edge runs from the seam to the hem in one curve; the two joined made a step
        put(N, np.concatenate([[under_[0] + lean * 30 * cm + inner * 60 * cm, under_[0] + lean * 30 * cm], under_, [low + away * 2.5 * cm, low + away * 2.5 * cm + inner * 60 * cm]]))      # everything on the neck's side of the seam
        s.across = float((E3 - S3) @ (b.c['right'] * (-1 if b.mirror else 1)) / L * (-1 if s.right else 1)); t1 = min(long, max(.03, .095 / max(.05, s.toward + .8 * max(0., s.across - .2)))) if s.toward > 0 else long; s.t1 = t1      # across: the arm reaches over the chest to the other side; there the whole sleeve stands before it (a scrap of strap lay between two halves of the sleeve)
        s.front = None
        if t1 < long - 1e-3: q = [b.at(ring(t)) for t in np.linspace(t1, long, 7)]; [put(F, blow(z)) for z in zip(q[:-1], q[1:])]; s.front = polygon(hull_line(q))
        if s.front is not None and s.across < .55:                                                                       # the arm comes towards us: its sleeve stands before the chest, but the strap begins free on the shoulder and the sleeve comes forward only below it; as a whole round it was the egg again
            late = .30 - .24 * soft((s.toward - .45) / .20)                                                              # an arm that comes towards us by less than half of its length keeps the upper part of its sleeve on its own side of the strap (shouldercheck.py: cover).
            more = s.hole + inner * ((2.4 + 14 * max(0., s.across)) * cm * np.array([soft((x - late) / .55) for x in v_]))[:, None]; N2 = np.zeros((h, w), np.uint8); put(N2, np.concatenate([[more[0] + lean * 30 * cm + inner * 60 * cm, more[0] + lean * 30 * cm], more, [more[-1] + away * 40 * cm, more[-1] + away * 40 * cm + inner * 60 * cm]])); F = np.minimum(F, 255 - N2)
            K = cv2.findContours((F > 127).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]; s.front = polygon(max(K, key=cv2.contourArea)[:, 0] / k + lo) if len(K) else None
        if near_ > .5: q = b.at(b.ring(kind, long, .003, max(1., thin(long)))[0]); put(F, blow([q, q + b.at(b.ring(kind, min(.24, long * .7))[1]) - b.at(b.ring(kind, long)[1])]))      # where the drawn arm begins it is always covered: in the armpit a corner of glove looked out
        s.hem2 = b.front(kind, min(long + .016 / L, 1.), 0., max(1., thin(long)), 21); O = np.zeros((h, w), np.uint8); way = unit(s.hem2.mean(0) - hem.mean(0)) * 40 * cm; put(O, np.concatenate([hem, [hem[-1] + way, hem[0] + way]])); on = unit(e_in - hem.mean(0)) * 20 * cm; s.toward < -.30 and near_ > .5 and put(O, [e_in, e_in + on, e_in + on + way, e_in + way])      # (an arm before the breast that goes away from us: a tail hung under the end of the hem) beyond the edge of the hem that faces us the arm comes out, also when the opening is turned towards us
        M = np.maximum(np.minimum(M, 255 - N), F); hang = soft((-float(v[2]) - .30) / .40)
        if hole is None and hang > 0:                                                                                     # an arm that hangs: from the corner of the strap the cloth rises like in the nine real sleeves, RISE degrees off the line of the shoulder and never more than TALL above it. The posed shoulder may stand higher than the drawn one (an old lady: 69 degrees)
            o_, a_ = -inner, unit(s.tip[0] - s.tip[1]); root_ = root_at(b, s.right); f_ = s.tip[1] - root_; phi = min(1.4, max(min(.14, math.atan2(float(f_ @ b.up), float(f_ @ o_)) + math.radians(FALL)), math.atan2(float(a_ @ b.up), float(a_ @ o_)) + math.radians(RISE + (85 - RISE) * (1 - hang)))); H_ = (TALL + .5 * (1 - hang)) * 104 * b.u; x_ = np.linspace(0, 150 * b.u, 60); y_ = H_ * (1 - np.exp(-x_ * math.tan(phi) / H_)) if phi > 0 else x_ * math.tan(phi)
            K_ = T0 + o_ * x_[:, None] + b.up * y_[:, None]; Z = np.zeros((h, w), np.uint8); put(Z, np.concatenate([K_, [K_[-1] + b.up * 60 * cm, T0 + b.up * 60 * cm]])); M = np.minimum(M, 255 - Z)
        r = 5.5 * cm * k; J = cv2.distanceTransform((M < 128).astype(np.uint8), cv2.DIST_L2, 5) <= r; J = cv2.distanceTransform(J.astype(np.uint8), cv2.DIST_L2, 5) > r; top = np.zeros((h, w), np.uint8); put(top, np.concatenate([[under_[0] + lean * 30 * cm + inner * 60 * cm, under_[0] + lean * 30 * cm], under_[:7], [under_[6] + inner * 60 * cm]])); M = np.maximum(M, np.minimum(J.astype(np.uint8) * 255, 255 - top))      # cloth has no hollow corners: where the part before the chest pushes out under the seam, an arc fills the step
        if hole is None and s.toward < -.30:                                                                              # the strap lies on the sleeve, never the other way round: nothing on the neck's side of the band (a lady's curtsy: an arm that goes away from us brought a wedge of sleeve onto the bare chest). At the corner of the strap itself a hair of it stays below the band, else a dot of the room shines through
            e_ = ends(b, s.right, s.tip)[0][0]; e_ = e_ + inner * (3.8 * b.u * np.clip(np.linspace(-2.125, 1, len(e_)), 0, 1))[:, None]; B_ = W.Chest(b); low_ = [np.array(B_(*p)) for p in (((27, 322), (74, 312)) if s.right else ((-16, 322), (-46, 312)))]; Y = np.zeros((h, w), np.uint8); put(Y, np.concatenate([low_, e_, [e_[-1] + lean * 30 * cm, e_[-1] + lean * 30 * cm + inner * 60 * cm, low_[0] + inner * 60 * cm]])); M = np.minimum(M, 255 - Y)
        M = np.minimum(M, 255 - O)
        if s.front is not None:                                                                                           # we look into the opening: the full cloth ends at the ends of the band. It went past them on both sides in sharp points, a torn flap, and lay on the bare chest with a square corner
            e0, e1 = hem[0], hem[-1]; w_ = unit(way); lat = unit(e0 - e1); bow = float((hem[10] - (e0 + e1) / 2) @ w_) / max(1e-6, float(np.hypot(*(e0 - e1))))
            if bow < -.06 and s.across < .30: Y = np.zeros((h, w), np.uint8); put(Y, [e0, e0 + (lat + w_ * .18) * 60 * cm, e0 + (lat + w_) * 60 * cm, e1 + (w_ - lat) * 60 * cm, e1 + (w_ * .18 - lat) * 60 * cm, e1]); M = np.minimum(M, 255 - Y)
            big_ = cv2.distanceTransform((M > 127).astype(np.uint8), cv2.DIST_L2, 5); r = min(ROUND * cm * k, .5 * float(big_.max())); J = (cv2.distanceTransform((big_ <= r).astype(np.uint8), cv2.DIST_L2, 5) <= r).astype(np.uint8) * 255      # an arm that points straight at us leaves only a narrow ring of cloth: there the corners are rounded less
            at_ = lambda p: tuple(int(v) for v in np.round((p - lo) * k)); Y = np.full((h, w), 0 if s.across >= .30 else 255, np.uint8)
            if s.across < .30: [cv2.circle(Y, at_(p), int(4.5 * cm * k), 0, -1) for p in (e0, e1)]                        # only beside the band; the rest of the outline stays as it is
            [cv2.circle(Y, at_(p), int(q * cm * k), 255, -1) for p, q in ((T0, 3.), (e0, 2.2), (e1, 2.2))]; M = np.minimum(M, np.maximum(J, Y))
        C = max(cv2.findContours((M > 127).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea)[:, 0] / k + lo; C = smooth(even(np.concatenate([C, C[:1]]), 361)[:-1], max(1.2, .75 * cm / (np.hypot(*np.diff(C, axis=0).T).sum() / 360)), True); s.C = C
        near = lambda p: int(np.hypot(*(C - p).T).argmin()); a, z = hem[0], hem[-1]; i = near(T0); j, l = near(a), near(z); n = len(C)
        go = lambda i, j, st: C[[(i + st * q) % n for q in range((st * (j - i)) % n + 1)]]
        one, two = go(i, j, 1), go(i, j, -1); s_ = 1 if not any(np.hypot(*(one - C[l]).T) < 1e-6) else -1                 # from the strap to the hem's nearer end, without crossing the other end
        s.out = go(j, l, s_); v_h = even(hem, 60); s.out = s.out if len(s.out) > 8 and float(np.hypot(*(s.out[:, None] - v_h[None]).transpose(2, 0, 1)).min(1).max()) > OUT * cm else None      # from one end of the hem to the other, on the side where the strap is not. As a rule that is the hem itself. An arm that reaches across the chest turns the opening to the front: then the strap's corner lies beside the hem, and this is the whole outer curve of the sleeve (a young lady had none for two seconds)
        p, q = (go(i, j, s_), go(i, l, -s_)); f = lambda K: float(np.hypot(*(K - low).T).min())
        if f(p) < f(q): p, q, hem, s.hem2, s.out = q, p, hem[::-1], s.hem2[::-1], None if s.out is None else s.out[::-1]                                                  # p: over the shoulder; q: along the seam and the armpit
        s.over, s.under, s.hem = p, q, hem; g = int(np.hypot(*(q - low).T).argmin()); s.free = even(q[g:], 12) if len(q) - g > 2 else even([q[-1], hem[-1]], 12)
        s.c0, s.c1, s.d0, s.d1 = even(s.hole[::-1], 24), even(hem[::-1], 24), even(s.free, 24), even(p, 24)
        if s.out is not None: m = len(s.out) // 3; s.c0, s.d0, s.d1 = even(s.out[m:2 * m + 1][::-1], 24), even(s.out[2 * m:], 24), even(s.out[:m + 1][::-1], 24)      # the folds hang between that curve and the hem

    def at(s, u, y, k=0):
        """A point of the sleeve in its own net."""
        f = lambda K, x: K[0] + (K[1] - K[0]) * 23 * x if x < 0 else K[-1] + (K[-1] - K[-2]) * 23 * (x - 1) if x > 1 else np.array([np.interp(x * 23, range(24), K[:, i]) for i in (0, 1)])
        u_, y_ = min(1.4, max(-.4, u)), min(1.3, max(-.3, y)); a, b_ = f(s.c0, u_), f(s.c1, u_); c, d = f(s.d0, y_), f(s.d1, y_); p = (1 - y_) * a + y_ * b_ + (1 - u_) * c + u_ * d - ((1 - u_) * (1 - y_) * s.c0[0] + u_ * (1 - y_) * s.c0[-1] + (1 - u_) * y_ * s.c1[0] + u_ * y_ * s.c1[-1]); return (*p, k)


def fold(c, K, ln, a, z, cm):
    """A gather in the cloth. One that is shorter than 1.6 cm in the picture is a dot, not a fold, and is left out (a young lady, a lady: specks on the sleeve). And it runs out, it does not curl round: where it has turned by 62 degrees it ends (an old lady, a lady)."""
    if np.hypot(*np.subtract(K[-1][:2], K[0][:2])) <= 1.6 * cm: return
    L = np.asarray(pen.line(K, step=2.), float)[:, :2]; d = np.diff(L, axis=0); w = np.abs(np.cumsum((np.diff(np.degrees(np.arctan2(d[:, 1], d[:, 0]))) + 180) % 360 - 180)); i = np.flatnonzero(w > 62)
    inn(c, [(*p, 0) for p in L[:max(i[0], 6) + 2:3]] if len(i) else K, ln, INN, a, z)


def puff(c, b, side, P, m='dress', trim='gold', long=.33, big=None, over=None, hole=None):
    lit, sh, dk, ln = W.cloth(P, m); s = fitted(b, side, long, AIR, hole); cm = b.m1 / 100; X = s.at; K = [(*p, 1) for p in s.C[::2]]; shape = path(K)
    if NOTES is not None: note(b, side, s.C, hole, [l for l in (s.over, s.under, s.hem, s.out) if l is not None])
    c.save(); over is not None and c.clipPath(over, skia.ClipOp.kDifference, True); arm = getattr(b, 'arm_shape', {}).get(side)
    if arm is not None and s.toward > 0:                                                                                  # we look into the opening: the drawn arm begins at .26 of its length, behind that one saw the wall
        c.save(); c.clipPath(polygon(hull_line([b.at(b.ring(s.kind, long, .003, max(1., W.arm_scale(b, s.kind)(long)))[0]), s.hem])), skia.ClipOp.kIntersect, True); c.clipPath(arm, skia.ClipOp.kDifference, False); c.drawPaint(paint(dk)); c.drawPath(polygon(hull_line([b.at(b.ring(s.kind, t)[0]) for t in (.08, long + .06)])), paint(P['skin2'])); c.restore()
    if s.tip is not None:                                                                                                 # between the corner of the strap and the round corner of the sleeve a crumb of skin was left: three pixels, on a dark wall as bright as a spark
        E0 = ends(b, s.right, s.tip)[0][0]; m = s.C.mean(0); P0 = s.C[int(np.hypot(*(s.C - E0[-1]).T).argmin())]; j = max(0, len(E0) - 1 - int((np.hypot(*(E0 - E0[-1]).T) < .8 * cm).sum())); area(c, [(*p, 1) for p in (E0[-1], P0, P0 + unit(m - P0) * 1.5 * cm, E0[j] + unit(m - E0[j]) * 1.5 * cm, E0[j])], dk)
    area(c, K, lit); L_ = unit(np.array(pen.LIGHT, float)); t_ = np.array([-L_[1], L_[0]]); m = s.C.mean(0); hi, wi = (float(np.percentile(np.abs((s.C - m) @ v), 92)) for v in (L_, t_)); q = lambda x, y, k=0: (*(m + t_ * x * wi - L_ * y * hi), k)      # the shadow lies on the side away from the light, as on a ball, whichever way the arm points: asked of the arm it flipped in the middle of a movement
    with inside(c, shape):
        area(c, [q(-1.5, -.50, 1), q(-.90, -.02), q(-.66, .14), q(-.56, -.16, 1), q(-.44, .26), q(-.16, .42), q(-.02, .04, 1), q(.10, .44), q(.36, .36), q(.52, -.10, 1), q(.62, .24), q(.88, .0), q(1.5, -.50, 1), q(1.5, 3, 1), q(-1.5, 3, 1)], sh)
        W.calm(b) or area(c, [q(-1.4, .60, 1), q(-.50, .72), q(-.10, .92, 1), q(.0, .74), q(.46, .70), q(1.4, .44, 1), q(1.4, 3, 1), q(-1.4, 3, 1)], dk, .55)
        for u, u1, y1 in ((.14, .12, .22), (.36, .33, .42), (.56, .57, .24), (.74, .78, .44), (.91, .94, .30)) if s.out is None else (): fold(c, [X(u, .0), X((u * .6 + u1 * .4), y1 * .45), X(u1, y1)], ln, .03, .8, cm)      # gathers out of the seam
        for u, u1, y1 in ((.16, .12, .76), (.36, .33, .64), (.55, .57, .80), (.72, .77, .62), (.89, .94, .78)): fold(c, [X(u, 1.0), X(u * .6 + u1 * .4, 1 - (1 - y1) * .45), X(u1, y1)], ln, .04, .75, cm)      # and out of the hem
    con(c, [(*p, 0) for p in s.over[::3]] + [(*s.over[-1], 0)], ln, CON, .03, .04)                                       # over the shoulder: the one outline
    if s.out is not None: con(c, [(*p, 0) for p in s.out[::3]] + [(*s.out[-1], 0)], ln, CON, .02, .02)
    if s.tip is not None and s.out is None: e_ = rim(b, 138.5 if s.right else -79.5, s.right) if W.tubes() else W.Throat(W.Chest(b))(*((138.5, 226.9) if s.right else (-80, 223))); con(c, [(*p, 0) for p in ((E0[-1], e_, P0) if np.hypot(*(e_ - E0[-1])) < 9 * b.u else (E0[-1], (E0[-1] + P0) / 2, P0))], ln, CON, .02, .02)      # and it runs on from the strap: the line of the neck fades out just there
    w = s.under; d = np.array([np.hypot(*(s.hole - p).T).min() for p in w]); low = int(np.hypot(*(w - s.hole[-1]).T).argmin()); part = np.linspace(0, 1, len(w)); thick = SEAM + (1 - SEAM) * np.clip(np.where(np.arange(len(w)) > low, 1., d / (1.6 * cm)), 0, 1)
    thick = np.convolve(np.pad(thick, 9, 'edge'), np.ones(19) / 19, 'valid'); con(c, [(*p, 0) for p in w[::3]] + [(*w[-1], 0)], ln, CON, .02, .05, press=[(float(part[i]), float(thick[i])) for i in range(0, len(w), max(1, len(w) // 24))])
    e_ = (s.hem[0] + s.hem[-1]) / 2; sag = float((s.hem[10] - e_) @ unit(s.hem2.mean(0) - s.hem.mean(0))) / max(1e-6, float(np.hypot(*(s.hem[-1] - s.hem[0])))); z = 3 if sag > .10 else 2 if sag > .05 else 0; H1 = s.hem[z:len(s.hem) - z]      # seen from above both edges of the band end in one upright line: a thorn of gold on the sleeve. The full cloth hangs over that corner
    for K in ((s.hem[:z + 1], s.hem[-z - 1:]) if z else ()): con(c, [(*p, 0) for p in K], ln, CON, .02, .02)
    band = [(*p, 0) for p in H1] + [(*s.hem2[-1], 1)] + [(*p, 0) for p in s.hem2[::-1][1:]]; band[0] = (*band[0][:2], 1); band[-1] = (*band[-1][:2], 1); band[len(H1) - 1] = (*H1[-1], 1); area(c, band, P[trim])
    with inside(c, R0(band)): a, z = (s.hem[0], s.hem[-1]) if (s.hem[0] - s.hem[-1]) @ L_ < 0 else (s.hem[-1], s.hem[0]); v = z - a; g = unit(np.array([-v[1], v[0]])) * 6 * cm; area(c, [(*(a + v * -.5 + g), 1), (*(a + v * .42 + g), 1), (*(a + v * .50 - g), 1), (*(a + v * -.5 - g), 1)], P[trim + '2'])
    con(c, [(*p, 0) for p in H1[::2]] + [(*H1[-1], 0)] * (len(H1) % 2 == 0), P[trim + '_'], INN, .02, .02); con(c, [(*p, 0) for p in s.hem2[::2]], P[trim + '_'], INN, .02, .02); c.restore()
    if hole is None: strap(c, b, s, P)
    return shape


def ends(b, right, tip):
    """The last bit of the neckline's band up to the shoulder: its outer and its inner edge, from the breast to the strap's corner. An arm that rises takes them along. The gown and the strap over the sleeve are both built from these two lines: before, a second end of the band stood beside the strap."""
    B = W.Chest(b); old = [np.array(p[:2]) for p in B.row("138.5,226.5 130,224.5" if right else "-79,223.5 -70,222")]; go = [t - o for t, o in zip(tip, old)]; E = []
    for t, at, g in zip(("74,312 112,287 133,252 138.5,226.5!", "26,313 70,303 106,279 125,248 130,224.5!") if right else ("-16,322 -46,312 -70,286 -81,250 -78,226!", "-13,313 -40,304 -62,281 -73,248 -70,222!"), ((112, 287), (106, 279)) if right else ((-70, 286), (-62, 281)), go):
        K = line(B.row(t), step=1.)[:, :2]; K = K[int(np.hypot(*(K - np.array(B(*at))).T).argmin()):]; x = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(K, axis=0).T))]); x = x / max(1e-6, x[-1]); E.append(K + g * (x * x * (3 - 2 * x))[:, None])
    return E, go


def band(b):
    """The neckline of the gown (points from the left strap to the right one) and the whole closed band, with both ends where the arms have taken them."""
    B = W.Chest(b); S = {bool(b.J[s + ' shoulder'] @ b.rt > b.J['spine top'] @ b.rt): s for s in ('left', 'right')}
    if len(S) < 2: return None
    (lo, li), (ro, ri) = (ends(b, r, armhole(b, S[r])[3])[0] for r in (False, True)); some = lambda K: [(*p, 0) for p in K[:-1][::max(1, len(K) // 6)]] + [(*K[-1], 1)]
    neck = some(li)[::-1] + B.row("-40,304 -13,313 26,313 70,303") + some(ri); return neck, neck + some(ro)[::-1] + B.row("74,312 27,322 -16,322 -46,312") + some(lo)


def above(b):
    """What lies over the outline of the shoulder at both straps: there no line of the gown may stand out."""
    p = skia.Path()
    for s in ('left', 'right'):
        _, r, _, tip = armhole(b, s); v = unit(tip[0] - tip[1]) * 7 * b.u; a, z = tip[0] + v, tip[1] - v; up = np.array([v[1], -v[0]]); up = unit(up if up @ b.up > 0 else -up); g = up * CON * .2; p.addPath(polygon([a + g, z + g, z + up * 26 * b.u, a + up * 26 * b.u]))
    return p


def strap(c, b, s, P):
    """The strap of the neckline lies on the sleeve and runs over the shoulder: the last bit of the band (wear.gown, the same two curves) once more, now in front. It ends exactly on the outline of the shoulder. Where the sleeve itself stands before the chest, it covers the strap."""
    trim = getattr(b, 'strap', None)
    if trim is None: return
    B, r = W.Chest(b), s.right; E, go = ends(b, r, s.tip); g = np.gradient(np.concatenate([s.C[-3:], s.C, s.C[:3]]), axis=0)[3:-3]; g = np.stack([g[:, 1], -g[:, 0]], 1) / np.maximum(1e-6, np.hypot(*g.T))[:, None]; g = g if ((s.C - s.C.mean(0)) * g).sum() > 0 else -g; near = polygon(s.C + g * .7 * b.m1 / 100)
    c.save(); s.front is not None and c.clipPath(s.front, skia.ClipOp.kDifference, True); c.save(); c.clipPath(near, skia.ClipOp.kIntersect, True); q = [(*p, 1) for p in E[0][::3]] + [(*E[0][-1], 1)] + [(*E[1][-1], 1)] + [(*p, 1) for p in E[1][::-3]]; area(c, q, P[trim])
    if r:
        with inside(c, path(q)): g = np.array(go[0]); area(c, [(*(np.array(p[:2]) + g * f), p[2]) for p, f in zip(B.row("76,300 116,275 142,230! 170,240! 124,300 80,320"), (0, .2, 1, 1, .2, 0))], P[trim + '2'])
    for K in E: con(c, [(*p, 0) for p in K[::4]] + [(*K[-1], 0)], P[trim + '_'], INN, .02, .02)
    c.restore()                                                                                                           # only as far as the sleeve reaches: further down lies the gown's own band, and a frill on it (an old lady: the strap ended there in a broad cut corner)
    con(c, [(*(E[0][-1] + (E[1][-1] - E[0][-1]) * f), 0) for f in (0, .33, .67, 1)], P[trim + '_'], CON, .02, .02); c.restore()
