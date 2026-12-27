#!/usr/bin/env python3
"""Does a hand hold what it holds? (scripts/stage/holds.py, move.py, night/film.py, night/checks.py) Every test has its counter-test: the hand as it was drawn before 26 December 2026 has to fail it. About 20 seconds."""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "stage"), str(HERE)]
import holds
import ink
import move
import pose
import wardrobe
from body import cross, rot, unit

bad = []


def ok(what, good, more=""):
    print(("ok    " if good else "WRONG ") + what + ("" if good else f"   {more}"), flush=True)
    good or bad.append(what)


look = lambda who: {"body": {"who": who}, "skin": "e0a878", "hair": {"style": "short", "colour": "4a3428"}, "top": {"kind": "shirt", "colour": "dfe3e6"}, "bottom": {"kind": "trousers", "colour": "2f3440"}}
outfit, skin = wardrobe.person(look("woman"))
woman, man = outfit.b, wardrobe.person(look("man"))[0].b


# ---- the closed hand
def far(b, x, f):
    """How far thumb and fingers are from the thing (mm), and how deep the deepest skin is in it."""
    G, P, at = f
    h = at["held"]
    T, own = holds.Thing(h["axis"], at["grip"], h["face"], h["wide"], h["deep"]), holds._skin(b, x)
    d = lambda n: 1000 * T.far((own[n] - (b.J[n] - b.J["wrist." + x])) @ G[n].T + P[n]).min()
    tips = [min(d(f"finger{i}-{k}.{x}") for k in (2, 3)) for i in range(1, 6)]
    return tips, min(tips + [1000 * T.far(own["palm"]).min()])


def holds_it(tips, deep): return tips[0] < 12 and sum(t < 12 for t in tips[1:]) >= 2 and deep > -5


worst = []
for b, x, thick in ((woman, "R", .012), (woman, "L", .021), (man, "R", .03), (man, "L", .045), (woman, "R", .06), (man, "R", .077), (woman, "L", "phone"), (man, "R", "knife")):
    f = pose.hand(b, x, hold=thick)
    worst.append((thick, *far(b, x, f)))
ok("from a pen to a glass, thumb and fingers lie against the thing and not in it", all(holds_it(t, d) for _, t, d in worst), [(n, np.round(t, 1).tolist(), round(d, 1)) for n, t, d in worst if not holds_it(t, d)])
f = pose.hand(woman, "R", hold=.021)
G, P = dict(f[0]), dict(f[1])
R = rot(woman.arm["R"]["n"], -50)                              # the thumb stands away from the stick, as in the thumbs up of the first café film
for k in (1, 2, 3):
    n = f"finger1-{k}.R"
    G[n], P[n] = R @ G[n], P["finger1-1.R"] + R @ (P[n] - P["finger1-1.R"])
ok("  and a thumb that stands away is not taken for a grip", not holds_it(*far(woman, "R", (G, P, f[2]))), far(woman, "R", (G, P, f[2])))
a = woman.arm["R"]
h = f[2]["held"]
ok("a stick lies slantwise in the hand, as people hold one: 50 to 65 degrees off from square", 50 < np.degrees(np.arctan2(h["axis"] @ a["g"], h["axis"] @ a["a"])) < 65)
side = lambda i: (lambda v: v - (v @ h["axis"]) * h["axis"])((P0 := f[1][f"finger{i}-3.R"]) * .5 + f[0][f"tip{i}"] * .5 - f[2]["grip"])
ok("the thumb is on the other side of the stick than the middle finger", np.degrees(np.arccos(unit(side(1)) @ unit(side(3)))) > 75, np.degrees(np.arccos(unit(side(1)) @ unit(side(3)))))

# ---- the arm that holds it
stand = lambda **q: {"pose": "stand", "right hand": {"hold": .03, "along": "up", **q}}
p = pose.Person(woman, stand(to=[-.22, -.42, 1.16]))
q, m = holds.held(p)["right"], p.angles["arm.R"]
ok("a pole before the belly: upright, thumb above, elbow below the shoulder, wrist nearly straight", q["axis"][2] > .999 and q["end"] == 1 and p.P["lowerarm01.R"][2] < p.P["upperarm02.R"][2] - .15 and abs(m["bend"]) < 45 and abs(m["side"]) < 25, (q["axis"], q["end"], m))
no = pose.Person(woman, stand(to=[-.22, -.42, 1.16], end=-1))
ok("  and the other way round, thumb below, the elbow would go up", no.P["lowerarm01.R"][2] > p.P["lowerarm01.R"][2] + .08, (no.P["lowerarm01.R"][2], p.P["lowerarm01.R"][2]))
ok("nobody says which way it points: what stands somewhere stands upright", holds.held(pose.Person(woman, {"pose": "stand", "right hand": {"to": [-.22, -.42, 1.16], "hold": .03}}))["right"]["axis"][2] > .999)

