"""Does a body move like a body or like a piece of card? Follows marks on head, shoulders, chest and hips from drawing to drawing.

    python marks.py read rises                what everybody in a shot does. Also: a file such as demo.py, or all
    python marks.py table marks.csv           people from any other engine, see below
    python marks.py test                      movements whose answer is known

For each person: way    how far the marks travel in all, in lengths of the trunk with the head
                 bends  how much of it one shift and one zoom do not explain. A lift has 0 per cent, somebody who gets up from a chair about 50. Who walks has 2: there the legs tell
                 still  the longest time in which nothing of head and trunk moves
CARD is a stretch in which somebody travels without bending and without a step, sideways, up, down or towards us. gate.py calls that a fault.
If something carries them (a lift, a train), say so in the shot: @shot(…, carried="the lift"). For anything else only the client grants the exception.

A TABLE FROM YOUR OWN ENGINE. One line for each mark in each drawing, at the place where your program draws the body, camera taken out:
    frame, owner, mark, x, y, step
    120,   anna,  chin, 700, 280, 0
At least five marks for each person, the same ones in every drawing: forehead, chin, both shoulders, breastbone, both hips. step (optional): 1 while a foot is in the air.

WHAT IT CANNOT SEE. A body that tips over like a board (that is a turn, and turns count as bending). Arms, legs, faces. A walk with sliding feet: gate.py looks at those."""
import csv
import math
import sys
import numpy as np

FAR, CARD, WINDOWS = .06, .10, (12, 36)                       # travels at least this part of its own size, bends less than this part of the way, within so many frames


def rest(p, q):
    """How far the marks have gone from p to q, and how much of it is left when the best shift and zoom are taken away."""
    a, b = p - p.mean(0), q - q.mean(0)
    k = (a * b).sum() / max((a * a).sum(), 1e-9)
    return np.linalg.norm(q - p, axis=1).mean(), np.linalg.norm(b - k * a, axis=1).mean()


def size(p):
    return math.dist(p.min(0), p.max(0))


def people(rows):
    """{(name, number): {frame: (marks, is a foot in the air?)}} from (frame, name, id, marks, step). Several people with one name are told apart by the order in which they are drawn."""
    out, nth = {}, {}
    for f, name, i, marks, step in rows:
        n = nth.setdefault((f, name), [])
        if i not in n:
            n.append(i)
        out.setdefault((name, n.index(i)), {})[f] = np.array(marks, float), bool(step)
    return out


def cards(seen):
    """Stretches in which one person travels like a piece of card: (first, last, how far, which way)."""
    bad = set()
    for f, (p, _) in seen.items():
        for w in WINDOWS:
            q = seen.get(f + w)
            if q is None or any(g not in seen or seen[g][1] or len(seen[g][0]) != len(p) for g in range(f - 6, f + w + 7) if min(seen) <= g <= max(seen)):
                continue
            far, left = rest(p, q[0])
            if far > FAR * size(p) and left < CARD * far and all(rest(p, seen[g][0])[1] < CARD * far for g in range(f + 1, f + w)):      # nor on the way: who leans and comes up again has bent
                bad.update(range(f, f + w + 1))
    out = []
    for f in sorted(bad):
        if out and f == out[-1][1] + 1:
            out[-1][1] = f
        else:
            out.append([f, f])
    still = lambda a, b: np.abs(seen[a][0] - seen[b][0]).max() < .5
    for r in out:                                             # the held drawings before and after do not belong to it
        while r[0] < r[1] and still(r[0], r[0] + 1):
            r[0] += 1
        while r[1] > r[0] and still(r[1], r[1] - 1):
            r[1] -= 1
    return [(a, b, *_way(seen[a][0], seen[b][0])) for a, b in out if a < b]


def _way(p, q):
    d, zoom = q.mean(0) - p.mean(0), size(q) / size(p)
    if abs(zoom - 1) * size(p) / 2 > math.hypot(*d):
        return abs(zoom - 1) * size(p) / 2, "towards us" if zoom > 1 else "away from us"
    return math.hypot(*d), ("to the right" if d[0] > 0 else "to the left") if abs(d[0]) > abs(d[1]) else "down" if d[1] > 0 else "up"


def text(who, r):
    return f"frames {r[0]}-{r[1]}: {who}: goes {r[2]:.0f} units {r[3]} as one stiff piece, like on a lift. A person leans, pushes, bends or takes a step"


def summary(seen):
    way = left = 0.
    long = run = 0
    f = sorted(seen)
    for a, b in zip(f, f[1:]):
        if len(seen[a][0]) != len(seen[b][0]):
            continue
        d, e = rest(seen[a][0], seen[b][0])
        way, left = way + d / size(seen[a][0]), left + e / size(seen[a][0])
        run = 0 if np.abs(seen[a][0] - seen[b][0]).max() > .5 else run + b - a
        long = max(long, run)
    return way, min(1., left / way) if way > .01 else 0., long


