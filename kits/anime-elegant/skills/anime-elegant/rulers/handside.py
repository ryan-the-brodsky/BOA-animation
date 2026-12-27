"""handside.py: does every hand that is drawn show the side which the posed arm really turns to us? Once a hand was drawn from the palm on an arm that shows the back of the hand; it looked wrong to every judge, and nobody could say why.

  handside.py FILE.py [NAME ...] [--json OUT] [-v]     every hand of these pictures that is drawn from a sheet of hands (what FILE.py has to hold: look.py). Ends with 1 if one is refused
  handside.py proof                                    it must refuse five spoilt hands and accept the right ones

Three questions, each asked of the bones of the stage: palm or back? thumb on the right side? does the hand point where the posed hand points? Each only where the bones answer clearly; a hand on its edge or pointing at us is left out.
What it cannot see: hands drawn from their own joints (inked.py, grown.py; they cannot be on the wrong side), whether the fingers hold the thing (look), whether a gesture makes sense."""
import math
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE, os.path.join(os.path.dirname(HERE), 'kit')) if p not in sys.path]; sys.dont_write_bytecode = True
if __name__ == '__main__': import where; where.python()
import numpy as np
import handwork as HW, grasp as GR
SIDE, CLEAR, AWAY = .35, .40, 50.                                                                     # palm towards the eye from here on (cosine); how square the thumb must stand to the fingers in the picture; degrees
SEEN, WATCHED, _deep = None, False, [0]                                                                               # a list while somebody asks
FREE = ('edge', 'dish')                                                                               # drawn from the edge, or carried level: palm and thumb say nothing there


def numbers(b, side):
    """What the bones say. see: the palm looks at us (+1) or away (-1). thumb: + it lies to the right of the upright hand; clear: how sure that is. point: where the fingers point in the picture, 0 up, 90 right; along: how much they point at us."""
    h = b.d['hands'][side + ' hand']; W, g, n, a = (np.array(h[k], float) for k in ('wrist', 'fingers', 'palm', 'thumb_side')); v = np.asarray(b.c['at'], float) - W; v /= np.linalg.norm(v)
    f, t = (np.asarray(b.at(W + .1 * q), float) - np.asarray(b.at(W), float) for q in (g, a)); x = float(f[0] * t[1] - f[1] * t[0])
    return dict(see=float(n @ v), thumb=x, clear=abs(x) / max(1e-6, float(np.hypot(*f) * np.hypot(*t))) * min(1., 2 * math.sqrt(max(0., 1 - float(a @ v) ** 2))), point=math.degrees(math.atan2(f[0], -f[1])), along=abs(float(g @ v)))


def faults(q, back, flip, turn, free=False):
    """q: numbers(); back, flip, turn: how the hand is drawn. -> [(words, kind)]"""
    out = []; away = abs((turn - q['point'] + 180) % 360 - 180)
    if not free and abs(q['see']) > SIDE and bool(back) != (q['see'] < 0): out.append((f'drawn from {"behind" if back else "the palm"}, but the arm shows the {"palm" if q["see"] > 0 else "back"} of the hand ({q["see"]:+.2f})', 'side'))
    elif not free and q['clear'] > CLEAR and q['along'] < .80 and bool(flip) != (q['thumb'] > 0): out.append((f'the thumb is drawn on the {"right" if flip else "left"} of the upright hand, the bones have it on the other side', 'thumb'))
    if not free and q['along'] < .80 and away > AWAY: out.append((f'points {away:.0f} degrees away from the posed hand', 'way'))
    return out


def _who():
    """The body and the side for which somebody up there is drawing."""
    f, b, side = sys._getframe(2), None, None
    for _ in range(14):
        if f is None: break
        v = f.f_locals; x = v.get('b'); b = x if b is None and hasattr(x, 'J3') else b; s = v.get('side'); side = s if side is None and s in ('left', 'right') else side
        if b is not None and side: break
        f = f.f_back
    return b, side


def _spy(draw, mine):
    def spied(c, P, pose='offer', at=(0, 0), size=1., turn=0., flip=False, limb=None, *a, **k):
        if SEEN is not None and not _deep[0] and limb is not None:
            b, side = _who()
            if b is not None and side: D = {} if mine else HW.POSES.get(pose) or HW.BLOCKS.get(pose) or {}; SEEN.append(dict(b=b, side=side, pose=('grasp ' if mine else '') + pose, back=bool(k.get('back')) if mine else bool(D.get('back')), flip=bool(flip), turn=float(turn), free=pose in FREE))
        _deep[0] += 1
        try: return draw(c, P, pose, at, size, turn, flip, limb, *a, **k)
        finally: _deep[0] -= 1
    return spied


def watch():
    """From now on every hand is noted, also where another file took the function over by name."""
    global WATCHED
    if WATCHED: return
    WATCHED = True
    pairs = [(HW.draw, _spy(HW.draw, False)), (GR.draw, _spy(GR.draw, True))]
    for m in list(sys.modules.values()):
        if getattr(m, '__file__', None):
            for n, f in list(vars(m).items()):
                for old, new in pairs:
                    if f is old: setattr(m, n, new)


def proof():
    """A right hand held up before us, on bones made up for this: what is drawn as the bones say must pass, everything else must be refused."""
    class B:
        c = dict(at=(0, -3, 1.5))
        def __init__(s, palm, fingers, thumb): s.d = dict(hands={'right hand': dict(wrist=(0, 0, 1.5), palm=palm, fingers=fingers, thumb_side=thumb)})
        def at(s, X): return np.array([X[0] * 100, -X[2] * 100])
    palm, back, us, edge = B((0, -1, 0), (0, 0, 1), (1, 0, 0)), B((0, 1, 0), (0, 0, 1), (-1, 0, 0)), B((0, 0, -1), (0, -1, 0), (-1, 0, 0)), B((1, 0, 0), (0, 0, 1), (0, 1, 0)); ok = True
    for name, b, how, right in (('palm, drawn from the palm', palm, (False, True, 0), True), ('back, drawn from behind', back, (True, False, 0), True), ('points at us: nothing can be said', us, (True, True, 70), True), ('on its edge: nothing can be said', edge, (False, False, 5), True),
                                ('back, drawn from the palm (204, 307 before)', back, (False, False, 0), False), ('palm, drawn from behind', palm, (True, True, 0), False), ('thumb on the wrong side', palm, (False, False, 0), False), ('the same from behind', back, (True, True, 0), False), ('points elsewhere', palm, (False, True, 75), False)):
        f = faults(numbers(b, 'right'), *how); good = (not f) == right; ok &= good; print('  ' + ('' if good else 'WRONG ') + name + ':', '; '.join(w for w, _ in f) or 'passes')
    print('PROOF OK' if ok else 'PROOF FAILED'); return 0 if ok else 1


if __name__ == '__main__': import look; sys.exit(look.one(('hands',), proof, __doc__))
