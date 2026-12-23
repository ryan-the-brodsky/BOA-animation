"""Can an arm do that? Reads shoulder, elbow and wrist of every arm and says natural, strange or impossible, and why.

    python elbows.py read all                      the whole film, without painting it. Also: one shot, or a file such as demo.py
    python elbows.py read evening sheet=out.jpg    and a sheet of the worst pictures, with the arm drawn over them. Open it and look
    python elbows.py table joints.csv              arms from any other engine, see below
    python elbows.py test                          arms whose answer is known

every=2      read every 2nd frame (default 1)            hands=2     processes, for read
save=a.csv   write the rows to a file as well            worst=12    how many pictures on the sheet
One row for each arm and run of frames, worst first. Exit code 1 if an arm is impossible.

HOW IT JUDGES. Is there a position in space, for a body that stands about like this one, that looks like this drawing? Both bones may point towards us or away.
The elbow opens one way only. The upper arm goes only so far across the chest and behind the back, and turns only so far round itself.
Two rules for the eye come on top, because a flat drawing is read flat: the inverted elbow (it lies in front of the body and the forearm comes back out) and the
scarecrow (upper arm level with the shoulder, forearm hanging from it). And the wrist: more than 70 degrees between forearm and hand is strange, more than 90 impossible.
"Strange" is a place to look at. It can be right, for example when somebody is meant to look twisted.

A TABLE FROM YOUR OWN ENGINE. Write one line for each arm in each drawing, at the place where your program draws the arm:
    frame, owner, side, shoulder x, shoulder y, elbow x, elbow y, wrist x, wrist y, upper length, fore length, hand x, hand y, turned, lean
    120,   anna,  R,    700, 280,               722, 480,         712, 680,         205,          200,         715, 760,       0,      0
frame    a whole number.   owner   any name, a different one for each person in the picture
side     L or R: the arm on the VIEWER'S left or right. For somebody seen from the side: near or far, and then "turned" is needed. Or: own left, own right
points   where the joints are in the finished picture, after camera, size and mirroring. Any unit, but one unit for everything. y grows downwards; if yours grows upwards, add y=up
lengths  how long upper arm and forearm of THIS person are in THIS picture when the arm hangs flat and straight: your bone length times size times zoom. Not the length in this
         drawing: the difference between the two tells how far the arm points at us. If you do not know it, measure a hanging arm of the same person at the same size
hand     optional: the middle of the hand, or any point the way the fingers go. Without it the wrist is not judged
turned   optional: where the chest looks, in degrees. 0 at us, 90 to the viewer's right, -90 to the left, 180 away from us. Left out: at us
lean     optional: how far the body leans, clockwise, in degrees. 90 for somebody who lies with the head to the right
A first line with these names lets you put the columns in any order, leave out the optional ones, and add one called "shot". No program that knows the joints? Read them off a
picture by hand and type the lines. A 3D figure works too: put its joints through the camera first.
For a sheet:  sheet=out.jpg pictures=frames/%05d.png   (the frame number goes where %05d stands; without pictures= the arms are drawn on an empty ground)
For this you need only this file and numpy; for the sheet also look.py and opencv.

WHAT IT CANNOT SEE. What the body, a table or another person hides (gate.py leaves out what is covered). An arm that is too long. A hand on the wrong arm, thumbs, beauty, meaning."""
import collections
import csv
import functools
import math
import sys
import numpy as np

WRIST = 70, 90                                                # degrees between forearm and hand: above the first strange, above the second impossible
Verdict = collections.namedtuple("Verdict", "word why easy hard wrist")                       # easy, hard: degrees beyond what is comfortable, beyond what is possible