two = pose.Person(woman, {"pose": "stand", "left hand": {"to": [.02, -.45, 1.32], "hold": .04}, "right hand": {"to": [-.14, -.40, 1.02], "hold": .04}})
line = [holds.held(two)[n]["axis"] for n in ("left", "right")]
want = unit(np.subtract([.02, -.45, 1.32], [-.14, -.40, 1.02]))
ok("one thing in both hands lies in both of them in the line from one to the other", min(v @ want for v in line) > .999, line)
cups = pose.Person(woman, {"pose": "stand", "left hand": {"to": [.2, -.4, 1.1], "hold": .08}, "right hand": {"to": [-.2, -.4, 1.1], "hold": .08}})
ok("  and a cup in each hand stands upright", min(h["axis"][2] for h in holds.held(cups).values()) > .999)

# ---- on the way from one pose to the next
low, high = {"pose": "stand", "soft": 10, "hips": {"tilt": 14}, "spine": {"bend": 18}, "right hand": {"to": [-.10, -.46, .74], "hold": .03, "along": "up"}}, stand(to=[-.2, -.36, 1.24])
way = lambda: move.Move(woman, {"moves": {0: low, 12: high, 24: stand(to=[-.2, -.36, 1.05])}})
tilt = lambda M: max(np.degrees(np.arccos(np.clip(holds.held(M.at(t))["right"]["axis"][2], -1, 1))) for t in range(0, 25, 2))
M = way()
ends = [k["p"].fingers_of["R"][2]["held"]["end"] for k in M.keys]
ok("an umbrella that is drawn from its stand stays upright all the way", tilt(M) < 3, tilt(M))
ok("  the hand takes it from above, thumb below, and holds it before the chest thumb above", ends[0] == -1 and ends[-1] == 1, ends)
on = [np.linalg.norm(q["at"] - (p.P["wrist.R"] + p.G["wrist.R"] @ p.fingers_of["R"][2]["grip"])) for t in range(0, 25, 2) for p in [M.at(t)] for q in [holds.held(p)["right"]]]
ok("  and it is in the fist on every drawing", max(on) < 1e-6)
old = move.Move.in_hand
move.Move.in_hand = lambda *a: None
ok("  if it simply turned with the hand it would swing round", tilt(way()) > 60, tilt(way()))
move.Move.in_hand = old
steps = lambda M: [float(np.linalg.norm(b - a)) for W in [[M.at(t).P["wrist.R"] for t in range(0, 25, 2)]] for a, b in zip(W, W[1:])]
bare = lambda q: {**q, "right hand": {"to": q["right hand"]["to"], "shape": "relaxed"}}
free = move.Move(woman, {"moves": {0: bare(low), 12: bare(high), 24: bare(stand(to=[-.2, -.36, 1.05]))}})
ok("  and the hand goes as evenly as an empty hand on the same way", max(steps(M)) < max(steps(free)) + .03, (np.round(steps(M), 2), np.round(steps(free), 2)))

# ---- what lies before the thing, and what behind it
st = wardrobe.still(outfit, p, 1)


def seen(az):
    """The drawing from this side, the region before the thing, and which points of it are fingers, palm and thing."""
    t = np.radians(az)
    fwd, right = np.array([-np.sin(t), np.cos(t), 0.]), np.array([np.cos(t), np.sin(t), 0.])
    big = ink.View(q["at"] - fwd * 5, right, (0, 0, 1.), fwd, 4500., 0, 0)
    e = big(np.concatenate([v for n, v in st.items() if n not in ("G", "P")]))[:, :2]
    lo, hi = np.floor(e.min(0)) - 20, np.ceil(e.max(0)) + 20
    W, H = (int(v) for v in hi - lo)
    view = ink.View(q["at"] - fwd * 5, right, (0, 0, 1.), fwd, 4500., -lo[0], -lo[1])
    S = wardrobe.draw(skin, st, view, W, H, 1.).sheet
    r = holds.front(S, q, 1.4)
    import skia as sk
    f = sk.Surface.MakeRasterN32Premul(W, H)
    f.getCanvas().clear(0)
    r is None or f.getCanvas().drawPath(r, sk.Paint(Color=0xffffffff, AntiAlias=False))
    mask = f.makeImageSnapshot().toarray()[..., 3] > 0
    at = lambda X: tuple(int(v) for v in view(np.asarray(X)[None])[0][1::-1])
    return mask, at, view


