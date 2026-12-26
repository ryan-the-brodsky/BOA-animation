"""The mistakes that cost most when they are found in the finished film. Each is looked for in the table and in small pictures, before anything is printed.

A warning is a question, not an order. Did you mean it so? Then write it into the shot, with the reason: "meant": {"still": "the silence is the joke"}.
Here "still" is the kind of the warning. It stands in square brackets in every warning."""
import math
import re

import numpy as np
import skia as sk

import heat                                                    # of scripts/, as night.py has set the path
from .effects import AREA
from . import by, gate, sound, takes
from .film import Alive, Front, Fx, Layer, Person, Taken, Thing, screens

SMALL = .25                                                    # the pictures for looking are 480 points wide
KINDS = dict(
    head="a head is cut by the frame so that only part of a face is left",
    chin="the chin is cut in a close-up. Hair may be cut, a chin may not",
    room="the hair touches the upper edge of the picture, or a whole person has no air over the head",
    scale="a thing or a person has another size than the place says, or than before the cut",
    covered="something that stands nearer lies over a face",
    arms="a wide thing is held before the chest and the arms lie over it, as if they grew out of its middle",
    join="two takes of one person meet in a shot, and the body jumps",
    grows="a single thing behind somebody touches the head, as if it grew out of it",
    hovers="a thing hangs in the air: nothing under it, no hand on it",
    gone="somebody or something was there in the shot before and is missing, though the picture shows the spot",
    jumps="somebody or something is at another spot than in the shot before",
    still="nothing new happens in a picture for more than four seconds (less or more by the heat of the scene)",
    hand="a hand lies at one place of the own body for longer than two seconds in a scene that is not quiet",
    mouth="somebody speaks for long and only the mouth moves",
    quick="a shot of less than two seconds, or a scene that is cut too fast",
    same="a cut to nearly the same picture: it looks like a mistake",
    unfinished="a movement is cut off before it has come to rest",
    posture="somebody sits, stands or lies in another way than at the end of the shot before",
    horizon="a take is seen from another height than the place: feet and floor do not fit",
    rough="a take is only the rough test, not the real drawings",
    ends="a figure ends inside the picture",
    edge="the painting ends inside the picture",
    empty="nothing is to be seen",
    late="something is ordered for a frame that the shot does not have",
    missing="a drawing, a place, a thing, a sound or a clip is not there: a stand-in is used",
    stops="this drawing cannot do what is ordered (turn its head, speak, blink): the print would stop here",
    approved="nobody has said yes to a drawing",
    unheard="one sees a step, a hand, a chair, a thing that lands, and hears nothing (only night.py hear asks this)",
    living="only the arm moves, or the body turns round again and again, beside recordings of real people (only living.py and its gate ask this)",
)


HAIR = .60                 # from the middle of the head to the top of the hair, in heads. Measured on five heads of the example film: .56 to .68
AIR, TOUCH = .055, .03     # share of the picture height: least air over a whole person; nearer to the edge than this (on either side) the hair seems to stick to it. A rule of the trade, the numbers are ours
STEP, SOME = 6, .10        # pictures from one look at a face to the next; so much of it has to be covered between the first, the middle and the last picture before it counts. A guess: a finger at the chin is .04, a sheet before the mouth .25
FRONT = .22                # metres before the body: from here on a hand lies on a table or in the air, not at the hip. Measured: hands on a table .36 to .39, hands that hang beside the hip .02 to .11
MOVED = .25                # metres. A hand that lies this far from where the last shot left it has jumped. A guess: the width of a hand and a half more than the stage's own error


# what costs most in the finished film stands first
WEIGHT = ("stops", "missing", "jumps", "join", "gone", "posture", "hovers", "head", "chin", "room", "ends", "empty", "edge", "covered", "arms", "scale", "grows", "same", "horizon", "still", "hand", "mouth", "quick", "unfinished", "late", "rough", "approved", "unheard", "living")


def sorted_out(found, first=5):
    """Twenty equal lines hide the one that matters. -> (at most five to look at first: the rare ones before the common ones, the heavy before the light; the rest by kind)."""
    kinds = {k: [q for q in found if q.kind == k] for k in dict.fromkeys(q.kind for q in found)}
    rank = lambda k: WEIGHT.index(k) if k in WEIGHT else 99
    rare = sorted((k for k, v in kinds.items() if len(v) <= 2 or len(found) <= first), key=rank)
    top = [q for k in rare for q in kinds[k]][:first]
    rest = {k: [q for q in kinds[k] if q not in top] for k in sorted(kinds, key=rank)}
    return top, {k: v for k, v in rest.items() if v}


class Finding:
    def __init__(self, shot, frame, kind, text, sure=True):
        self.shot, self.frame, self.kind, self.text, self.sure = shot, int(frame), kind, text, sure

    def __str__(self):
        return f"shot {self.shot}, picture {self.frame} [{self.kind}]: {self.text}"


def deaf(p, d, reading, face, f):
    """What a face is told to do and the drawing has no part for. Nobody asks for the mouth of somebody seen from behind."""
    parts = {o.part for o in d.ops} & {"face", "eye", "iris", "lid", "brow", "mouth", "hair"}
    told = {k for row in [p.row.get("face", {})] + [c[1] for c in p.row.get("changes", [])] if isinstance(row, dict) for k in row}
    out = set()
    if (face["turn"] or face["nod"]) and not parts:
        out.add("turn the head")
    if any(face["look"]) and not reading.irises and (reading.eyes or "look" in told or not parts):
        out.add("look somewhere else")
    if face["lids"] > 0 and "lids" in told and not reading.eyes:
        out.add("lower the lids")
    if np.any(face["near"]) and not reading.brows and (reading.eyes or "brow" in told):
        out.add("move the brows")
    if not reading.mouth and (reading.eyes or not parts or {"mouth", "smile"} & told) and (face["mouth"]["up"] + face["mouth"]["low"] > .7 or face["smile"]):
        out.add("speak or smile")
    return out