# ------------------------------------------------------------------ what a shoulder and an elbow can do
# Axes of the body: x outwards from the ribs, y up, z to the front. Direction of the upper arm: 0 out to the side, 90 forwards, 180 across the body, -90 backwards.
_AZ = [-180, -150, -120, -90, -60, -30, 0, 45, 90, 120, 135, 150, 165, 180]
_HARD = [20, 30, 50, 60, 78, 115, 178, 178, 178, 168, 135, 85, 45, 20]                        # how far from hanging the upper arm can go in that direction
_EASY = [6, 15, 25, 35, 45, 60, 115, 150, 155, 125, 95, 55, 25, 8]
_EL = [0, 45, 90, 135, 180]                                   # turning of the upper arm round itself, for these heights. Plus is inwards
_OUT_SIDE, _IN_SIDE = [-90, -92, -98, -130, -140], [98, 90, 76, 40, 20]                       # raised to the side: forearm up is -90, forwards 0, hanging down 90
_OUT_FRONT, _IN_FRONT = [-90, -80, -65, -50, -45], [98, 102, 110, 120, 125]                   # raised forwards: forearm up is 0, across 90
_OUT_SIDE_, _IN_SIDE_ = [-68, -74, -90, -108, -115], [88, 70, 26, 4, 0]                       # the same, as far as it is comfortable
_OUT_FRONT_, _IN_FRONT_ = [-68, -55, -38, -25, -20], [88, 90, 92, 92, 92]


def _fit(S, E, W, o, up, fore, turned):
    """The position in space that explains the drawing best: (degrees beyond easy, which limit), (degrees beyond possible, which limit).
    o: 1 for the person's own left arm, -1 for the right. A viewer takes a drawing at its word: full length means that the bone lies in the picture.
    So 'easy' allows 5 per cent of hidden length and a body that stands 15 degrees otherwise than we think, 'possible' 12 per cent and 30 degrees."""
    d1, d2 = max(math.dist(S, E), 1e-3), max(math.dist(E, W), 1e-3)
    grid = lambda k: [1., 1.02, 1.05, 1.1, 1.17, 1.27, 1.4, 1.6, 1.9, 2.4, max(2.4, k)]       # how many times longer the bone is than it looks. The last one: it points straight at us
    r1, s1, r2, s2, off = (g.ravel() for g in np.meshgrid(grid(up / d1), [1, -1], grid(fore / d2), [1, -1], [-30, -15, 0, 15, 30], indexing="ij"))
    yaw = np.radians(off - o * turned)

    def three(p, q, r, s):
        x, y = (q[0] - p[0]) * o, p[1] - q[1]
        d = math.hypot(x, y) or 1
        c = 1 / r
        z = s * np.sqrt(1 - c * c)
        return np.stack([x / d * c * np.cos(yaw) + z * np.sin(yaw), y / d * c, z * np.cos(yaw) - x / d * c * np.sin(yaw)])
    u, v = three(S, E, r1, s1), three(E, W, r2, s2)
    dot = (u * v).sum(0).clip(-1, 1)
    flex = np.degrees(np.arccos(dot))
    el = np.degrees(np.arccos((-u[1]).clip(-1, 1)))
    az = np.degrees(np.arctan2(u[2], u[0]))
    an = np.hypot(u[0], u[2]).clip(1e-6)                      # the front of the arm, carried along with the upper arm on the shortest way from hanging
    ax = np.stack([-u[2], 0 * an, u[0]]) / an
    f = np.stack([0 * an, 0 * an, 1 + 0 * an])
    f0 = f * -u[1] + np.cross(ax.T, f.T).T * an + ax * (ax * f).sum(0) * (1 + u[1])
    p = v - dot * u
    p = p / np.sqrt((p * p).sum(0)).clip(1e-6)
    turn = np.degrees(np.arctan2((u * np.cross(f0.T, p.T).T).sum(0), (f0 * p).sum(0)))
    w = az.clip(0, 90) / 90
    mix = lambda side, front: (1 - w) * np.interp(el, _EL, side) + w * np.interp(el, _EL, front)
    slack = (1 - np.minimum(1, flex / 18)) * 180              # an arm that is nearly straight can be turned any way
    L1, L2 = d1 * r1, d2 * r2
    pair = 60 * np.maximum(0, np.abs(np.log(L1 / up / (L2 / fore))) - .28)                    # both bones must have their length at the same time
    size = lambda more: pair + 100 * np.maximum(0, np.maximum(L1 / max(up, d1), L2 / max(fore, d2)) - more)
    limits = lambda fold, lift, lo, hi: np.stack([flex - fold, el - np.interp(az, _AZ, lift), mix(*lo) - turn - slack, turn - mix(*hi) - slack])

    def best(m, extra, also=0.):
        total = np.maximum(m.max(0), 0) + extra
        i = int((total + also).argmin())
        k = int(m[:, i].argmax())
        return float(total[i]), (("fold", ("across" if az[i] > 90 else "behind" if az[i] < -60 else "lift"), "twist", "twist")[k] if m[k, i] >= extra[i] else "size")
    return (best(limits(140, _EASY, (_OUT_SIDE_, _OUT_FRONT_), (_IN_SIDE_, _IN_FRONT_)), size(1.05) + 1000 * (np.abs(off) > 20), .02 * (flex + el)),
            best(limits(152, _HARD, (_OUT_SIDE, _OUT_FRONT), (_IN_SIDE, _IN_FRONT)), size(1.12)))