def report(shot, rows, fps=24, carried=""):
    """Print every person of one shot. Returns the number of stretches like card."""
    n = 0
    for (name, i), seen in people(rows).items():
        who, (way, bends, long) = name + (f" {i + 1}" if i else ""), summary(seen)
        print(f"{shot:12s} {who:10s} way {way:5.2f}   bends {bends:4.0%}   still {long / fps:4.1f} s")
        for r in cards(seen):
            print(f"   {'meant' if carried else 'CARD '} {text(who, r)}" + (f" ({carried})" if carried else ""))
            n += not carried
    return n


def of(row, f, step=False):
    """The line for one body from the list in limbs.py."""
    return f, row["owner"], row["id"], row["marks"], step


def steps(rows):
    """Who has a foot in the air in this drawing?"""
    return {r["id"] for r in rows if r["kind"] == "leg" and not r["on"]}


def read(what):
    import film
    import limbs
    import pen
    film.load()
    shots = film.order() if what == "all" else [s for s in film.SHOTS.values() if s.file == what] if what.endswith(".py") else [film.find(what)]
    n = 0
    for s in shots:
        rows = []
        for f in range(s.n):
            c = film.sk.PictureRecorder().beginRecording(film.sk.Rect(pen.W, pen.H))
            limbs.LOG.clear()
            pen.SCALE[0], limbs.AFTER[0], pen.CAMERA[:] = .05, None, [c.getTotalMatrix()]
            s.fn(c, f)
            up = steps(limbs.LOG)
            rows += [of(r, f, r["id"] in up) for r in limbs.LOG if r["kind"] == "body"]
        n += report(s.name, rows, carried=s.carried)
    return n


def table(path):
    """Rows for people() from a CSV file."""
    with open(path, newline="", encoding="utf-8-sig") as h:
        lines = list(csv.DictReader(h, skipinitialspace=True))
    if not lines or not {"frame", "owner", "mark", "x", "y"} <= {(k or "").strip() for k in lines[0]}:
        raise SystemExit(f"{path}: the first line must be  frame,owner,mark,x,y  (and step if you know it)")
    got = {}
    for i, q in enumerate(lines, 2):
        try:
            q = {(k or "").strip(): v for k, v in q.items()}
            m = got.setdefault((int(float(q["frame"])), q["owner"].strip()), [{}, False])
            m[0][q["mark"].strip()] = float(q["x"]), float(q["y"])
            m[1] |= (q.get("step") or "0").strip() not in ("0", "")
        except (ValueError, AttributeError, TypeError):
            raise SystemExit(f"{path}, line {i}: frame, x and y must be numbers")
    out, last = [], {}
    for (f, who), (m, step) in sorted(got.items()):
        if len(m) < 5:
            raise SystemExit(f"{path}: {who} has only {len(m)} marks in frame {f}, at least 5 are needed")
        for g in range(last.get(who, (f,))[0] + 1, f) if f - last.get(who, (f,))[0] <= 4 else ():      # a table on twos: the drawing between is the one before
            out.append((g, *last[who][1:]))
        last[who] = f, who, 0, [m[k] for k in sorted(m)], step
        out.append(last[who])
    return out


def test(loud=True):
    """A lift, a slide on twos, a step towards us, all like card; and four that are not."""
    body = np.array([(0, -250), (0, -100), (-120, 60), (120, 60), (0, 190), (-60, 420), (60, 420)], float)
    t = lambda f: 0.5 - 0.5 * math.cos(math.pi * min(1, f // 2 * 2 / 24))

    def lean(q, deg):
        a, h = math.radians(deg), np.array((0, 420.))
        return (q - h) @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]]) + h
    known = {"a lift": (1, lambda f: body - (0, 300 * t(f))), "a slide with a nod": (1, lambda f: body + (260 * t(f), 0) + np.outer(np.arange(7) < 2, (4 * t(f), 0))), "a cut-out that is zoomed": (1, lambda f: body * (1 + .3 * t(f))),
             "one jump": (1, lambda f: body - (0, 90 * (f > 10))), "leans, then gets up": (0, lambda f: lean(body, 35 * math.sin(math.pi * t(f))) - (0, 300 * t(f))), "stands": (0, lambda f: body), "only the head turns": (0, lambda f: body + np.outer(np.arange(7) < 2, (60 * t(f), 0))),
             "walks": (0, lambda f: body + (20 * f, 0))}
    out = []
    for name, (want, fn) in known.items():
        got = cards(people([(f, "x", 0, fn(f), name == "walks" and f % 12 > 3) for f in range(40)])[("x", 0)])
        if loud:
            print(f"  {'ok  ' if bool(got) == bool(want) else 'BAD '} {name}: {'like card, ' + str(got[0][:2]) if got else 'not like card'}")
        if bool(got) != bool(want):
            out.append(f"marks: {name}: {got}")
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["test"]:
        raise SystemExit(int(bool(test())))
    if len(a) != 2 or a[0] not in ("read", "table"):
        raise SystemExit(__doc__)
    n = read(a[1]) if a[0] == "read" else report("", table(a[1]))
    print(f"{n} stretch{'es' if n != 1 else ''} like card" if n else "nobody travels like card. It does not see everything: python marks.py says what")
    raise SystemExit(int(n > 0))
