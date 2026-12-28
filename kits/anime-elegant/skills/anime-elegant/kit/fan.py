"""fan.py: the open fan in the hand that holds it, built in space.

Fingers do not lie on top of the blades. So the rivet lies in the hand of the posed body: palm towards us, index and middle finger behind the blades, the thumb in front along them, ring and little finger closed round the rivet end. Thirteen plain ivory blades lie over one another in one direction, in a plane that is turned a little away from us, with one painted band.

fan_hand(c, b, P, side, limb, dark, size, turn, lean, wide)     limb, dark: what bare_arm returned. The scene needs fingers=True, the hand hold=.03."""
from body import *
from grown import grown
from parts import new


def blades(b, at, U, V, R, lean, wide, n):
    """Each blade as a function of (along, across -1..1) in the picture."""
    step = math.radians(wide) / (n - 1); out = []
    for i in range(n):
        a = math.radians(lean) + (i - (n - 1) / 2) * step; e, f = U * math.cos(a) + V * math.sin(a), V * math.cos(a) - U * math.sin(a)
        half = lambda r: float(np.interp(r, [-.05, .03, .36, .88, .965, 1.0], [.016, .022, .36 * step * .56, .88 * step * .63, .965 * step * .44, .0]))
        out.append(lambda r, x, e=e, f=f: b.at(at + (e * r + f * half(r) * x) * R))
    return out


def outline(X): return [(*X(-.05, -1), 1), (*X(.03, -1), 0), (*X(.36, -1), 0), (*X(.88, -1), 0), (*X(.965, -1), 0), (*X(1., 0), 1), (*X(.965, 1), 0), (*X(.88, 1), 0), (*X(.36, 1), 0), (*X(.03, 1), 0), (*X(-.05, 1), 1)]


def open_fan(c, b, P, at, U, V, R, lean=-6., wide=122., n=13, band=(.70, .79), front=None):
    """front: what lies on the fan and throws its shadow there."""
    lit, sh, dk, ln = HA.tones(P, 'ivory'); red, red2, *_ = HA.tones(P, 'ribbon'); gilt, *_, gl = HA.tones(P, 'gilt'); B = blades(b, at, U, V, R, lean, wide, n); S = [path(outline(X)) for X in B]
    p = paint(ln); p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(CON * 2); p.setStrokeJoin(skia.Paint.kRound_Join); [c.drawPath(s, p) for s in S]                      # the contour round the whole fan: what the blades do not cover again
    for i, (X, s) in enumerate(zip(B, S)):                                 # the ribs are a row because a fan is one (rulers/fewcheck.py)
        c.drawPath(s, paint(lit)); last = i == n - 1
        with inside(c, s):
            if not last: area(c, [(*X(.26, 1), 1), (*X(.70, .52), 0), (*X(1.02, .16), 1), (*X(1.02, 1.3), 1), (*X(.26, 1.3), 1)], sh)
            for m, x0, x1 in ((red, -1.2, 1.2), (red2, .42, 1.2)):
                if m is red or not last: area(c, [(*X(band[0], x0), 1), (*X(band[1], x0), 1), (*X(band[1], x1), 1), (*X(band[0], x1), 1)], m)
        if i:
          with repeats('ribs of the fan'): inn(c, [(*X(r, -1), 0) for r in ((.055,) if i % 2 == 0 else ()) + (.13, .30, .5, .7, .88)] + [(*X(.965, -1), 0), (*X(1., 0), 0)], ln, INN * .72, .12, .05, .2)
    if front is not None:
        for s in S:
            with inside(c, s): c.drawPath(moved(front, 7, 9), paint(sh))
    r = .020 * R * b.metre(at); q = b.at(at); c.drawPath(oval(*q, r + 1.4, r + 1.4), paint(gl)); c.drawPath(oval(*q, r, r), paint(gilt))


def drawn_hold(c, b, P, side, limb, dark, size, turn, lean, wide, radius, tip, kind, glove=None):
    """The same fan in the drawn hand of handwork.py: the rivet lies where that hand holds it."""
    import handwork as HW
    W = b.J3[side + ' wrist']; h = b.d['hands'][side + ' hand']; a = np.array(h['thumb_side'], float); s_, tu = b.u * size * .92, b.hand_turn(side); f, t_ = (b.at(W + .1 * np.array(h[q], float)) - b.at(W) for q in ('fingers', 'thumb_side')); flip = bool(f[0] * t_[1] - f[1] * t_[0] > 0)
    q = HW.spot('fanhold', tuple(b.J[side + ' wrist']), s_, tu, flip, kind); at = W + np.array(h['fingers'], float) * .05 + np.array(h['palm'], float) * .03; m = b.metre(at); d = q - b.at(at); d = d * np.array([-1 if b.mirror else 1, 1]); at = at + np.asarray(b.c['right'], float) * d[0] / m - np.asarray(b.c['up'], float) * d[1] / m
    t = math.radians(turn); s = 1 if (b.at(at + a * .1) - b.at(at))[0] > 0 else -1; U = unit(np.array([0, tip, 1.])); V = np.array([math.cos(t) * s, -math.sin(t), 0.]); V = unit(V - (V @ U) * U); R = radius * b.u / b.metre(at)
    HW.draw(c, P, 'fanhold', tuple(b.J[side + ' wrist']), s_, tu, flip, limb, dark, kind=kind, glove=glove, light=(.55 if b.mirror else -.55, -.84), thing=lambda c, h_, z: open_fan(c, b, P, at, U, V, R, lean, wide), front=('thumb', 'middle', 'ring', 'little'))


def fan_hand(c, b, P, side, limb, dark=(), size=1.25, turn=32., lean=-8., wide=122., radius=165., tip=.12, kind='woman', **k):
    """turn: degrees by which the fan's plane is turned from the plane of the picture; radius: in points of the head."""
    W = b.J3[side + ' wrist']; h = b.d['hands'][side + ' hand']; a, n, g = (np.array(h[q], float) for q in ('thumb_side', 'palm', 'fingers')); G = lambda q: W + (q - W) * size
    at = G(b.J3[side + ' index 1'] * .55 + b.J3[side + ' thumb 2'] * .45) + n * .016 - g * .012; t = math.radians(turn); s = 1 if (b.at(at + a * .1) - b.at(at))[0] > 0 else -1
    if new('hands'):
        import grasp
        if new('fanback') and grasp.seen(b, side) < -.3: return grasp.fan(c, b, P, side, limb, dark, size=size, turn=turn, lean=lean, wide=wide, radius=radius, tip=tip, kind=kind, glove=k.get('glove'), back=True)      # the arm shows the back of the hand: the drawing from the palm cannot sit on it
        return drawn_hold(c, b, P, side, limb, dark, size, turn, lean, wide, radius, tip, kind, k.get('glove'))
    U = unit(np.array([0, tip, 1.])); V = np.array([math.cos(t) * s, -math.sin(t), 0.]); V = unit(V - (V @ U) * U); R = radius * b.u / b.metre(at); th = math.radians(lean + wide * .30)
    grown(c, b, P, side, limb, dark, size=size, kind=kind, open=dict(index=.92, middle=.80), thumb=U * math.cos(th) + V * math.sin(th) + n * .10, front=('thumb', 'ring', 'little'), over=lambda f: open_fan(c, b, P, at, U, V, R, lean, wide, front=f))