WHY = dict(fold="the elbow is folded tighter than an elbow can", across="the upper arm goes too far across the chest", behind="the upper arm goes too far behind the back",
           lift="the upper arm is lifted further than a shoulder lets it", twist="the forearm points where this elbow does not open: the upper arm would have to be twisted too far round itself",
           back="the elbow bends backwards", size="upper arm and forearm are drawn in lengths that do not fit one arm")


def own_left(side, turned=0.):
    """Is it the person's own left arm? side: L, R (the viewer's), near, far, own left, own right."""
    side, c, s = side.strip(), math.cos(math.radians(turned)), math.sin(math.radians(turned))
    if side.lower() in ("own left", "own right"):
        return side.lower() == "own left"
    if side.lower() in ("near", "far"):
        if abs(s) < .3:
            raise ValueError(f"side is {side!r}, so say in 'turned' where the person looks: 90 to the viewer's right, -90 to the left")
        return (side.lower() == "near") == (s < 0)
    if side.upper() not in ("L", "R"):
        raise ValueError(f"side is {side!r}; it should be L, R, near, far, own left or own right")
    if abs(c) < .3:
        raise ValueError(f"side is {side!r}, but the person is seen from the side: say near or far")
    return (side.upper() == "R") == (c > 0)


def wrist(E, W, hand, fore):
    """Degrees between forearm and hand, or None if nobody can tell: no hand known, or the forearm points at us."""
    if hand is None or math.dist(E, W) < .35 * fore or math.dist(W, hand) < 1e-6:
        return None
    a = math.atan2(hand[1] - W[1], hand[0] - W[0]) - math.atan2(W[1] - E[1], W[0] - E[0])
    return abs((math.degrees(a) + 180) % 360 - 180)


def judge(S, E, W, side, up, fore, hand=None, turned=0., lean=0., elbow=True):
    """One arm. S, E, W, hand: points of the picture, y downwards. side: see own_left(). up, fore: the normal length of upper arm and forearm in this picture.
    turned: where the chest looks, in degrees, 0 at us, 90 to the viewer's right. lean: of the body, clockwise. elbow=False: only the wrist (the elbow is hidden).
    Returns Verdict(word, why, easy, hard, wrist)."""
    if up <= 0 or fore <= 0:
        raise ValueError("the normal lengths of upper arm and forearm must be larger than 0")
    r = lambda p: None if p is None else (round(float(p[0]), 2), round(float(p[1]), 2))
    return _judge(r(S), r(E), r(W), own_left(side, turned), float(up), float(fore), r(hand), round(float(turned), 1), round(float(lean), 1), elbow)