L, Gh, W0 = p.fingers_of["R"], p.G["wrist.R"], p.P["wrist.R"]
middle = [W0 + Gh @ (L[1][f"finger{i}-2.R"] * .5 + L[1][f"finger{i}-3.R"] * .5) for i in (2, 3, 4)]
palm = W0 + Gh @ L[2]["palm"]
face = Gh @ woman.arm["R"]["n"]                                # where the palm looks
az = float(np.degrees(np.arctan2(face[0], -face[1])))          # from there we look into the palm
into, at, view = seen(az)
from_behind, at2, view2 = seen(az + 180)
on_thing = lambda at: at(q["at"])
ok("seen from the side of the palm: the thing lies before the palm, the fingers before the thing", not into[at(palm)] and sum(into[at(m)] for m in middle) >= 2, (into[at(palm)], [bool(into[at(m)]) for m in middle]))
ok("seen from the back of the hand: the hand lies before the thing", from_behind[at2(q["at"])])
ok("  above and below the fist nothing lies before it", not into[at(q["at"] + [0, 0, .16])] and not into[at(q["at"] - [0, 0, .16])])

# ---- the film: the thing lies in the line of the hand, and what holds nothing is named
import skia as sk
from night import checks, film


class Any:
    def __init__(s, **k): s.__dict__.update(k)


def picture(wide, long=200.):
    """A thing that is drawn upright, wide points wide, with its grip in the middle."""
    import night.drawing as D
    c = D.Canvas()
    c.drawRect(sk.Rect.MakeXYWH(-wide / 2, -long, wide, long), sk.Paint(Color=0xff884422))
    return c


def thing(shape="hold", wide=36., way=((0, 10), (0, -10)), turns=None, thick=.36, up=1., palm=None, foot=-100.):
    ops = picture(wide).ops
    t = film.Thing.__new__(film.Thing)
    box = sk.Rect.MakeXYWH(-wide / 2, -200, wide, 200)
    hand = {"grasp": {"right": shape} if shape else {}, "face": {"turn": -60.}, "held": {"right": {"line": [list(q) for q in way], "thick": thick * 100, "mm": 30, "up": up}} if shape == "hold" else {"right": {"tips": [0., 0.], "way": palm}} if palm else {}}
    who = film.Taken.__new__(film.Taken)
    who.__dict__.update(who="ben", told={"drawings": [hand], "rows": [0], "head": 100., "look": {}}, whole={"holds": 1}, start=0, size=100., row={"take": "ben-walks"}, there=lambda f: True, life=None)
    who.spots = lambda f: hand
    who.at_frame = lambda name, f, which="right", held=False: [tuple(q) for q in way] if name == "line" and shape == "hold" else [(0., 0.)] if name == "line" else [(0., 0.)] if name != "line" else None
    t.__dict__.update(name="pole", row={"which": "right", "from": 0, **({"turns": turns} if turns is not None else {})}, path=[], holder=who, before=None, gap=(0., 0.), unit=1., foot=np.array([0., foot]), first=Any(box=box, ops=ops, places={}), shot=Any(camera=Any(k=1., w=0, h=0, x=0, y=0, spot=lambda x, y: (x, y)), place=Any(head=100.), n=30))
    t.drawing = lambda f: t.first
    t.line = t._drawn_way(0) if shape == "hold" else None
    return t


