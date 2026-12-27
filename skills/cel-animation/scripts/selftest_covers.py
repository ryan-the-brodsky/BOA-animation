#!/usr/bin/env python3
"""What covers what is worked out from metres: a hat on a table before the sleeves of whoever sits there, a hand behind a table, a thing that turns in a hand. Some seconds, nothing is drawn by hand."""
if __name__ == "__main__":
    import right_python; right_python.go()
import math
import sys
from pathlib import Path
from types import SimpleNamespace as Any

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
import numpy as np
import skia as sk
from night import film, plan

bad = 0


def ok(what, yes, more=""):
    global bad
    bad += not yes
    print(f"{'  good' if yes else '  BAD '}  {what}" + (f"   {more}" if not yes else ""))


print("A table in a painting from a floor plan")
# the camera stands 4 m before the middle of the room, 1.25 m high, and looks along the second axis
TOLD = dict(size=[3840, 2160], eye=1080, head=230, made=dict(camera=dict(at=[0., -4., 1.25], to=[0., 0., 1.25], distance=4., points_for_a_metre=1000.)),
            tops=dict(table=[[-.6, -.4], [.6, -.4], [.6, .4], [-.6, .4]]), high=dict(table=.75))
at = plan.seen_at(TOLD, [.3, .2], .75)
ok("a spot on the table and its point in the painting are the same place, there and back", np.allclose(plan.metres(TOLD, *at, .75), [.3, .2], atol=.011), plan.metres(TOLD, *at, .75))
ok("a point above the eye is found too", np.allclose(plan.metres(TOLD, *plan.seen_at(TOLD, [.3, .2], 1.9), 1.9), [.3, .2], atol=.011))
near, far = plan.reaches(TOLD, TOLD["tops"]["table"], .2)
ok("the table reaches from 3.6 to 4.4 metres before the camera", abs(near - 3.6) < .01 and abs(far - 4.4) < .01, (near, far))
ok("beside the table there is no table", plan.reaches(TOLD, TOLD["tops"]["table"], .9) is None)

print("A hand over the table, and one behind it")


def sitter(**hand):
    """Somebody who sits half a metre behind the table. hand: metres to the right, nearer to us, over the ground"""
    joints = {f"{long} {j}": v for long in ("left", "right") for j, v in dict(shoulder=[.0, .05, 1.1], elbow=[.0, .2, .8], hand=hand["at"]).items()}
    p = film.Taken.__new__(film.Taken)
    p.whole, p.actor, p.told, p.start = {"room": {"otto": {"0": joints}}}, "otto", {"rows": [0]}, 0
    p.row, p.shot, p.counter, p.counter_name = {"stands": plan.seen_at(TOLD, [0., .8])}, Any(place=Any(told=TOLD)), (0, 3840, 1300), "table"
    return p


ok("a hand that lies on the table is over it", sitter(at=[.1, .6, .78]).high(0, "left"))
ok("a hand before the chest is behind it, however high it is", not sitter(at=[.1, .3, 1.0]).high(0, "left"))
ok("a hand in the lap is not over it", not sitter(at=[.1, .5, .55]).high(0, "left"))
ok("a mirrored take has the hand on the other side", sitter(at=[.1, .6, .78]).in_room(0, "left")[0] > 0 > (lambda p: (p.row.update(mirror=True), p.in_room(0, "left")[0])[1])(sitter(at=[.1, .6, .78])))

print("A thing before an arm")


class Arm:
    """An arm that lies across the picture from (100, 100) over (200, 200) to (300, 200), so many metres away."""
    size = 100.

    def __init__(s, deep, y=200): s.deep, s.y = deep, y
    def there(s, f): return True
    def arms(s, f): return "R"
    def in_room(s, f, which, joint="hand"): return 0., s.deep, .8
    def at_frame(s, name, f, which="right"): return [{"right shoulder": (100, 100), "right elbow": (200, s.y), "grip": (300, s.y)}[name]]