@functools.lru_cache(20000)
def _judge(S, E, W, left, up, fore, hand, turned, lean, elbow):
    if lean:                                                  # seen by somebody who leans along with the body
        a = math.radians(-lean)
        S, E, W, hand = (p and (p[0] * math.cos(a) - p[1] * math.sin(a), p[0] * math.sin(a) + p[1] * math.cos(a)) for p in (S, E, W, hand))
    o, c, s = 1 if left else -1, math.cos(math.radians(turned)), math.sin(math.radians(turned))
    easy = hard = 0.
    why = []
    if elbow:
        (easy, a), (hard, b) = _fit(S, E, W, o, up, fore, turned)
        reason = b if hard > 3 else a
        ux, uy, vx, vy = E[0] - S[0], E[1] - S[1], W[0] - E[0], W[1] - E[1]
        if reason == "twist" and abs(s) > .7 and (ux * vy - uy * vx) * s > 0:
            reason = "back"
        text = WHY[reason]
        if abs(c) > .7:                                       # from the front or from the back: the two rules for the eye
            v = o if c > 0 else -o                            # the side of the picture on which this arm grows
            inwards, out = math.degrees(math.atan2(-ux * v, uy)), vx * v / fore
            bend = abs((math.degrees(math.atan2(vy, vx) - math.atan2(uy, ux)) + 180) % 360 - 180)
            if inwards > 20 and out > .3 and bend > 35:       # with enough depth a real arm can do it. In a flat drawing it reads as an arm put on back to front
                easy, hard = max(easy, 10 + 1.5 * (inwards - 20)), max(hard, 1.6 * (inwards - 28))
                text = f"the elbow lies {'in front of' if c > 0 else 'behind'} the {('belly' if c > 0 else 'back') if uy > .75 * up else ('chest' if c > 0 else 'back') if uy > 0 else 'neck'} and the forearm comes back out"
            hang = math.degrees(math.atan2(abs(vx), vy))
            if inwards < -68 and hang < 50 and math.hypot(vx, vy) > .35 * fore and math.hypot(ux, uy) > .25 * up:
                easy = max(easy, 11 + .5 * (-inwards - 68))
                text = "the upper arm is as high as the shoulder and the forearm hangs down from it, like a scarecrow"
        if hard > 3 or easy > 10:
            why.append(text)
    bent = wrist(E, W, hand, fore)
    if bent is not None and bent > WRIST[0]:
        easy, hard = max(easy, 10.01 + bent - WRIST[0]), max(hard, 12.01 + bent - WRIST[1] if bent > WRIST[1] else 0)
        why.append(f"the wrist is bent by {bent:.0f} degrees, {WRIST[0]} is the most")
    return Verdict("impossible" if hard > 12 else "strange" if easy > 10 or hard > 3 else "natural", "; ".join(why), round(easy, 1), round(hard, 1), bent)


# ------------------------------------------------------------------ from single drawings to rows
NAMES = dict(L="arm on the viewer's left", R="arm on the viewer's right", near="near arm", far="far arm")
FIELDS = "class,strength,shot,first,last,worst frame,owner,arm,reason,readings,elbow in picture,S x,S y,E x,E y,W x,W y"


def look(r, elbow=True, hand=True):
    """The verdict on one arm from limbs.LOG, as film.frame() returns it."""
    k = r["r"] / 36                                           # units of the picture for one unit of the person
    return judge(r["S"], r["E"], r["W"], "own " + r["own"], r["bones"][0] * k, r["bones"][1] * k, r["H"] if hand else None, r["turned"], r["lean"], elbow)


def strength(v):
    return round(2 * v.hard + v.easy, 1)


def rows(readings, step=1):
    """readings: dicts with shot, frame, owner, side, S, E, W, seen (is the elbow in the picture?), v (the Verdict). One row for each arm and run of frames, worst first.
    Two bad stretches of the same arm with less than a second between them are one run."""
    by, out = collections.defaultdict(list), []
    for q in readings:
        if q["v"].word != "natural":
            by[q["shot"], q["owner"], q["side"]].append(q)
    for v in by.values():
        run = []
        for q in [*sorted(v, key=lambda q: q["frame"]), None]:
            if run and (q is None or q["frame"] - run[-1]["frame"] > max(24, 2 * step)):
                w = max(run, key=lambda q: (q["seen"], strength(q["v"])))
                out.append(dict(w, first=run[0]["frame"], last=run[-1]["frame"], n=len(run)))
                run = []
            if q:
                run.append(q)
    return sorted(out, key=lambda q: (not q["seen"], q["v"].word != "impossible", -strength(q["v"])))