def moments(shot):
    """The frames worth looking at: the first, the last, the middle, and just after each change."""
    f = {0, shot.n // 2, shot.n - 1} | ({shot.n // 4, shot.n * 3 // 4} if shot.camera.moves else set())
    for q in shot.things:
        f |= {int(k[0]) for k in q.path if 0 <= k[0] < shot.n}
    return sorted(f)


def moved(shot, away, box, f):
    return shot.camera.matrix(away, shot.camera.u(f)).mapRect(box)


def head_of(shot, p, f):
    """Middle and height of a head on a frame, with the turn of the camera."""
    m = shot.camera.matrix(p.away, shot.camera.u(f))
    x, y = p.head_now(f) if isinstance(p, Taken) else (p.x, p.y)
    q = m.mapXY(float(x), float(y))
    return q.x(), q.y(), p.size * m.getScaleX() * (by.big(p.told) if isinstance(p, Taken) else 1.)


def _top(path):
    """The highest point of a line written as text: its corners, and the middle of each bend."""
    out = []
    for v, nums in re.findall(r"([MLQC])([^MLQCZ]*)", path):
        y = [float(q) for q in nums.split()[1::2]]
        out += {"C": lambda: [y[2], .125 * (out[-1] + 3 * y[0] + 3 * y[1] + y[2])], "Q": lambda: [y[1], .25 * (out[-1] + 2 * y[0] + y[1])]}.get(v, lambda: y)()[::-1]
    return min(out, default=math.inf)


def reach(p, f):
    """How far the hair goes up over the middle of the head, and the chin down, in heads: measured in the finished drawing that lies on this picture."""
    if not isinstance(p, Taken):
        return HAIR, .48
    d = p.told["drawings"][i := p.number(f)]
    if "rig" in d:                                             # drawn by a file of the film: its own points say where crown and chin are, and its hair is not known
        return .62, .5
    if "_reach" not in d:
        tops = [_top(d["paths"][o[3]]) for o in d.get("ops", ()) if o[0] in ("hair", "hat", "cap", "face") and o[1] == "fill" and isinstance(o[3], int)]
        middle, chin = takes.middle(p.told, i)[1], d["face"]["points"]["chin"][1]
        d["_reach"] = max(.3, (middle - min(tops)) / p.told["head"]) if tops else HAIR, max(.3, (chin - middle) / p.told["head"])
    return d["_reach"]


JOIN = .14, .06            # heads the head may jump where two takes meet (or half as much again as in the steps beside it); share by which its size or the shoulders may differ. Ours


def joins(s):
    """Where one take of a person hands over to the next in the same shot: is it the same body at the same place? (picture, words)."""
    out = []

    def body(p, f):
        d, k, side = p.told["drawings"][p.number(f)], p.size / p.told["head"], -1 if p.row.get("mirror") else 1
        o, at = takes.middle(p.told, 0), {"head": takes.middle(p.told, p.number(f)), **{q: np.array(d["joints"][q]) for q in ("left shoulder", "right shoulder", "hips middle") if q in d["joints"]}, **{f"{w} hand": np.array(d["grip"][w]) for w in ("left", "right") if w in d["grip"]}}
        q = d["face"]["points"]
        return {n: np.array([p.x + side * (v[0] - o[0]) * k, p.y + (v[1] - o[1]) * k]) / p.size for n, v in at.items()}, float(np.hypot(*np.subtract(q["crown"], q["chin"]))) * k / p.size, p.size
    rows = [p for p in s.persons if isinstance(p, Taken)]
    for a in rows:
        f = int(a.row.get("leaves", s.n))
        b = next((q for q in rows if q.who == a.who and q is not a and abs(int(q.row.get("enters", 0)) - f) <= 1 and f < s.n), None)
        if b is None or not a.there(f - 1) or not b.there(int(b.row.get("enters", 0))):
            continue
        g = int(b.row.get("enters", 0))
        (u, big, size), (v, large, size2) = body(a, f - 1), body(b, g)
        beside = lambda n: max(float(np.hypot(*(body(a, f - 1)[0][n] - body(a, max(0, f - 3))[0][n]))), float(np.hypot(*(body(b, g)[0][n] - body(b, min(s.n - 1, g + 2))[0][n]))))
        far = {n: float(np.hypot(*(v[n] * size2 / size - u[n]))) for n in u if n in v}
        way = lambda n: (u[n] - body(a, max(0, f - 3))[0][n], body(b, min(s.n - 1, g + 2))[0][n] - v[n])       # how it goes before the join, and after it

        def back(n):
            """As far as one step beside it, but the wrong way: somebody runs to the left and lands to the right of where they were."""
            return "hand" not in n and far[n] > JOIN[0] and all(np.hypot(*q) > JOIN[0] / 2 and (v[n] * size2 / size - u[n]) @ q < -.7 * far[n] * np.hypot(*q) for q in way(n))
        bad = {n: q for n, q in far.items() if q > max(JOIN[0] * (2 if "hand" in n else 1), 1.5 * beside(n)) or back(n)}
        wide = lambda q: float(np.hypot(*(q["left shoulder"] - q["right shoulder"]))) if "left shoulder" in q and "right shoulder" in q else 0.
        if bad:
            foot = (u["hips middle"] - v["hips middle"] * size2 / size) * size / s.camera.k if "hips middle" in u and "hips middle" in v else np.zeros(2)
            alike = all(np.hypot(*((v[n] * size2 / size - u[n]) - (v["hips middle"] * size2 / size - u["hips middle"]))) < JOIN[0] for n in bad) if "hips middle" in u and "hips middle" in v else False
            if "hips middle" in bad and back("hips middle"):   # the next drawing belongs one step farther on
                foot = foot + way("hips middle")[0] * size / s.camera.k
            stands = b.row.get("stands")
            out.append((g, f"{a.who}: from {a.row['take']} to {b.row['take']} " + ", ".join(f"the {n} jumps {q:.2f} heads{' back, against its own way' if back(n) else ''}" for n, q in sorted(bad.items(), key=lambda q: -q[1])[:3]) + (f". The whole person stands elsewhere: \"stands\": [{stands[0] + foot[0]:.0f}, {stands[1] + foot[1]:.0f}] for {b.row['take']}" if alike and stands else
                        f". Write \"begins\": \"{a.row['take']}\" into the chart {b.row['take']}: then its first drawing is the body as it was")))
        elif abs(large / big - 1) > JOIN[1] or abs(size2 / size - 1) > JOIN[1] or max(wide(u), .5) and abs(wide(v) * size2 / size - wide(u)) > 2 * JOIN[1] * max(1., wide(u)):
            out.append((g, f"{a.who}: from {a.row['take']} to {b.row['take']} head or shoulders change their size: head {size2 * large / size / big:.2f} times, shoulders {wide(u):.2f} to {wide(v) * size2 / size:.2f} heads. The same \"seen\" in both charts, the same \"away\" in both rows"))
    return out


def cut_heads(s):
    """Heads that the frame cuts for a third of a second or longer: (first picture, last, kind, words). Every second picture is asked, on the drawings that are really there."""
    w, h, out = s.film.w, s.film.h, []
    for p in s.persons:
        rows = []
        for f in range(0, s.n, 2):
            if not p.there(f):
                continue
            x, y, k = head_of(s, p, f)
            up, down = reach(p, f)
            top, low = y - up * k, y + down * k
            if not -.5 * k < x < w + .5 * k or low < .1 * k or top > h - .1 * k:      # out of the picture, on purpose or on the way
                continue
            small, points = k < .3 * h, lambda a: abs(a) / s.camera.k
            side = [q for q in (
                top < -.012 * h and small and ("head", "upper", -top / k, f"camera {points(.06 * h - top):.0f} points higher (y smaller)"),
                low > h * .985 and ("chin", "lower", (low - h) / k, f"camera {points(low - .95 * h):.0f} points lower (y larger)"),
                x - .4 * k < 0 and ("head", "left", (.4 * k - x) / k, f"camera {points(.46 * k - x):.0f} points to the left"),
                x + .4 * k > w and ("head", "right", (x + .4 * k - w) / k, f"camera {points(x + .46 * k - w):.0f} points to the right")) if q]
            rows += [(q[1], f, x, q) for q in side]
        for edge in ("upper", "lower", "left", "right"):
            q, runs = [r for r in rows if r[0] == edge], []
            for r in q:
                if runs and r[1] - runs[-1][-1][1] <= 4:
                    runs[-1].append(r)
                else:
                    runs.append([r])
            for r in runs:
                if len(r) < 5 and len(r) * 2 < s.n - 2 or edge in ("left", "right") and max(a[2] for a in r) - min(a[2] for a in r) > .5 * head_of(s, p, r[0][1])[2]:      # somebody who walks in or out
                    continue
                worst = max(r, key=lambda a: a[3][2])[3]
                out.append((r[0][1], r[-1][1], worst[0], f"the {edge} edge cuts the {'chin' if edge == 'lower' else 'head'} of {p.who} from picture {r[0][1]} to {r[-1][1]}, at most {100 * max(0, worst[2]):.0f} % of a head. Measured on the {'finished drawings' if isinstance(p, Taken) and not p.whole.get('rough') else 'stand-in'}. For example {worst[3]}, or wider"))
    return out


def inside(x, y, s, w, h):
    """How much of the box round a head lies in the picture. In a large close-up the hair does not count."""
    x0, x1, y0, y1 = x - .36 * s, x + .36 * s, y - (.50 if s < .5 * h else .24) * s, y + .48 * s
    return max(0, min(x1, w) - max(x0, 0)) * max(0, min(y1, h) - max(y0, 0)) / ((x1 - x0) * (y1 - y0))


def body_seen(shot, p, f):
    """Is there a good piece of the body in the picture, although the head is not?"""
    b = moved(shot, p.away, p.box(), f)
    return b.intersect(sk.Rect.MakeWH(shot.film.w, shot.film.h)) and b.width() * b.height() > .02 * shot.film.w * shot.film.h


def alpha(shot, f, items):
    return shot.picture(f, SMALL, items).toarray()[..., 3].astype(float) / 255


def alpha_of(shot, f, items, out):
    """The same in another size, for things that would be a few points only."""
    return shot.picture(f, out, items).toarray()[..., 3].astype(float) / 255


ARMS = .45                 # heads times heads: more than a hand. So much of an arm over a wide thing is no hand at its edge any more. A guess


def arms_over(s, t, f):
    """Somebody holds a thing before the chest that is wider than their shoulders, and its row says nothing about the arms. How much of the thing do the arms cover, in heads times heads? 0 if there is nothing to ask."""
    p = t.holder
    if not isinstance(p, Taken) or "covers" in t.row or t.row.get("over") or not t.seen(f) or not p.there(f) or not p.arms(f):
        return 0.
    m, spots = s.camera.matrix(p.away, s.camera.u(f)), [p.at_frame(n, f) for n in ("left shoulder", "right shoulder", "hips middle")]
    if None in spots:
        return 0.
    (ax, ay), (bx, by_), (_, low) = [(q.x() * SMALL, q.y() * SMALL) for q in (m.mapXY(float(v[0][0]), float(v[0][1])) for v in spots)]
    lies = alpha(s, f, [t]) > .5
    x, y, across = round((ax + bx) / 2), round(.35 * (ay + by_) + .3 * low), np.flatnonzero(lies.any(0))
    if not (0 <= y < lies.shape[0] and 0 <= x < lies.shape[1] and lies[y, x]) or np.ptp(across) < max(abs(ax - bx), p.size * m.getScaleX() * SMALL):
        return 0.
    arms = [q for q in s.items if isinstance(q, Front) and q.person is p]
    return float((alpha(s, f, arms) > .5)[lies].sum()) / (p.size * m.getScaleX() * SMALL) ** 2 if arms else 0.


def ellipse(shape, x, y, a, b):
    v, u = np.mgrid[:shape[0], :shape[1]]
    return ((u + .5 - x) / max(a, 1e-6)) ** 2 + ((v + .5 - y) / max(b, 1e-6)) ** 2 < 1


def clip_of(s):
    """The real film on a drawn screen: [(first, stop), ...], the pictures on which it runs, and what is wrong with it, or "". Somebody may still be making it."""
    if "clip" not in s.row:
        return [], ""
    try:
        return screens(s.film.home).runs(s.n, home=s.film.home, **s.row["clip"]), ""
    except SystemExit as e:
        return [], str(e)


def one_shot(film, s):
    """Everything that can be seen in a shot alone."""
    w, h, out = film.w, film.h, []
    say = lambda f, kind, text: out.append(Finding(s.name, f, kind, text))
    s.arrange(SMALL)
    # ---- what is not there
    if s.place.missing:
        say(0, "missing", f"there is no drawing of the place {s.place.name}")
    if lost := clip_of(s)[1]:
        say(0, "missing", f"the clip on the drawn screen: {lost}. Until then one sees the painted screen")
    for p in s.persons:
        if isinstance(p, Taken):
            if "wanted" in p.row:
                say(0, "missing", f"the movement or pose {p.row['wanted'] or 'of ' + p.who} is not drawn yet: a grey figure is there. chart.py new KIND {p.row['wanted'] or 'NAME'} {p.who} FILM, then test, then make")
            elif p.whole["rough"]:
                say(0, "rough", f"the take {p.row['take']} is only the line test. Run chart.py make")
            if place_eye := s.place.eye:
                metre = s.place.head / .23
                off = (p.row["stands"][1] - place_eye) / metre - p.whole.get("eye", 0) if "stands" in p.row and "eye" in p.whole and float(p.row.get("away", 1)) == 1 else 0
                if abs(off) > .3:
                    say(0, "horizon", f"the horizon of {s.place.name} lies {p.whole['eye'] + off:.2f} metres over the feet of {p.who}, but {p.row['take']} was drawn from {p.whole['eye']:.2f}. Change \"high\" in the chart, or \"stands\"")
            rest, following = p.start + p.whole["rest"], film.shots[film.shots.index(s) + 1:][:1]
            goes_on = any(q.get("take") == p.row["take"] and abs(q.get("from", 0) - (p.start - s.n)) <= 12 for n in following for q in n.people_rows)
            if len(p.told["rows"]) > 1 and rest + 8 > s.n and p.start < s.n and not goes_on:
                say(s.n - 1, "unfinished", f"{p.who} comes to rest on picture {rest}, but the shot ends on {s.n - 1}. Leave at least 8 pictures of rest, or let the next shot go on with the same take: \"from\": {p.start - s.n}")
        elif p.first[0].missing:
            say(0, "missing", f"there is no drawing {p.name}: a grey figure stands there")
        elif gate.standing(film.home, p.name) != "yes":
            say(0, "approved", f"the drawing {p.name}: {gate.standing(film.home, p.name)}. Look at it: night.py gate FILM {p.name}")
    for p in s.persons:                                        # every face of every drawing once, without paint: what stops the print stops here
        if p.row.get("only_things") or isinstance(p, Taken) and p.whole.get("rough"):
            continue
        done, asked = set(), set()
        for f in range(0, s.n, 2):
            try:
                k = p.key(f)
                if not k or k in done:
                    continue
                done.add(k)
                face, own = p.now(f)
                d, reading = p.drawing(own)
                if isinstance(reading, by.Head):               # painted anew for every face: there is no part that could be missing, and the pictures below try its code
                    continue
                for word in deaf(p, d, reading, face, f) - asked:
                    asked.add(word)
                    say(f, "stops", f"{p.who} is told to {word}, but the drawing has no part for it: nothing will happen. " + ("The face is turned too far away: turn the person a little to us (\"looks\" in the chart), or leave the order out" if getattr(p, "whole", None) else "Name the parts (with c.part('face'), 'eye', 'iris', 'brow', 'mouth'), or leave the order out"))
                a, b = reading.span(d.ops)
                for _ in reading.steps(d.ops[a:b], face):
                    pass
            except Exception as e:                             # whatever it is, somebody must know it before the night
                turned = [w for w in ("turn", "nod") if isinstance(p.now(f)[0], dict) and p.now(f)[0].get(w)]
                say(f, "stops", f"the drawing of {p.who} cannot do this" + (f" ({' and '.join(turned)} of the head)" if turned else "") + f": {type(e).__name__}, {e}. Leave the change out, or use a drawing with its parts named (face, eye, iris, brow, mouth)")
                break
    for t in s.things:
        if t.first.missing:
            say(0, "missing", f"there is no drawing of the thing {t.row['thing']}")
    for q in sound.ask(film, s):
        say(*q)
    for q in s.lines:
        if not q["recorded"] and (q.get("file") or q["who"] not in film.voices):
            say(q.get("at", 0), "missing", f"the line of {q['who']} is not recorded: a mumbling voice stands in")
    # ---- what comes too late
    for what, f in [(f"a change of {p.who}", q[0]) for p in s.persons for q in p.row.get("changes", ()) if q[0] != "hears"] + [(f"a change of the {t.name}", q[0]) for t in s.things for q in t.row.get("changes", ())] + \
            [(f"the end of the way of the {t.name}", t.path[-1][0]) for t in s.things if t.path and (t.ledge or t.path[0][0] >= s.n)] + [(f"the sound {q['sound']}", q.get("at", 0)) for q in s.sounds] + [(f"the line of {q['who']}", q.get("at", 0)) for q in s.lines]:
        if f >= s.n:
            say(s.n - 1, "late", f"{what} is ordered for frame {f}, but the shot has only {s.n}")
    look, told = moments(s), set()
    for f, text in joins(s):
        say(f, "join", text)
    for a, text in resting_hands(s):
        say(a, "hand", text)
    cut = cut_heads(s)
    for a, _, kind, text in cut:
        say(a, kind, text)

    def once(key, f, kind, text):
        if key not in told:
            told.add(key)
            say(f, kind, text)
    # ---- heads and the frame
    for p in s.persons:
        for f in [f for f in look if p.there(f)]:
            x, y, k = head_of(s, p, f)
            part = inside(x, y, k, w, h)
            if part <= .04 and body_seen(s, p, f):              # hands at work, a back, a belly: a picture without a head is meant so
                continue
            if part < .84 and isinstance(p, Taken) and any(inside(*head_of(s, p, g), w, h) >= .84 for g in look):      # somebody who walks in or out
                continue
            if part < .84 and not any(p.who in q[3] for q in cut):
                once((p.who, "head"), f, "head", f"only {100 * part:.0f} % of the head of {p.who} is in the picture. Move the camera, or leave {p.who} out" if part > .04 else f"{p.who} is in this shot but not in the picture")
    # ---- air over the head: a whole person stands free, a close head is either free or clearly cut
    for p in s.persons:
        there = [f for f in range(0, s.n, max(1, s.n // 12)) if p.there(f) and inside(*head_of(s, p, f), w, h) > .5]
        near = []
        for f in there:
            x, y, k = head_of(s, p, f)
            top, whole = (y - reach(p, f)[0] * k) / h, isinstance(p, Taken) and k < .2 * h
            if -.5 * TOUCH < top < (AIR if whole else TOUCH):
                near.append((f, top, whole, k))
        if len(near) > .5 * len(there) > 0:
            f, top, whole, k = near[len(near) // 2]
            points = lambda share: share * h / s.camera.k
            if whole:
                once((p.who, "room"), f, "room", f"{max(0, 100 * top):.0f} % of the picture is left over the hair of {p.who}, a whole person needs {100 * AIR:.0f} to 12. Camera {points(AIR + .02 - top):.0f} points higher (y smaller), or a little wider")
            else:
                once((p.who, "room"), f, "room", f"the hair of {p.who} touches the upper edge. Leave air: camera {points(TOUCH + .02 - top):.0f} points higher (y smaller). Or cut the hair clearly: {points(top + .06):.0f} points lower")
    # ---- sizes
    every = [(p.who, p.size / p.true) for p in s.persons] + [(t.name, t.size / t.true) for t in s.things if not t.holder]
    if len(every) > 1:
        usual = float(np.median([r for _, r in every[:len(s.persons)] or every]))
        for name, r in every:
            if not .8 < r / usual < 1.25:
                t = next((t for t in s.things if t.name == name), None)
                more = f"It is {t.first.heads:g} heads high, here it is drawn {t.first.heads * r / usual:.1f} heads high" if t else "Leave out \"size\", or say how far away: \"away\""
                say(0, "scale", f"{f'the {name}' if t else name} is {r / usual:.1f} times as large as it should be beside the others. {more}")
    # ---- what lies over a face, and what grows out of a head
    size = (round(h * SMALL), round(w * SMALL))
    def before_face(p, f, only=None):
        """How much of the face of p something else covers in this picture, and what."""
        x, y, k = (v * SMALL for v in head_of(s, p, f))
        face = ellipse(size, x, y, .34 * k, .46 * k)
        if face.sum() < 12:
            return 0., None
        over = [q for q in (s.items if only is None else only) if q.order > p.order + 1e-9 and getattr(q, "who", None) != p.who and not (isinstance(q, Person) and not q.there(f)) and not (isinstance(q, Front) and q.person is p) and p not in getattr(q, "wearers", ()) and q.key(f) is not False and not (isinstance(q, Fx) and q.effect.name in AREA)]
        part = lambda items: float((alpha(s, f, items)[face] > .3).mean())
        much = part(over) if over else 0.
        return (much, max(over, key=lambda q: part([q]))) if much > .012 else (0., None)
    for p in s.persons:
        for f in [f for f in look if p.there(f)]:
            much, what = before_face(p, f)
            if what is not None:
                once((p.who, "covered"), f, "covered", f"{_name(what)} covers {100 * much:.0f} % of the face of {p.who}")
        run, goes = [], [t for t in s.things if t.holder or t.path]      # and between those pictures: a sheet that swings before a mouth for half a second is seen by everybody
        for f in range(0, s.n + STEP, STEP) if goes and (p.who, "covered") not in told else ():
            much, what = 0., None
            if f < s.n and p.there(f):
                x, y, k = head_of(s, p, f)
                near = [t for t in goes if t.seen(f) and (b := t.box(f)).right() > x - .34 * k and b.left() < x + .34 * k and b.bottom() > y - .46 * k and b.top() < y + .46 * k]
                much, what = before_face(p, f, near) if near else (0., None)
            if much > SOME:
                run.append((much, f, what))
                continue
            if len(run) * STEP >= s.film.fps / 2:
                much, at, what = max(run, key=lambda q: q[0])
                once((p.who, "covered"), at, "covered", f"{_name(what)} covers up to {100 * much:.0f} % of the face of {p.who}, from picture {run[0][1]} to {run[-1][1]}")
            run = []
        behind = [(n, a[0], sk.Rect.MakeLTRB(*map(float, a[1:]))) for n, a in s.place.singles.items() if a[0] in s.place.away and s.place.layers.index((a[0], s.place.away[a[0]])) * 10 < p.order]
        boxes = [(n, s.camera.paint().mapRect(b), s.place.away[layer]) for n, layer, b in behind] + [(t.name, t.box(), t.away) for t in s.things if t.order < p.order]
        for f in look:
            x, y, k = head_of(s, p, f)
            for n, b, away in boxes:
                b = moved(s, away, b, f)
                if b.right() < 0 or b.left() > w or b.bottom() < 0 or b.top() > h or b.width() > 1.25 * k:
                    continue
                far = lambda a, c: ((min(max(x, b.left()), b.right()) - x) / a) ** 2 + ((min(max(y - .03 * k, b.top()), b.bottom()) - y + .03 * k) / c) ** 2
                corners = max(((q - x) / (.40 * k)) ** 2 + ((r - y) / (.52 * k)) ** 2 for q in (b.left(), b.right()) for r in (b.top(), b.bottom()))
                if far(.44 * k, .58 * k) < 1 and b.top() < y + .1 * k and corners > 1.3:
                    once((p.who, n), f, "grows", f"the {n} stands behind the head of {p.who} and touches it. Move the camera sideways, or move the {n}")
    for t in s.things:                                         # a sheet, a sign, a drawing that somebody shows
        for f in look:
            if t.holder and arms_over(s, t, f) > ARMS:
                once((t.name, "arms"), f, "arms", f"the arms of {t.holder.who} lie over the {t.name}, which is wider than their shoulders: they seem to grow out of its middle. \"covers\": true in the row of the {t.name} puts behind it what belongs behind it. Is it right as it is? \"covers\": false")
    for q in s.items or ():
        if getattr(q, "lost", ""):
            say(0, "missing", f"the effect {q.lost}")
    # ---- what stands on nothing
    for t in s.things:
        if t.before and t.jump() > .5 and t.seen(t.row.get("from", 0)):
            say(t.row.get("from", 0), "jumps", f"the {t.name} jumps {t.jump():.1f} heads when it changes its place. {'Bring the hand down to the ledge in the chart' if t.ledge else 'Bring the two hands together in the charts'}, or choose another picture in \"held\"")
        same = t.holder and t.before and t.before.holder and t.before.holder.who == t.holder.who and t.before.row.get("which") == t.row.get("which")      # the same hand, only its next take
        if t.holder and t.before and t.before.holder and not same and t.before.holder is not t.holder and isinstance(t.holder, Taken) and isinstance(t.before.holder, Taken) and t.jump() <= .5:      # from hand to hand
            f, near = t.row["from"], .45 * s.place.head * s.camera.k
            spot = lambda q, g: q.holder.at_frame("grip", min(g, s.n - 1), q.row.get("which", "right") if q.row.get("which") != "both" else "right")[0]
            gives, takes_ = spot(t.before, f), spot(t, f)
            if math.dist(gives, takes_) < .3 * near:
                say(f, "jumps", f"both hands hold the {t.name} at the same place, one lies over the other. The one who takes it grips lower or at the side: \"to\": \"thing:{t.row['thing']}\" in the chart finds a free place")
            if math.dist(gives, spot(t.before, f + 2)) > near:
                say(f, "jumps", f"{t.before.holder.who} is gone the moment {t.holder.who} has the {t.name}. For two to six pictures both hold it, then the first hand opens and goes")
        if t.holder or getattr(t, "wearer", None):
            continue
        x, y, _ = t.place(s.n - 1)
        if not t.ledge and t.path and t.path[-1][0] >= s.n:      # still on its way when the picture changes
            continue
        if not t.ledge:
            end = t.box(s.n - 1)
            out_of_sight = end.bottom() < 0 or end.top() > h or end.right() < 0 or end.left() > w or not t.seen(s.n - 1)
            if not out_of_sight:
                say(s.n - 1 if t.path else 0, "hovers", f"the {t.name} {'ends its way' if t.path else 'hangs'} in the air. Say on which ledge it stands (\"on\"), or whose hand holds it (\"hand\")")
            continue
        (x0, x1), (y0, y1) = t.ledge[1], t.ledge[2]
        slack = .12 * s.place.head
        if not x0 - slack <= x <= x1 + slack:
            say(s.n - 1, "hovers", f"the {t.name} stands beside the {t.row['on']}: x is {x:.0f}, the {t.row['on']} goes from {x0:g} to {x1:g}")
        elif not y0 - slack <= y <= y1 + slack:
            say(s.n - 1, "hovers", f"the {t.name} ends {abs(y - (y0 if y < y0 else y1)):.0f} points {'above' if y < y0 else 'below'} the {t.row['on']} (y {y0:g} to {y1:g})")
        if t.path and t.path[0][0] > 2 and t.path[0][2] < y0 - slack:
            say(0, "hovers", f"the {t.name} hangs in the air until frame {t.path[0][0]}. Let the way begin at frame 0, or show it from there on: \"from\"")
    # ---- edges
    for p in s.persons:
        if isinstance(p, Taken) or p.first[0].places.get("feet") is not None:
            continue
        for f in (0, s.n - 1):
            b = moved(s, p.away, p.box(), f)
            row = int((b.bottom() - 4) * SMALL)
            if row >= size[0] - 1 or row < 0:
                continue
            a0, a1 = max(0, int(b.left() * SMALL)), min(size[1], int(b.right() * SMALL) + 1)
            own = [q for q in s.items if q is p or isinstance(q, Front) and q.person is p]
            mine = alpha(s, f, own)[row, a0:a1]
            front = [q for q in s.items if q.order > p.order and q not in own]
            hidden = alpha(s, f, front)[row, a0:a1] if front else np.zeros_like(mine)
            if ((mine > .5) & (hidden < .5)).sum() > 3:
                once((p.who, "ends"), f, "ends", f"{p.who} ends in the middle of the picture. Put a table or the edge of the frame there, or a drawing with feet")
    whole = [q for q in s.items if isinstance(q, Layer)]
    for f in (0, s.n - 1):
        a = alpha(s, f, whole)
        if whole and a[1:-1, 1:-1].min() < .9:
            once("edge", f, "edge", f"the painting of {s.place.name} does not reach the edge of the picture. The camera looks beyond it")
        v = s.picture(f, SMALL).toarray()[..., :3].astype(float)
        if v.std() < 5:
            once("empty", f, "empty", "the picture is one even colour")
    return out


def _name(q):
    if isinstance(q, Front):
        return f"the arm of {q.person.who}"
    return f"the layer {q.name}" if isinstance(q, Layer) else q.who if isinstance(q, Person) else f"the {q.effect.name}" if isinstance(q, Fx) else f"the {q.name}" if isinstance(q, (Thing, Alive)) else "something"


class Seen:
    """What one shot tells the next one: who was where."""

    def __init__(self, s):
        self.name, self.place, self.scene, self.since = s.name, s.row["place"], s.name[:-2] if s.name.isdigit() else "", None
        c = s.camera
        back = lambda q: ((q[0] - c.w / 2) / c.k + c.x, (q[1] - c.h / 2) / c.k + c.y)
        self.spots = {p.who: ("person", back(p.head_now(s.n - 1)) if isinstance(p, Taken) else p.at, p.away) for p in s.persons if p.there(s.n - 1)}
        self.begin = {p.who: back(p.head_now(0)) if isinstance(p, Taken) else p.at for p in s.persons if p.there(0)}
        self.comes = {p.who for p in s.persons if not p.there(0)} - set(self.begin)
        self.hips, self.limbs, self.times = {}, {}, {}         # times: how many times its natural size a thing has, in the first and in the last picture
        for i, f in enumerate((0, s.n - 1)):                   # "then" gives one person several takes in a shot: at the cut only the one counts that is to be seen there
            for p in s.persons:
                if isinstance(p, Taken) and p.there(f):
                    self.hips.setdefault(p.who, [None, None])[i] = p.hips_high(f)
                    if not p.row.get("mirror"):
                        self.limbs.setdefault(p.who, [{}, {}])[i] = p.whole.get("posture", {}).get(p.actor, {}).get(str(p.told["rows"][p.number(f)]), {})
        for t in s.things:
            for f, where in ((0, self.begin), (s.n - 1, None)):
                if t.seen(f):
                    self.times.setdefault(t.name, [None, None])[where is None] = t.size / max(t.true, 1e-6)
                    x, y = t.base(f)
                    if where is None:
                        self.spots[t.name] = "thing", (x, y - .5 * t.size / c.k), t.away
                    else:
                        where[t.name] = x, y - .5 * t.size / c.k
            if t.row.get("from", 0) > 0 and t.name not in self.begin:
                self.comes.add(t.name)
        self.taken = {t.name for t in s.things if t.seen(s.n - 1) and (t.holder or getattr(t, "wearer", None))}      # it goes where the hand goes that holds it
        self.sizes = {p.who: p.size for p in s.persons}
        faces = [(p, *head_of(s, p, s.n - 1)) for p in s.persons if p.there(s.n - 1)]
        faces = [q for q in faces if inside(*q[1:], s.film.w, s.film.h) > .5]
        self.main = max(faces, key=lambda q: q[3], default=None)
        self.main = self.main and (self.main[0].who, self.main[3])
        first = [(p, *head_of(s, p, 0)) for p in s.persons if p.there(0)]
        first = max([q for q in first if inside(*q[1:], s.film.w, s.film.h) > .5], key=lambda q: q[3], default=None)
        self.first = first and (first[0].who, first[3])
        self.setup = c.x, c.y, c.width
        self.who = sorted(p.who for p in s.persons)


def between(film, before, s, known, places=None):
    """What happens at the cut. known: every spot that this place has shown so far. places: {place: (the last shot there, its spots, who was seen elsewhere since)} of this scene. After a look at another
    place the comparison is made with the last picture of this one, however long ago: what stood on the table then stands there now. Whoever was seen elsewhere in between may have moved there."""
    now, out, elsewhere = Seen(s), [], set()
    if places is not None:
        for k in [k for k, (q, *_) in places.items() if q.scene != now.scene]:      # a new scene: another day, perhaps
            del places[k]
        if (before is None or before.place != now.place) and now.place in places:
            before, known, elsewhere = places[now.place]
            now.since = before.name
    later = now.since is not None                              # somebody may have gone while we looked elsewhere: a question. A thing cannot
    w, h, c, head = film.w, film.h, s.camera, s.place.head
    say = lambda f, kind, text, sure=True: out.append(Finding(s.name, f, kind, text, sure))
    if before is None or before.place != now.place:
        return now, dict(now.spots), out
    if not later and before.main and now.first and before.main[0] == now.first[0] and .8 < now.first[1] / before.main[1] < 1.25:
        say(0, "same", f"{now.first[0]} is {now.first[1] / before.main[1]:.2f} times as large as at the end of shot {before.name}. Do not cut at all: let shot {before.name} go on. Or make the head at least 1.5 times larger or smaller")
    for t in s.things:                                         # the same thing on both sides of the cut: nobody sees the numbers, everybody sees that it grows
        a, b = now.times.get(t.name, (None, None))[0], before.times.get(t.name, (None, None))[1]
        if a and b and t.seen(0) and not 1 / 1.1 < a / b < 1.1:
            say(0, "scale", f"the {t.name} is {a / b:.2f} times as large as at the end of shot {before.name}, beside the same people. \"size\": {b * t.true:.0f} here gives it the size it had there, or change it there")
    for who, (a, _) in now.hips.items():
        b = before.hips.get(who)
        if a is not None and b and b[1] is not None and abs(a - b[1]) > .8 and who not in elsewhere:
            say(0, "posture", f"the hips of {who} are {b[1]:.1f} heads over the ground at the end of shot {before.name} and {a:.1f} here. Show how {who} got there: a take, not a cut", not later)
    for who, (a, _) in now.limbs.items() if not later else ():      # a cut must not swallow the beginning of a movement
        b = before.limbs.get(who, ({}, {}))[1]
        far = {k: float(np.linalg.norm(np.subtract(a[k], b[k]))) for k in a if k in b}
        if far and max(far.values()) > MOVED and not any(q.kind == "posture" and who in q.text for q in out):
            k = max(far, key=far.get)
            say(0, "posture", f"the {k} of {who} is {100 * far[k]:.0f} cm away from where shot {before.name} left it. Begin on the drawing where the last shot ended (same resting pose), or let the movement begin earlier, so that one sees it")
    left = set(s.row.get("gone", ()))
    for name, (kind, at, away) in known.items():
        x, y = c.spot(*at)
        it = name if kind == "person" else f"the {name}"
        if name in now.spots and name in elsewhere:
            continue
        if name in now.spots:
            there = now.begin.get(name, now.spots[name][1])
            t = next((t for t in s.things if t.name == name), None)
            far = float(np.hypot(there[0] - at[0], there[1] - at[1])) / head
            if far > .8 and not (t and (t.path or t.holder or getattr(t, "wearer", None))) and name not in left and name not in now.comes:
                say(0, "jumps", f"{it} is {far:.1f} heads away from where shot {before.name} left {'them' if kind == 'person' else 'it'}", not later or kind != "person")
        elif name not in left:
            hidden = any(abs(x - q[0]) < .95 * q[2] and y > q[1] - .5 * q[2] for q in (head_of(s, p, 0) for p in s.persons))
            if .03 * w < x < .97 * w and .03 * h < y < .97 * h and not hidden and name not in before.taken:
                say(0, "gone", f"{it} was there in the shots before. This picture shows the spot, and it is empty. Put {it} in, or say who left: \"gone\": [\"{name}\"]", not later or kind != "person")
    spots = {n: v for n, v in {**known, **now.spots}.items() if n not in left}
    return now, spots, out


def remember(places, now, known):
    """This place as it was left, for the next time it is seen; and for all others: whom one has met here since."""
    for k, (_, _, met) in places.items():
        if k != now.place:
            met |= set(now.spots) | set(now.begin)
    places[now.place] = now, known, set()


def moves_of(s, who):
    """The pictures on which somebody gets a new drawing of the body, or another face or look. The mouth of a line does not count."""
    f = set()
    for q in s.people_rows:
        if q.get("who") == who:
            f |= {k[0] for k in q.get("changes", ()) if k[0] != "hears"}
            if "take" in q:
                t = Taken.__new__(Taken)
                t.spot_of(s.film, q)
                rows = [q.get("from", 0) + r for r in t.told["rows"]]
                f |= set(rows[1:])
    return f


BODY = .035                # heads a joint travels to count as a change of the body (since the last change, so a slow nod counts too)


def body_steps(s, p):
    """The pictures of a shot on which the body of this person has moved by more than a trifle since the last such picture."""
    out, rows, old = [], p.told["rows"], 0
    at = lambda d: {**{k: d["joints"][k] for k in ("left shoulder", "right shoulder", "hips middle") if k in d["joints"]}, **{f"{w} hand": d["grip"][w] for w in d["grip"]}, "head": np.mean([d["face"]["points"]["crown"], d["face"]["points"]["chin"]], 0)}
    for i in range(1, len(rows)):
        g = p.start + rows[i]
        if 0 < g < s.n and p.there(g):
            u, v = (at(p.told["drawings"][j]) for j in (old, i))
            if max((float(np.hypot(*np.subtract(u[k], v[k]))) for k in u if k in v), default=0.) > BODY * p.told["head"]:
                out.append(int(g))
                old = i
    return out


def resting_hands(s):
    """A hand that lies at the glasses, the chin or the hip and stays there: [(first picture, words)]. Whoever holds a thing up there (a telephone) needs the time."""
    most = heat.of(s.row.get("heat"))["hand"]
    if most is None:
        return []
    out = []
    for p in s.persons:
        if not isinstance(p, Taken) or p.size * s.camera.k < .08 * s.film.h:
            continue
        rows = [(p.start + r, d) for r, d in zip(p.told["rows"], p.told["drawings"])]
        rows = [(max(0, a), min(s.n, z), d) for (a, d), (z, _) in zip(rows, rows[1:] + [(s.n, None)]) if min(s.n, z) > max(0, a)]
        for w in ("left", "right"):
            if any(t.get("hand") == p.who and t.get("which") in (w, "both") or any(p.who in str(k) and w in str(k) for k in t.get("held", ())) for t in s.thing_rows):
                continue
            since = place = where = None
            for a, z, d in rows + [(s.n, s.n, None)]:
                now = d and touched(d, w, p.told["head"])
                if now and place == now[0] and float(np.hypot(*np.subtract(where, now[1]))) < .15 * p.told["head"]:
                    end = z
                    continue
                if place and end - since > most * s.film.fps:
                    out.append((since, f"the {w} hand of {p.who} lies at the {place} for {(end - since) / s.film.fps:.1f} seconds, with the heat \"{s.row.get('heat', 'talk')}\" at most {most:g}. Let it go on: it lets go, points, takes a thing, falls. Or the scene is quiet: \"heat\": \"quiet\" in the storyboard"))
                since, end, (place, where) = a, z, now or (None, None)
    return out


def touched(d, w, head):
    """(place, spot) if the hand of this drawing lies at the face or at the hip of its owner, otherwise None. A hanging hand and a hand on the thigh are neither."""
    f, j, g = d["face"]["points"], d["joints"], np.array(d["grip"][w], float)
    crown, chin = np.array(f["crown"], float), np.array(f["chin"], float)
    u = float(np.clip((g - crown) @ (chin - crown) / max(1., float((chin - crown) @ (chin - crown))), 0, 1.35))
    if np.linalg.norm(g - crown - u * (chin - crown)) < .62 * head:
        return ("chin" if u > .72 else "eyes" if u > .3 else "hair"), g
    if not {"hips middle", f"{w} elbow"} <= set(j) or len(q := d.get("hands", {}).get(w, ())) > 3 and q[3] > FRONT:
        return None                                            # it lies on the table before them, and only from the front it seems to be at the hip
    hip, elbow = np.array(j["hips middle"], float), np.array(j[f"{w} elbow"], float)
    aside = abs(g[0] - hip[0])
    return ("hip", g) if .1 * head < hip[1] - g[1] < 1.1 * head and .35 * head < aside < 1.3 * head and abs(elbow[0] - hip[0]) > aside + .3 * head else None


def events(s):
    """The pictures of a shot on which something new is seen: a line begins or ends, a look, a movement, a thing. A noise is nothing new in the picture."""
    f = {0}
    for q in s.row.get("says", ()):
        f.add(q.get("at", 0))
    for q, a in s.film.lines_in(s):
        f |= {a, a + len(q["loud_at"])}
    for q in list(s.people_rows) + list(s.thing_rows):
        f |= {k[0] for k in q.get("changes", ()) if k[0] != "hears"} | {k[0] for k in q.get("path", ())} | {q[k] for k in ("from", "until") if k in q}
        if "take" in q:
            t = Taken.__new__(Taken)
            t.spot_of(s.film, q)
            f |= {q.get("from", 0) + r for r in t.told["rows"]}
    f |= {q.get("from", 0) for q in s.row.get("effects", ())}
    f |= {r[0] for q in s.row.get("effects", ()) if isinstance(q.get("at"), list) for r in q["at"] if isinstance(r, list) and r}      # a door of the place opens (acts.py)
    if "to" in s.row or "follow" in s.row:
        f |= set(range(*map(int, s.row.get("ease", (0, s.n - 1))), 12))
    f |= {g for a, b in clip_of(s)[0] for g in range(a, b, 12)}      # while a real film runs on a drawn screen, there is something to see
    return sorted(int(x) for x in f if 0 <= x < s.n) + [s.n]


def pace_of(s, large):
    """Too dead, in one shot. large: {who: height of the head}"""
    out, fps, film = [], s.film.fps, s.film
    e = events(s)
    gap, at = max((b - a, a) for a, b in zip(e, e[1:]))
    for line, start in film.lines_in(s):                       # who speaks for long moves with head, shoulders and hand, and then rests
        a, z = max(0, start), min(s.n, start + max(b for _, b in line["parts"]))
        if z - a > 3.5 * fps and large.get(line["who"], 0) > .12 * film.h and not any(a <= x < z for x in moves_of(s, line["who"])):
            out.append(Finding(s.name, a, "mouth", f"{line['who']} speaks for {(z - a) / fps:.1f} seconds and only the mouth moves. Give the most important word a movement of head, shoulders or hand"))
    if gap > heat.of(s.row.get("heat"))["gap"] * fps:
        out.append(Finding(s.name, at, "still", f"nothing new for {gap / fps:.1f} seconds. Let something happen IN the picture: a look, a hand, a step, somebody who listens. This is no reason to cut"))
    if s.n < 2 * fps:
        out.append(Finding(s.name, 0, "quick", f"{s.n / fps:.1f} seconds. Shorter than 2 only for a look, a movement that goes over the cut, or a blow"))
    return out


def crowded(film):
    """Scenes that are cut too fast."""
    out, fps = [], film.fps
    scene = []
    for s in film.shots + [None]:                              # shots in one place, one after the other
        if s and (not scene or scene[-1].row["place"] == s.row["place"]):
            scene.append(s)
            continue
        long = sum(q.n for q in scene) / fps
        if long > 20 and long / len(scene) < 4:
            out.append(Finding(scene[0].name, 0, "quick", f"shots {scene[0].name} to {scene[-1].name}: {len(scene)} shots in {long:.0f} seconds, {long / len(scene):.1f} each. Calm talk 5 to 8, quarrel and comedy 4 to 7, action 2 to 5. Take out the cuts that have no reason"))
        scene = [s] if s else []
    return out


def pace(film, large):
    """Too fast and too dead, for the whole film at once. Neither is cured by one more cut. large: {shot: {who: height of the head}}"""
    return [q for s in film.shots for q in pace_of(s, large[s.name])] + crowded(film)


def needed(film, only=None):
    """The shots that have to be laid out for an answer about these: they themselves, and all that their scene has shown before them. What was left in a place is compared with the next look at it."""
    scene = lambda s: s.name[:-2] if s.name.isdigit() else ""
    out, todo = set(), [i for i, s in enumerate(film.shots) if not only or s.name in only]
    while todo:
        i = todo.pop()
        if i not in out:
            out.add(i)
            s, last = film.shots[i], film.shots[i - 1] if i else None
            if last and (scene(last) == scene(s) or last.row["place"] == s.row["place"]):
                todo.append(i - 1)
    return [film.shots[i] for i in sorted(out)]


def follow(film, s, state, asked=True):
    """One shot after the other: the questions about it, and what the next ones have to know (who was where, and how every place was left)."""
    before, known, places = state or (None, {}, {})
    if before is not None and (not s.number or film.shots[s.number - 1].name != before.name):      # another scene, about which nobody asked, lies in between
        before, known = None, {}
    s.layout(SMALL)                                            # who is where: that is enough for a shot that nobody asked about
    out = one_shot(film, s) if asked else []
    now, known, new = between(film, before, s, known, places)
    remember(places, now, known)
    return out + new + pace_of(s, now.sizes) if asked else [], (now, known, places)


def sort(film, found, only=None):
    """All warnings in the order of the film, and those that the table calls meant."""
    found = found + [q for q in crowded(film) if not only or q.shot in only]
    order = {s.name: i for i, s in enumerate(film.shots)}
    meant = {s.name: s.row.get("meant", {}) for s in film.shots}
    for n, m in meant.items():
        bad = [k for k in m if k not in KINDS]
        if bad and (not only or n in only):
            found.append(Finding(n, 0, "late", f"\"meant\" knows no {', '.join(bad)}. It knows: {', '.join(KINDS)}"))
    found.sort(key=lambda q: (order[q.shot], q.frame))
    return [q for q in found if q.kind not in meant[q.shot]], [q for q in found if q.kind in meant[q.shot]]


def check(film, only=None):
    """All warnings, and those that the table calls meant. In this program, so it keeps every place that it has painted: for a whole film press.through is the way (night.py check)."""
    found, state = [], None
    for s in needed(film, only):
        new, state = follow(film, s, state, not only or s.name in only)
        found += new
        s.forget()
    return sort(film, found, only)