cup = lambda deep: Any(deep=deep, seen=lambda f: True, box=lambda f: sk.Rect.MakeLTRB(240, 180, 270, 215))
ok("a cup nearer to us than the sleeve stands before it", all(film.nearer(cup(2.0), Arm(2.3), 4)))
ok("a cup farther away lies under the sleeve", not any(film.nearer(cup(2.6), Arm(2.3), 4)))
ok("at the same distance the hand is on top: it is just taking the cup", not any(film.nearer(cup(2.28), Arm(2.3), 4)))
ok("nobody knows how far away the thing is: as before", not any(film.nearer(cup(None), Arm(2.3), 4)))
ok("an arm far from it in the picture changes nothing", not any(film.nearer(cup(2.0), Arm(2.3, 900), 4)))
moves = Arm(2.3)
moves.at_frame = lambda name, f, which="right": Arm(2.3, 900 if 3 <= f < 6 else 200).at_frame(name, f)
ok("while the arm is somewhere else the order stays: nothing jumps", film.nearer(cup(2.0), moves, 9) == [True] * 9)

a, b, c, d = (Any(deep=q) for q in (1.8, None, 2.4, 2.1))
ok("things on a table are painted from far to near, whoever was written down first", film.by_distance([a, b, c, d]) == [3, 1, 0, 2], film.by_distance([a, b, c, d]))

print("How it is painted")


def patch(colour, box, alpha=255):
    return lambda c, f, **k: c.drawRect(sk.Rect.MakeLTRB(*box), sk.Paint(Color=sk.ColorSetA(colour, alpha), AntiAlias=True))


def picture(alpha):
    s = sk.Surface(60, 60)
    c = s.getCanvas()
    c.clear(sk.ColorWHITE)
    glass = Any(key=lambda f: (1,), paint=patch(sk.ColorBLUE, (20, 10, 40, 50), alpha), away=1., shot=Any(camera=Any(u=lambda f: 0., moves=False), out=1., other=lambda c, f, q, away, **how: q.paint(c, f, **how)))
    sleeve = Any(key=lambda f: (1,), paint=patch(sk.ColorRED, (0, 24.5, 60, 36.5)), away=1.)
    glass.paint(c, 0)
    sleeve.paint(c, 0)
    film.Nearer(glass, [sleeve], [True], 0.).paint(c, 0)
    return s.makeImageSnapshot().toarray()[..., :3].astype(int), s


im, _ = picture(255)
blue = lambda y, x: tuple(im[y, x][[2, 1, 0]]) if sk.kN32_ColorType == sk.kBGRA_8888_ColorType else tuple(im[y, x])
ok("it lies over the arm where the two cross", blue(30, 30) == (0, 0, 255), blue(30, 30))
ok("beside it the arm is as it was", blue(30, 8) == (255, 0, 0), blue(30, 8))
ok("the edge of the arm does not shine through", max(blue(y, 30)[0] for y in range(22, 40)) < 12, [blue(y, 30) for y in range(22, 27)])
im, _ = picture(120)
ok("glass that no arm crosses is painted once, not twice", abs(int(blue(15, 30)[0]) - 135) < 4, blue(15, 30))

print("A thing turns in the hand that took it a little beside its grip")
t = film.Thing.__new__(film.Thing)
t.path, t.row, t.gap, t.first = [], {"which": "right", "turns": True}, (30., 0.), Any(box=sk.Rect.MakeWH(10, 100))
t.holder, t.shot = film.Taken.__new__(film.Taken), Any(camera=Any(w=0, h=0, k=1., x=0., y=0.))
t._grip, t.taken, t._late = lambda f: ((100., 100.), 90. * f), lambda: 0., lambda f: (30., 0.)
a, b = t.place(0), t.place(1)
ok("the hand stays at the same place of the thing: it has turned with it", math.dist(a[:2], (130, 100)) < .01 and math.dist(b[:2], (100, 130)) < .01, (a, b))

print("ALL GOOD" if not bad else f"{bad} BAD")
sys.exit(bool(bad))