def report(got, readings, save=None, most=40):
    """Print the table, write it if wanted, return the exit code."""
    n = collections.Counter(q["v"].word for q in readings)
    for q in got[:most]:
        frames = f"{q['first']} to {q['last']}" if q["last"] > q["first"] else str(q["first"])
        print(f"{q['v'].word:10s} {strength(q['v']):6.0f}  {(q['shot'] + ' ' if q['shot'] else '') + frames}, worst {q['frame']}: {q['owner']}, {NAMES.get(q['side'], q['side'])}: {q['v'].why}" + ("" if q["seen"] else " (the elbow is outside the picture)"))
    if len(got) > most:
        print(f"… and {len(got) - most} rows more; save=rows.csv writes them all")
    if save:
        with open(save, "w", newline="") as h:
            w = csv.writer(h)
            w.writerow(FIELDS.split(","))
            for q in got:
                w.writerow([q["v"].word, strength(q["v"]), q["shot"], q["first"], q["last"], q["frame"], q["owner"], NAMES.get(q["side"], q["side"]), q["v"].why, q["n"], int(q["seen"]), *(round(float(x), 1) for p in "SEW" for x in q[p])])
    print(f"elbows: {len(readings)} arms read, {n['impossible']} impossible, {n['strange']} strange" + (f", in {len(got)} row{'s' * (len(got) > 1)}" if got else "") + ". It says where to look, not whether it is beautiful.")
    return int(n["impossible"] > 0)


# ------------------------------------------------------------------ a film drawn with the kit
def arms_of(s, f):
    """Every arm of frame f of shot s, from the list in limbs.py. The drawing is only written down, not painted."""
    import film
    import hands
    import limbs
    import pen
    c = film.sk.PictureRecorder()
    canvas = c.beginRecording(film.sk.Rect(pen.W, pen.H))
    limbs.LOG.clear()
    hands.LOOSE.clear()
    pen.SCALE[0], limbs.AFTER[0], pen.CAMERA[:] = .05, None, [canvas.getTotalMatrix()]        # plates are painted very small, nobody sees them
    s.fn(canvas, f)
    return [r for r in limbs.LOG if r["kind"] == "arm"]


def named(arms):
    """(name, side, arm) for every arm of one frame. Several people with one name are told apart: mara, mara 2 … In a mirrored drawing L and R change places."""
    nth = {}
    for r in arms:
        n = nth.setdefault(r["owner"], [])
        if r["id"] not in n:
            n.append(r["id"])
        i = n.index(r["id"])
        side = r["side"] if r["side"] in ("near", "far") else "R" if (r["own"] == "left") == (abs(r["turned"]) < 90) else "L"
        yield r["owner"] + (f" {i + 1}" if i else ""), side, r


def _read(job):
    import film
    from style import FIELD
    name, f = job
    try:
        got = arms_of(film.find(name), f)
    except Exception as e:
        return name, f, f"{type(e).__name__}: {e}"
    inside = lambda p, m: -m < p[0] < FIELD[0] + m and -m < p[1] < FIELD[1] + m
    return name, f, [dict(shot=name, frame=f, owner=who, side=side, **{j: r[j] for j in "SEWH"}, seen=inside(r["E"], r["r"] * .6), size=r["r"] / 36 * r["bones"][0], v=look(r)) for who, side, r in named(got) if any(inside(r[j], 0) for j in "EWH")]