s = Any(n=30, camera=Any(k=1.), place=Any(head=100.))
leaning = thing(way=((-10, 10), (10, -10)))
ok("a stick lies in the line of the hand: a hand that leans by 45 degrees leans the stick", abs(leaning.place(0)[2] - 45) < 1, leaning.place(0))
ok("  a bag says \"turns\": false and hangs", thing(way=((-10, 0), (10, 0)), turns=False).place(0)[2] == 0)
ok("a hand that is closed round what is drawn there is left alone", checks.grasps(s, thing()) == [], checks.grasps(s, thing()))
said = lambda t: " ".join(w for _, w in checks.grasps(s, t))
ok("  an open hand is named", "sticks to it" in said(thing(shape="relaxed")), said(thing(shape="relaxed")))
ok("  a hand that is closed round a pencil and holds a bucket is named", "go into it" in said(thing(wide=110.)), said(thing(wide=110.)))
ok("  two fingers hold a letter: nothing is said", said(thing(shape="pinch")) == "")
ok("a fist is no grip: the pole goes through it", "goes through it" in said(thing(shape="fist")) and '"hold": 0.08' in said(thing(shape="fist")), said(thing(shape="fist")))
ok("a hand that swings along in a walk holds nothing, and the walk is told its word", '"holds": {"right": 0.08' in said(thing(shape=None)), said(thing(shape=None)))
ok("a pole stands upright in a fist that hangs down: no hand can do that", "away from upright" in said(thing(turns=False, up=-.6)), said(thing(turns=False, up=-.6)))
ok("  in a fist that leans a little it can", said(thing(turns=False, up=.7)) == "", said(thing(turns=False, up=.7)))
ok("  and one that turns with the hand may point anywhere", "upright" not in said(thing(up=-.6)))
ok("a letter goes up from the fingertips, and the palm looks to the side: the missing word is named", '"along": "up"' in said(thing(shape="pinch", palm=[1., 0.], foot=0.)), said(thing(shape="pinch", palm=[1., 0.], foot=0.)))
ok("  the palm looks up as well: thumb and finger lie on it", said(thing(shape="pinch", palm=[.2, -.9], foot=0.)) == "", said(thing(shape="pinch", palm=[.2, -.9], foot=0.)))
ok("a direction in the picture in the words of a chart", [checks.told_way(np.array(g), {"face": {"turn": q}}, w) for g, q, w in (((0, -1), 0, "left"), ((1, 0), -70, "left"), ((1, 0), 70, "left"), ((1, 0), 5, "left"), ((1, 0), 5, "right"))] == ["up", "back", "forward", "out", "in"])
opened = film.StillRound.__new__(film.StillRound)
opened.__dict__.update(when={5}, side="left", person=Any(there=lambda f: True, key=lambda f: 1, now=lambda f: 1 / 0))


def paints(f):
    try:
        opened.paint(None, f)
    except ZeroDivisionError:                                  # it wanted to draw the hand
        return True
    return False


ok("two hands on one thing: the fingers of the one who gives lie before it while they are closed, and not a picture longer", paints(5) and not paints(6) and not paints(4))
t = thing(way=((-10, 10), (10, -10)))                          # a pole that leans by 45 degrees, its middle at 0, 0
ok("how far a hand is from a thing, however it is turned", t.off(0, 60, -60) == 0 and 35 < t.off(0, 40, 40) < 42, (t.off(0, 60, -60), t.off(0, 40, 40)))
hat = {"to": [.17, -.47, 1.36], "shape": "pinch"}
looks = lambda **more: holds.pinched(pose.Person(woman, {"pose": "sit", "on": .45, "left hand": {**hat, **more}}))["left"]["way"]
ok("\"along\" turns a pinching hand to where the thing goes: the brim of a hat, back to the head", looks(along="back")[1] > .6, looks(along="back"))
ok("  without the word it looks somewhere else", looks()[1] < .5, looks())

# ---- "exact": a hand that holds a sleeve from outside stays there
import limits
hers = {"pose": "stand", "at": (.25, .02), "face": -58, "spine": dict(bend=7, twist=9), "hips": dict(shift=(0, .05)), "left hand": dict(to=(-.06, -.0805, 1.118), hold=.072, slant="square", palm=(-.08, .985, -.15), fingers=(-.93, -.10, -.35), elbow="down out")}
turned_ = lambda p: float(np.degrees(np.arccos(np.clip((p.G["wrist.L"] @ p.b.arm["L"]["n"]) @ unit((-.08, .985, -.15)), -1, 1))))
told = lambda **more: pose.Person(woman, {**hers, "left hand": {**hers["left hand"], **more}})
ok("\"exact\": palm and fingers of a holding hand stay as they are told", turned_(told(exact="yes")) < 8, f"{turned_(told(exact='yes')):.0f} degrees off")
ok("  without the word it goes round the arm it holds", turned_(told()) > 30, f"{turned_(told()):.0f} degrees off")
no = {**hers, "left hand": {**hers["left hand"], "exact": "yes", "palm": (.08, -.985, .15)}}
wrong = limits.broken(pose.Person(woman, no))
ok("  what a wrist cannot do is refused, with the degrees that are missing", any("too far (a person can" in q[5] for q in wrong), [q[5] for q in wrong])
ok("  and nobody turns the hand secretly until it works", limits.nearest(lambda s: pose.Person(woman, s), no)[2].s["hand.L"]["palm"] == (.08, -.985, .15), limits.nearest(lambda s: pose.Person(woman, s), no)[0])

print("ALL GOOD" if not bad else f"WRONG: {len(bad)}: " + "; ".join(bad))
sys.exit(bool(bad))