def read(what, every=1, hands=2):
    """Readings of all arms of the film, a file of shots or one shot, and the number of frames that do not draw."""
    import multiprocessing
    import film
    film.load()
    shots = film.order() if what == "all" else [s for s in film.SHOTS.values() if s.file == what] if what.endswith(".py") else [film.find(what)]
    if not shots:
        raise SystemExit(f"no shots in {what}")
    jobs = [(s.name, f) for s in shots for f in range(0, s.n, every)]
    with multiprocessing.get_context("fork").Pool(hands) as pool:
        got = pool.map(_read, jobs, chunksize=max(1, min(24, len(jobs) // (hands * 2) or 1)))
    errors = [q for q in got if isinstance(q[2], str)]
    for name, f, e in errors[:3]:
        print(f"could not read {name}@{f}: {e}", file=sys.stderr)
    return [r for q in got if not isinstance(q[2], str) for r in q[2]], len(errors)


# ------------------------------------------------------------------ a table from anywhere
COLUMNS = "frame owner side sx sy ex ey wx wy upper fore hx hy turned lean shot".split()
ALSO = dict(shoulderx="sx", shouldery="sy", elbowx="ex", elbowy="ey", wristx="wx", wristy="wy", handx="hx", handy="hy", upperlength="upper", forelength="fore")


def table(path, up=False, size=None):
    """Readings from a CSV file. up: y grows upwards. size: (width, height) of the picture, to see which elbows are inside it."""
    with open(path, newline="", encoding="utf-8-sig") as h:
        lines = [(i, [x.strip() for x in q]) for i, q in enumerate(csv.reader(h), 1) if any(x.strip() for x in q)]
    if not lines:
        raise SystemExit(f"{path} is empty")
    names = COLUMNS[:15]
    try:
        float(lines[0][1][0])
    except ValueError:                                        # the first line has the names
        names = ["".join(x for x in q.lower() if x.isalnum()) for q in lines.pop(0)[1]]
        names = [ALSO.get(q, q) for q in names]
        gone = [q for q in COLUMNS[:11] if q not in names]
        if gone:
            raise SystemExit(f"{path}: there is no column for {', '.join(gone)}. python elbows.py explains the table")
    out, all_ = [], []
    for i, q in lines:
        q = dict(zip(names, q))
        x = {}
        for k in ("frame", *COLUMNS[3:15]):
            try:
                if q.get(k) or k in COLUMNS[:11]:
                    x[k] = float(q.get(k, ""))
            except ValueError:
                raise SystemExit(f"{path}, line {i}: {k} should be a number and is {q.get(k, '')!r}")
        all_.append((i, q, x))
    top = (size[1] if size else max(x[k] for _, _, x in all_ for k in ("sy", "ey", "wy"))) if up else 0                         # from here y is counted downwards
    for i, q, x in all_:
        try:
            p = {j: (x[a + "x"], top - x[a + "y"] if up else x[a + "y"]) for j, a in zip("SEWH", "sewh") if a + "x" in x and a + "y" in x}
            p.setdefault("H", None)
            side = q["side"].upper() if len(q["side"]) == 1 else q["side"].lower()
            v = judge(p["S"], p["E"], p["W"], side, x["upper"], x["fore"], p["H"], x.get("turned", 0.), x.get("lean", 0.))
            ex, ey = p["E"]
            out.append(dict(p, shot=q.get("shot", ""), frame=int(x["frame"]), owner=q["owner"], side=side, v=v, size=x["upper"], long=max(math.dist(p["S"], p["E"]) / x["upper"], math.dist(p["E"], p["W"]) / x["fore"]),
                            seen=not size or (0 <= ex <= size[0] and 0 <= ey <= size[1])))
        except ValueError as e:
            raise SystemExit(f"{path}, line {i}: {e}")
    m = float(np.median([q["long"] for q in out])) if out else 1
    if not .6 < m < 1.25:
        print(f"Look at your lengths: most arms are drawn {m:.1f} times as long as the table says they are. The answers below cannot be trusted before that is right.")
    return out


# ------------------------------------------------------------------ looking at the worst
def sheet(out, got, ground, field, cols=3, w=640):
    """Pictures of the rows, close to the arm, with the skeleton over them. ground(row, region, w): the picture behind it."""
    import cv2
    import look as sheets
    tiles = []
    for q in got:
        h = min(field[1], 5.6 * q["size"], field[0] * 9 / 16)
        x, y = (min(max(0, q["E"][i] - n / 2), max(0, field[i] - n)) for i, n in ((0, h * 16 / 9), (1, h)))
        a, k = ground(q, (x, y, h * 16 / 9, h), w).copy(), w / (h * 16 / 9)
        pt = lambda p: (round(16 * (p[0] - x) * k), round(16 * (p[1] - y) * k))
        line = [pt(q[j]) for j in "SEWH" if q[j]]
        for color, thick in (((255, 255, 255), 7), ((225, 30, 40) if q["v"].word == "impossible" else (240, 120, 0), 3)):
            for b, e in zip(line, line[1:]):
                cv2.line(a, b, e, color, thick, cv2.LINE_AA, 4)
            for p in line[:3]:
                cv2.circle(a, p, 16 * (thick + 2), color, -1, cv2.LINE_AA, 4)
        words, text = f"{q['shot'] + '@' if q['shot'] else ''}{q['frame']} {q['owner']} {q['side']}: {q['v'].word}, {q['v'].why}".split(), [""]
        for t in words:
            if len(text[-1]) + len(t) > w // 9:
                text.append("")
            text[-1] += t + " "
        cv2.rectangle(a, (0, 0), (w, 8 + 17 * len(text)), (20, 14, 22), -1)
        for i, t in enumerate(text):
            cv2.putText(a, t, (5, 17 + 17 * i), cv2.FONT_HERSHEY_SIMPLEX, .45, (255, 238, 150), 1, cv2.LINE_AA)
        tiles.append(a)
    if tiles:
        sheets.join(out, tiles, cols)
    else:
        print(f"nothing to look at, so {out} was not written")


def _painted(q, region, w):
    import film
    return film.frame(film.find(q["shot"]), q["frame"], w, region, paper=False)[0]


def _photo(pattern):
    """The picture of another engine behind the skeleton, or an empty ground."""
    def ground(q, region, w):
        import cv2
        a = np.full((round(w * 9 / 16), w, 3), 205, "u1")
        if pattern:
            im = cv2.imread(pattern % q["frame"])
            if im is None:
                raise SystemExit(f"no picture {pattern % q['frame']}")
            k = w / region[2]
            a = cv2.warpAffine(im, np.array([[k, 0, -region[0] * k], [0, k, -region[1] * k]]), a.shape[1::-1], flags=cv2.INTER_AREA)[:, :, ::-1]
        return a
    return ground


# ------------------------------------------------------------------ arms whose answer is known
S0 = (200, 280)                                               # the shoulder on the viewer's right. Upper arm 205, forearm 200
FRONT = (                                                     # (is it natural?, elbow, wrist, what it is)
    (1, (222, 480), (212, 680), "hanging"), (1, (240, 480), (60, 500), "hand on the belly"), (1, (240, 480), (400, 380), "offers to the side, elbow at the ribs"),
    (1, (262, 470), (222, 280), "hand at the shoulder"), (1, (400, 300), (400, 100), "I surrender"), (1, (320, 440), (180, 560), "hand on the hip"),
    (1, (250, 475), (330, 300), "waves low"), (1, (340, 420), (300, 220), "raised finger"), (1, (330, 140), (200, 20), "hand over the head"),
    (1, (300, 460), (120, 380), "hand on the heart"), (1, (400, 330), (590, 300), "points to the side"), (1, (120, 460), (-40, 360), "arm across the body"),
    (1, (142, 448), (304, 404), "elbow at the ribs, hand held out"),
    (0, (400, 285), (390, 480), "scarecrow"), (0, (400, 270), (230, 380), "upper arm level, forearm folded back down in front of the chest"),
    (0, (390, 200), (560, 310), "raised upper arm, forearm falls outwards"), (0, (330, 120), (510, 40), "above the head and then away from it, flat"),
    (0, (60, 420), (250, 500), "elbow inwards, forearm out and down"), (0, (75, 448), (270, 406), "elbow in front of the chest, forearm back outwards"),
    (0, (0, 300), (0, 500), "across the chest at shoulder height, forearm down at full length"), (0, (20, 190), (200, 100), "across the throat and up outwards"),
    (0, (330, 120), (400, 310), "elbow above the head, forearm down outside"))


def _at(p, deg, n):
    """A point n away from p. 0 is down, 90 to the viewer's right, 180 up."""
    return p[0] + n * math.sin(math.radians(deg)), p[1] + n * math.cos(math.radians(deg))


def cases():
    """(natural?, words in the reason, what it is, everything judge() needs)."""
    out = []
    for good, E, W, what in FRONT:
        out.append((good, "", what, dict(S=S0, E=E, W=W, side="R")))
    E, W = (240, 480), (400, 380)                             # the wrist, on an arm that is natural. Its forearm points to 122 degrees
    fore = math.degrees(math.atan2(W[0] - E[0], W[1] - E[1]))
    for bend, good in ((0, 1), (40, 1), (-68, 1), (74, 0), (-74, 0), (100, 0), (-120, 0)):
        out.append((good, "" if good else "wrist", f"wrist bent by {bend} degrees", dict(S=S0, E=E, W=W, side="R", hand=_at(W, fore + bend, 80))))
    out.append((1, "", "forearm points at us, so the wrist cannot be judged", dict(S=S0, E=(240, 480), W=(262, 440), side="R", hand=(200, 470))))
    for good, words, a, b, what in ((1, "", 0, 8, "hanging"), (1, "", -30, -14, "swings back"), (1, "", 25, 45, "swings forward"), (1, "", 20, 95, "carries a lamp"), (1, "", 80, 95, "points ahead"),
                                    (1, "", 35, 150, "hand at the chin"), (1, "", 160, 172, "reaches up"), (0, "backwards", 0, -60, "forearm backwards"), (0, "backwards", 60, -20, "raised, forearm falls back"),
                                    (0, "", -100, -80, "straight out behind the back"), (0, "backwards", 20, -90, "a chicken's wing")):
        for side in ("near", "far"):                          # side view: upper arm and forearm as angles, 0 hanging, 90 straight ahead
            E = _at(S0, a, 205)
            out.append((good, words, f"from the side, {side} arm: {what}", dict(S=S0, E=E, W=_at(E, b, 200), side=side, turned=90)))
    out += [(1, "", "from the back: hanging", dict(S=S0, E=(222, 480), W=(212, 680), side="R", turned=180)), (1, "", "from the back: raised hand", dict(S=S0, E=(340, 420), W=(400, 230), side="R", turned=180)),
            (0, "comes back out", "from the back: elbow on the spine, forearm back out", dict(S=S0, E=(75, 448), W=(270, 406), side="R", turned=180)),
            (1, "", "turned by 40 degrees: hand on the belly", dict(S=S0, E=(240, 480), W=(60, 500), side="R", turned=-40))]
    lie = lambda p: (-p[1], p[0])                             # turned by 90 degrees clockwise: somebody who lies
    for good, E, W, what in (FRONT[0], FRONT[1], FRONT[18]):
        out.append((good, "", "lying down: " + what, dict(S=lie(S0), E=lie(E), W=lie(W), side="R", lean=90)))
    return out


def test(loud=True):
    """Complaints, as text. Every arm is judged twice, the second time in the mirror and one and a half times as large: the answer has to be the same."""
    bad, n = [], 0
    mirror = lambda p: p and (1920 - 1.5 * p[0], 1.5 * p[1])
    other = dict(L="R", R="L")
    for good, words, what, q in cases():
        v = judge(up=205, fore=200, **q)
        m = judge(up=307.5, fore=300, S=mirror(q["S"]), E=mirror(q["E"]), W=mirror(q["W"]), hand=mirror(q.get("hand")), side=other.get(q["side"], q["side"]), turned=-q.get("turned", 0), lean=-q.get("lean", 0))
        ok, same = (v.word == "natural") == bool(good) and words in v.why, v.word == m.word and v.why == m.why and abs(v.easy - m.easy) + abs(v.hard - m.hard) < 1
        n += 1
        if loud:
            print(f"  {'ok  ' if ok and same else 'BAD '} {what}: {v.word}{', ' + v.why if v.why else ''}{'' if same else f'. In the mirror: {m.word}, {m.why}'}")
        bad += [] if ok and same else [f"{what}: {v.word}" if not ok else f"{what}: not the same in the mirror"]
    if loud:
        print(f"{'FAILED: ' + str(len(bad)) if bad else 'all right'}, {n} arms, each also in the mirror")
    return bad


def main(a):
    opt = dict(v.split("=", 1) for v in a[1:] if "=" in v)
    what = [v for v in a[1:] if "=" not in v]
    if a[:1] == ["test"]:
        return int(bool(test()))
    if a[:1] not in (["read"], ["table"]) or len(what) != 1:
        raise SystemExit(__doc__)
    errors, step = 0, int(opt.get("every", 1))
    if a[0] == "read":
        from style import FIELD as field
        got, errors = read(what[0], step, int(opt.get("hands", 2)))
        ground = _painted
    else:
        size = tuple(int(v) for v in opt["size"].split("x")) if "size" in opt else None
        got = [q for q in table(what[0], opt.get("y") == "up", size) if q["frame"] % step == 0]
        ground = _photo(opt.get("pictures"))
        field = size
    bad = rows(got, step)
    code = report(bad, got, opt.get("save"))
    if errors:
        print(f"{errors} frames do not draw and were not read")
    if "sheet" in opt:
        if not field:                                         # nobody said how large the picture is
            field = tuple(max(p[i] for q in got for p in (q["S"], q["E"], q["W"])) + 200 for i in (0, 1))
        sheet(opt["sheet"], bad[:int(opt.get("worst", 12))], ground, field)
    return max(code, int(errors > 0))


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
