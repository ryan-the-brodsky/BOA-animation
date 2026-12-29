#!/usr/bin/env python3
"""register: what is in the film, by name. Everything that a storyboard declares gets one row for each shot: what it is, whose it is, who draws it, where it stands in the ONE place, and how much of it one really
sees, how large and for how long. The checks take their list from here and do not look for things in pictures: what is declared has to be seen or explained, so nothing passes because a program did not find it.

    register.py FILM [SHOT ...]      the register, in words

    rows(M, "104")                   -> [{"id": "ben", "kind": "person", "by": "stage", "where": {...}, "there": [first, stop], "seen": {...}, "parts": {...}, "row": {...}}, ...]
    kind      person, thing, effect, furniture, place. What each has to say about itself, and what can go wrong with it: assets/elements.json
    by        who draws it: "stage" (a cast file and a chart: the arms are known), "people/guest.py" (code of your own), "things/cup.py", "a stand-in"
    where     place (the real one: a bus stop is one place, in however many paintings), painting, hour, plan (does the painting come from a floor plan?), frame (what the camera sees of it at the beginning), spot (a point of the painting), at (metres on the floor plan, the
              same in every painting of it, or None)
    spots     the same two for its first and its last picture, of somebody who walks or a thing that is moved: [{"spot", "at"}, {"spot", "at"}]. For people the middle between the feet
    seen      share (of itself, at its best moment), large (its longer side against the height of the picture, at that moment), first, stop (pictures between which one sees a good piece of it), box (in a picture 1920 wide), by (who lies over it, and
              how much), cut (how much of it lies outside the picture)
    touches   of a person: whose edge lies just on the face, by chance: [{"what", "share" of the face, "at" picture, "weight"}]
    trunk     of a drawing of your own: how far inside the trunk each arm begins, in heads. undrawn: arms that are told and under which nothing is drawn
    bare      of a person: where an arm is told and the finished figure has no paint: {"left arm": .4}, so much of the way from the shoulder to the wrist in one piece. Measured on the paint and not on what the drawing says about itself. A film with a
              machine of its own gives the paint instead: "alone": the file of a grey picture of the whole frame, white where this person alone is painted
    held      by whom a thing is held or worn; worn: "rose hair"
    writing   of a thing with letters on it: how high they are, against the height of the picture
    patches   of a person: something see-through with a hard edge lies on them: a beam, a veil, a shadow that does not bend over a body. [{"what", "long" (the edge, in heads), "at" picture}]
    parts     what a drawing says about its arms: {"left arm": {"begins", "bends", "ends"} or None if one does not see it, ...} in pixels of a picture 1920 wide, at the best moment. {}: known, but not to be seen here. None: nobody has said it
              and about its hands: {"left hand": {"box": in a picture 1920 wide, "mask": a small grey picture of the hand alone in which each value is a word (skin, shade, drawn line, nail, shine, what it holds: stylekit/handforms.py),
              "kind": what it does, "seen": "back" or "palm", "wrist" and "joints" in points of the mask, as far as they are known, "posed": true if it is inked over the bones of a posed body: then the ruler only remarks}}. The people of the stage say nothing about theirs: those are cut out of a solid

A film with a machine of its own writes these rows itself: FILM/register/SHOT.json, a list with the same fields, the masks beside it. As soon as there is a folder FILM/register, the gates visible, world, itself, chance, patches, limbs, handform and unfound run on it.
What such a register does not say counts as open, never as passed: "touches": [] and "patches": [] are answers (somebody has looked, there is none), a field that is missing is none. A point of an arm outside the picture is "outside", one behind something "covered".
Is there nothing to be asked in this film? FILM/line.json, "off", with the reason. The places of heads, throats, arms and hands go into FILM/joints.json (scripts/swarm.py says how): with them the checkers of arms, hands and necks look at such a film as well.
No floor plan: lay the shots of a room on one another by the parts of it that two of them show. The row of the place then says "where": {"place", "flat": true, "frame": [x0, y0, x1, y1]}, what this shot shows of that one flat picture,
in metres, and everybody has "at" in it. So the gate world still knows who has gone and what has moved.
"id" and "kind" are needed; without "where": {"place", "at"} nobody knows whether somebody jumps, without "parts" nobody knows an arm, and both are said."""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import fcntl
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
from material import Material, Wrong, read, sha, write
from night.plan import metres, seen_at

OUT = .5                                                       # the pictures are painted in half size: a cup in a wide picture is still thirty points high
GOOD = .25                                                     # a good piece of something: so much of it is not covered
TOUCH = .002, .10                                              # so much of a face under the edge of something else is neither beside it nor before it
THIN = {"smoke", "steam", "flame", "fire", "dust", "rain", "snow", "splash", "sparks", "bits", "leaves", "gust", "iris"}      # one sees through these by nature, and they have edges
PATCH = .5                                                     # heads: so long an edge across somebody is seen
TIMES = 9                                                      # moments of a shot, besides those at which something comes, goes or changes
SHOULDER, NEAR = .15, .04                                      # of the way from shoulder to wrist: where the arm has surely left the trunk; so far beside the line paint still counts
FINE = 420                                                     # points: so large is the small picture of a hand


def _name(q):
    """Of which element is this item of the picture a part? (kind, id)"""
    from night import film
    if isinstance(q, film.Person):
        return "person", q.who
    if isinstance(q, (film.Front, film.Feet, film.Furniture)):
        return ("furniture", f"what {q.person.who} sits or lies on") if isinstance(q, film.Furniture) else ("person", q.person.who) if isinstance(q, film.Front) else (None, None)      # the shadow of a foot is nobody
    if isinstance(q, (film.Thing, film.Behind, film.Nearer)):
        return "thing", (q if isinstance(q, film.Thing) else q.thing).name
    if isinstance(q, film.Fx):
        return "effect", q.effect.name
    return "place", getattr(q, "name", "place")


def _inside(d):
    """Of a drawing of your own with c.arm: how far inside its trunk does each arm begin, in heads? {"left arm": .1}"""
    import cv2
    import skia as sk
    trunk = [o.path for o in d.ops if o.part == "body" and o.kind == "fill" and o.path is not None]
    if not trunk or not d.places.get("arms"):
        return {}
    k, b = 60 / d.head, d.box
    im = sk.Surface(int(b.width() * k) + 9, int(b.height() * k) + 9)
    c = im.getCanvas()
    c.translate(4 - b.left() * k, 4 - b.top() * k)
    c.scale(k, k)
    for q in trunk:
        c.drawPath(q, sk.Paint(Color=0xffffffff))
    deep = cv2.distanceTransform((im.toarray()[..., 3] > 127).astype(np.uint8), cv2.DIST_L2, 5) / 60
    H, W = deep.shape
    at = lambda v: deep[int(np.clip((v[1] - b.top()) * k + 4, 0, H - 1)), int(np.clip((v[0] - b.left()) * k + 4, 0, W - 1))]
    return {f"{n} arm": round(float(at(a["shoulder"])), 2) for n, a in d.places["arms"].items() if a}


def gap(painted, a):
    """How much of the way shoulder, elbow, wrist lies in one piece without paint, 0 to 1. painted: a point -> is something there, None = outside the picture. A drawing that has lost its sleeve still says where the sleeve was; the paint does not."""
    P = [np.array(a[j], float) for j in ("shoulder", "elbow", "wrist")]
    long = [float(np.hypot(*(q - p))) for p, q in zip(P, P[1:])]
    if sum(long) < 1e-6:
        return 0.
    n, run, most = 60, 0, 0
    for i in range(int(SHOULDER * n), n + 1):                  # the shoulder itself lies in the trunk
        t = i / n * sum(long)
        p = P[0] + (P[1] - P[0]) * t / long[0] if t <= long[0] and long[0] else P[1] + (P[2] - P[1]) * (t - long[0]) / max(1e-6, long[1])
        near = [painted(p + sum(long) * NEAR * np.array(v)) for v in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))]      # a joint may lie a little beside its sleeve
        run = run + 1 if near[0] is not None and not any(near) else 0
        most = max(most, run)
    return round(most / n, 2)


def _bare(d, inside):
    """Of a drawing of your own with c.arm: the whole figure is painted once by itself, as it is seen, and asked whether there is anything between shoulder and wrist. An arm that lies before the own body has paint under it in any case:
    there this measure sees nothing. inside: does this point of the drawing lie in the picture?"""
    import skia as sk
    from night import drawing
    arms = {n: a for n, a in (d.places.get("arms") or {}).items() if a}
    if not arms:
        return {}
    X = np.array([a[j] for a in arms.values() for j in ("shoulder", "elbow", "wrist")], float)
    lo, k = X.min(0) - .5 * d.head, 60 / d.head
    w, h = ((X.max(0) + .5 * d.head - lo) * k).astype(int) + 1
    im = sk.Surface(int(w), int(h))
    c = im.getCanvas()
    c.scale(k, k)
    c.translate(*(-lo).tolist())
    drawing.play(c, [*d.ops, *d.front])
    A = im.toarray()[..., 3] > 127

    def painted(p):
        x, y = ((p - lo) * k).astype(int)
        return None if not inside(p) else bool(0 <= x < w and 0 <= y < h and A[y, x])
    return {f"{n} arm": gap(painted, a) for n, a in arms.items()}


def _alone(home, r):
    """The same for the register of a film with a machine of its own, out of the picture of this person alone that it names"""
    im = cv2.imread(str(home / str(r["alone"])), cv2.IMREAD_GRAYSCALE)
    if im is None:
        raise Wrong(f"the register names the picture {r['alone']} of {r['id']} alone, and it is not there")
    k = im.shape[1] / 1920

    def painted(p):
        x, y = (np.asarray(p) * k).astype(int)
        return bool(im[y, x] > 127) if 0 <= x < im.shape[1] and 0 <= y < im.shape[0] else None
    return {n: gap(painted, dict(shoulder=a["begins"], elbow=a["bends"], wrist=a["ends"])) for n, a in (r.get("parts") or {}).items() if n.endswith("arm") and a and not any(a.get(x) is None or isinstance(a[x], str) for x in ("begins", "bends", "ends"))}


def _hands(d, spot, k, file):
    """The hands of a drawing of your own that were drawn under `with c.hand(...)`: {"left hand": {...}}. Every shape of it becomes a word by its colour: the large one on which the wrist and the knuckles lie is the skin, a much darker one a line, a darker one shade, a lighter one
    shine or, if it is redder, a nail; any other colour is what the hand holds. spot: a point of the drawing -> the picture 1920 wide, k: how large one unit is there."""
    import skia as sk
    from night import drawing
    out = {}
    for h in d.places.get("hands", ()):
        key = f"{h['arm']} hand"
        mine = [o for o in [*d.ops, *d.front] if o.block == d.places.get("drawn", {}).get(key) and o.kind == "fill" and o.path is not None]
        if not mine:                                           # named, and nothing is drawn under that name
            out[key] = {"box": None, "mask": None, "kind": h.get("kind"), "seen": h["side"], "wrist": None, "joints": {}, "painted": any(o.kind == "image" for o in d.ops)}
            continue
        area = lambda o: sum(abs(float(np.dot(q[:, 0], np.roll(q[:, 1], 1)) - np.dot(q[:, 1], np.roll(q[:, 0], 1)))) / 2 for q in drawing.outlines(o.path, 40.))
        lab = lambda o: cv2.cvtColor(np.float32([[[(o.paint.getColor() >> n & 255) / 255 for n in (16, 8, 0)]]]), cv2.COLOR_RGB2Lab)[0, 0]
        known = [p for p in (h.get("wrist"), *(P[0] for P in (h.get("joints") or {}).values() if P)) if p is not None]
        on_it = [o for o in mine if sum(o.path.contains(float(p[0]), float(p[1])) for p in known) > len(known) / 2]      # a thing in the hand may be larger than the hand
        large = max(map(area, on_it or mine))
        skin = lab([o for o in on_it or mine if area(o) > .5 * large][-1])      # the uppermost of the large ones: under it may lie the same shape in the colour of the line
        boxes = [o.path.computeTightBounds() for o in mine]
        x0, y0, x1, y1 = min(b.left() for b in boxes), min(b.top() for b in boxes), max(b.right() for b in boxes), max(b.bottom() for b in boxes)
        z = FINE / max(1e-6, x1 - x0, y1 - y0)
        im = sk.Surface(int((x1 - x0) * z) + 12, int((y1 - y0) * z) + 12)
        c = im.getCanvas()
        c.translate(6 - x0 * z, 6 - y0 * z)
        c.scale(z, z)
        for o in mine:
            v = lab(o) - skin
            hue = float(np.hypot(v[1], v[2]))
            word = 255 if abs(v[0]) < 3 and hue < 6 else 120 if v[0] < -34 else 30 if hue > 34 else 200 if v[0] < 0 and v[1] - v[2] < 30 else 90 if v[1] > 5 else 60
            n = c.save()
            drawing.cut(c, o.clips)
            c.drawPath(o.path, sk.Paint(Color=sk.ColorSetRGB(word, word, word)))
            c.restoreToCount(n)
        a = im.toarray()
        file.parent.mkdir(parents=True, exist_ok=True)
        mask = file.with_name(f"{file.name} {key}.png".replace(" ", "-"))
        cv2.imwrite(str(mask), np.where(a[..., 3] > 127, a[..., 0], 0).astype(np.uint8))
        on = lambda p: None if p is None else [round(float((p[0] - x0) * z + 6), 1), round(float((p[1] - y0) * z + 6), 1)]
        C = [spot(q) for q in ((x0, y0), (x1, y0), (x0, y1), (x1, y1))]
        out[key] = {"box": [round(min(q[0] for q in C)), round(min(q[1] for q in C)), round(max(q[0] for q in C)), round(max(q[1] for q in C))], "mask": str(mask), "kind": h.get("kind"), "seen": h["side"], "wrist": on(h.get("wrist")),
                    "joints": {f: [on(p) for p in P] for f, P in (h.get("joints") or {}).items()}, "large": round(max(x1 - x0, y1 - y0) * k, 1)}
    return out


def _rows(M, name):
    from night import checks, film
    s = M.machine.shot(name)
    s.arrange(OUT)
    H, W = round(M.machine.h * OUT), round(M.machine.w * OUT)
    who, made = [_name(q) for q in s.items], (s.place.told.get("made") or {})
    known, masks = {}, {}

    def alpha(i, f):
        q = s.items[i]
        k = i, q.key(f), round(s.camera.u(f), 4) if s.camera.moves else 0
        if k not in masks:
            masks[k] = s.picture(f, OUT, [q]).toarray()[..., 3]
        return masks[k]

    def mask(i, f):
        return alpha(i, f) > 127

    def there(row, *names):
        a = max([int(row[n]) for n in names[:1] if isinstance(row.get(n), (int, float))], default=0)
        z = min([int(row[n]) for n in names[1:] if isinstance(row.get(n), (int, float))], default=s.n)
        return [max(0, a), min(s.n, z)]

    def point(spot, up=0.):
        return {"spot": [round(float(v), 1) for v in spot] if spot is not None else None, "at": metres(s.place.told, *spot, up) if spot is not None else None}

    def back(q):                                               # a point of the first picture -> a point of the painting
        return (q[0] - s.camera.w / 2) / s.camera.k + s.camera.x, (q[1] - s.camera.h / 2) / s.camera.k + s.camera.y

    def add(kind, id_, by_, spans, row, spot, up=0.):
        e = known.setdefault((kind, id_), {"id": id_, "kind": kind, "by": by_, "there": [s.n, 0], "row": row, "rows": 0, "spans": [],
                                           "where": {"place": M.shot(name)["room"], "painting": s.place.name, "hour": made.get("hour"), "plan": bool(made.get("camera")), "frame": [round(float(v)) for q in ((0, 0), (s.film.w, s.film.h)) for v in back(q)], **point(spot, up)}})
        e["rows"] += 1
        e["spans"].append(spans)
        e["there"] = [min(e["there"][0], spans[0]), max(e["there"][1], spans[1])]
        return e
    for p in s.persons:
        if p.row.get("only_things"):
            continue
        taken = isinstance(p, film.Taken)
        code = not taken or film.by.is_by(p.told)
        spot = p.row.get("stands")
        if spot is None and not taken and (feet := p.first[0].places.get("feet")) is not None:      # a held drawing is laid by its head: where are its feet in the painting?
            q = p.matrix(p.first[0]).mapXY(*map(float, np.mean(feet, 0)))
            spot = back((q.x(), q.y()))
        e = add("person", p.who, "a stand-in" if p.row.get("wanted") else f"people/{p.whole.get('by') or p.name if taken and code else p.name}.py" if code else "stage", there(p.row, "enters", "leaves"), p.row, spot)
        e["take"], (a, z) = p.row.get("take"), e["spans"][-1]
        e["twice"] = e.get("twice", False) or any(a < z_ and a_ < z for a_, z_ in e["spans"][:-1])
        if taken and z > a and (feet := [p.at_frame("feet", f) for f in (a, z - 1)]) and all(feet):
            ends = [point(back(np.mean(v, 0))) for v in feet]
            e["spots"] = [e["spots"][0] if e.get("spots") and a >= e["spans"][0][0] and len(e["spans"]) > 1 else ends[0], ends[1]]
        if not taken:
            d = p.first[0]
            e["trunk"], mine = _inside(d), {o.block for o in [*d.ops, *d.front]}
            on, cam_ = p.matrix(d), s.camera.matrix(p.away, s.camera.u((a + z) // 2))
            inside = lambda v: (lambda q: 0 < q.x() < M.machine.w and 0 < q.y() < M.machine.h)((lambda q: cam_.mapXY(q.x(), q.y()))(on.mapXY(float(v[0]), float(v[1]))))
            e["bare"] = _bare(d, inside)
            e["undrawn"] = [n for n, a in d.places.get("arms", {}).items() if a and d.places.get("drawn", {}).get(n) not in mine]
    for t in s.things:
        who_ = t.holder or getattr(t, "wearer", None)          # in a hand, or on a head
        spot = None if who_ else t.base(min(max(int(t.row.get("from", 0)), 0), s.n - 1))
        e = add("thing", t.name, f"things/{t.row['thing']}", there(t.row, "from", "until"), t.row, spot, float((s.place.told.get("high") or {}).get(t.row.get("on"), 0) or 0))
        e["held"] = sorted({*e.get("held", ()), *([who_.who] if who_ else ())})
        if t.row.get("worn"):
            e["worn"] = t.row["worn"]
        if letters := [abs(o.matrix.getScaleY()) * o.what[1].getSize() * t.unit * s.camera.matrix(t.away, 0).getScaleY() / M.machine.h for o in t.first.ops if o.kind == "text"]:
            e["writing"] = round(min(letters), 4)
        if not who_:
            up, (a, z) = float((s.place.told.get("high") or {}).get(t.row.get("on"), 0) or 0), e["spans"][-1]
            e["spots"] = [e["spots"][0] if e.get("spots") else point(t.base(a), up), point(t.base(max(a, z - 1)), up)]
    for i, q in enumerate(s.row.get("effects", ())):
        a = int(q.get("from", 0))
        add("effect", q["effect"], "the film machine", [a, min(s.n, a + int(q["frames"])) if q.get("frames") else s.n], q, None)
    for kind, id_ in who:
        if kind and (kind, id_) not in known:                  # furniture of a take, the layers of a place, the rain that falls in it
            add(kind, id_, "stage" if kind == "furniture" else f"places/{s.place.name}", [0, s.n], {}, None)
    F = sorted({f for f in [*np.linspace(0, s.n - 1, TIMES).round(), *(v for e in known.values() for a, z in e["spans"] for v in (a, a + 2, (a + z) // 2, z - 1))] if 0 <= f < s.n})
    best, visible, touch, patch = {}, {k: [] for k in known}, {}, {}
    heads = lambda f: {p.who: (*checks.head_of(s, p, f), checks.reach(p, f)[1]) for p in s.persons if p.there(f) and not p.row.get("only_things")}
    for f in map(int, F):
        top, owner, whole, clear = np.full((H, W), -1, np.int16), np.full((H, W), -1, np.int16), {}, {}
        keys = list(known)
        for i, k in enumerate(who):
            if k[0] is None or not (m := alpha(i, f) > 24).any():      # a beam of light is there too, although one sees through it
                continue
            whole[k] = whole[k] | m if k in whole else m
            top[mask(i, f)], owner[mask(i, f)] = i, keys.index(k)
        for i, k in enumerate(who):
            if k in whole:
                m = (alpha(i, f) > 24) & (top <= i)
                clear[k] = clear[k] | m if k in clear else m
        for t in s.things:                                     # what its own hand or the counter hides counts as hidden, not as not there
            if t.seen(f):
                keep, t.hidden = t.hidden, lambda f_: None
                try:
                    whole["thing", t.name] = whole.get(("thing", t.name), False) | (s.picture(f, OUT, [t]).toarray()[..., 3] > 127)
                finally:
                    t.hidden = keep
        for w, (x, y, big, down) in heads(f).items():          # whose edge lies just on a face? The face without the hair: from the brow to the chin
            if ("person", w) not in whole or big * OUT < 24:
                continue
            face = checks.ellipse((H, W), x * OUT, (y + .12 * big) * OUT, .27 * big * OUT, max(.2, down - .1) * big * OUT)
            for j in np.unique(owner[face]):
                k = keys[j] if j >= 0 else None
                if k is None or k == ("person", w) or k[0] in ("place", "effect", "furniture") or w in known[k].get("held", ()):
                    continue
                part = float((owner[face] == j).mean())
                if TOUCH[0] < part < TOUCH[1] and part < touch.get((w, k[1]), {"share": 9})["share"]:
                    touch[w, k[1]] = {"what": k[1], "share": round(part, 4), "at": f, "weight": 2 if k[0] == "thing" else 1}
        for i, k in enumerate(who):                            # something see-through before somebody, with an edge like a ruler
            if k[0] not in ("place", "effect", "thing") or k[1] in THIN or known.get(k, {}).get("held"):
                continue
            a = alpha(i, f)
            area = cv2.dilate(cv2.erode(((a > 10) & (a < 230)).astype(np.uint8), np.ones((5, 5), np.uint8)), np.ones((11, 11), np.uint8)) > 0
            if not area.any():                                 # solid: only its edge is soft, as every painted edge is
                continue
            for j in range(i + 1, len(who)):                   # what is painted after it lies over it: an arm on the table over the shadow of a cup
                area &= alpha(j, f) < 128
            a = a.astype(np.int16)
            step = np.zeros((H, W), bool)
            step[:, 1:-1] |= (np.abs(a[:, 2:] - a[:, :-2]) > 14) & (np.maximum(a[:, 2:], a[:, :-2]) < 230)
            step[1:-1] |= (np.abs(a[2:] - a[:-2]) > 14) & (np.maximum(a[2:], a[:-2]) < 230)
            step &= area
            for p in s.persons:
                if s.items[i].order > p.order and ("person", p.who) in whole and k != ("person", p.who):
                    long = float((step & (owner == keys.index(("person", p.who)))).sum() / 2 / (p.size * OUT))
                    if long > PATCH and long > patch.get((p.who, k[1]), {"long": 0})["long"]:
                        patch[p.who, k[1]] = {"what": k[1], "long": round(long, 1), "at": f}
        for k, e in known.items():
            if k[0] == "place":
                continue
            m = whole.get(k)
            if m is None or not m.any():
                visible[k].append((f, 0.))
                continue
            seen = m & clear.get(k, False)
            share, inside = seen.sum() / m.sum(), 1.
            boxes = [t.box(f) for t in s.things if t.name == k[1] and t.seen(f)] if k[0] == "thing" else []
            for b in boxes:                                    # how much of it lies outside the picture
                part = max(0, min(b.right(), s.film.w) - max(b.left(), 0)) * max(0, min(b.bottom(), s.film.h) - max(b.top(), 0))
                inside = min(inside, part / max(1e-6, b.width() * b.height()))
            visible[k].append((f, float(share * inside)))
            if share * inside >= best.get(k, (-1,))[0]:
                ys, xs = np.nonzero(seen if seen.any() else m)
                over = {keys[j][1]: round(float((owner[m] == j).sum() / m.sum()), 2) for j in np.unique(owner[m]) if j >= 0 and keys[j] != k}
                best[k] = float(share * inside), f, [int(v / OUT) for v in (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)], {a: v for a, v in over.items() if v > .04}, round(1 - inside, 2)
    J, out = {}, []
    for k, e in known.items():
        share, f, box, over, cut = best.get(k, (0., e["there"][0], None, {}, 0.))
        if k[0] == "thing" and not box:                        # it lies outside the picture altogether
            cut = 1.
        good = [g for g, v in visible[k] if v >= GOOD]
        e["seen"] = {} if k[0] == "place" else {"share": round(share, 2), "at": f, "large": round(max(box[3] - box[1], box[2] - box[0]) / M.machine.h, 3) if box else 0., "first": min(good, default=None), "stop": max(good, default=-1) + 1, "box": box and [round(v * 1920 / M.machine.w) for v in box], "by": over, "cut": cut}
        e["parts"] = None
        if k[0] == "person":
            J[f] = J.get(f) or M.people(name, f)
            q = J[f].get(k[1])
            e["parts"] = {f"{n} arm": a and dict(begins=a["shoulder"], bends=a["elbow"], ends=a["wrist"]) for n, a in {**{n: q["joints"].get(n) for n in ("left", "right")}, **q.get("others", {})}.items()} if q else {} if e.get("take") else None      # of a take they are known, only too small here or outside
            for p in s.persons:                                # a drawing of your own may name its hands, too
                if p.who == k[1] and not isinstance(p, film.Taken) and p.there(f) and p.first[0].places.get("hands"):
                    d, m, on, w = p.first[0], s.camera.matrix(p.away, s.camera.u(f)), p.matrix(p.first[0]), 1920 / M.machine.w
                    spot = lambda v: (lambda a: (lambda b: (b.x() * w, b.y() * w))(m.mapXY(a.x(), a.y())))(on.mapXY(float(v[0]), float(v[1])))
                    e["parts"] = {**(e["parts"] or {}), **_hands(d, spot, float(np.hypot(*np.subtract(spot((1, 0)), spot((0, 0))))), M.out / "register" / f"{name} {k[1]}")}
            e["wears"] = (q or {}).get("wears")
            e["touches"], e["patches"] = [q for (w, _), q in touch.items() if w == k[1]], [q for (w, _), q in patch.items() if w == k[1]]
        e.pop("spans")
        out.append(e)
    s.forget()
    return out


def rows(M, name):
    """The rows of one shot, kept as long as nothing in the shot changes."""
    f = M.out / "register" / f"{name}.json"
    if not M.made:                                             # the film has a machine of its own, or somebody has read it out of the pictures
        n = M.shot(name)["n"]
        return [{"by": "", "there": [0, n], "row": {}, "rows": 1, "held": [], "parts": None, "seen": {}, **r, **({"bare": _alone(M.home, r)} if r.get("alone") else {}), "where": {"place": M.shot(name)["room"] or "", "painting": "", "at": None, **(r.get("where") or {})}} for r in read(M.home / "register" / f"{name}.json") or ()]
    if str(name) not in {str(q.get("shot")) for q in (read(M.home / "film.json") or {}).get("shots", ())}:
        return []                                              # the storyboard is newer than the table (gate "table"): nothing is laid out yet
    stamp = sha(M._shot_print(M.shot(name)), Path(__file__).read_text(encoding="utf-8"))
    if (kept := read(f) or {}).get("print") != stamp:
        f.parent.mkdir(parents=True, exist_ok=True)
        with open(f.with_suffix(".lock"), "w") as key:         # several checks want the same shot at once: one works it out, the others wait and read
            fcntl.flock(key, fcntl.LOCK_EX)
            if (kept := read(f) or {}).get("print") != stamp:
                kept = {"print": stamp, "rows": _rows(M, str(name))}
                write(f, kept)
    return kept["rows"]


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1].startswith("-"):
        sys.exit(print(__doc__) or 2)
    try:
        m = Material(sys.argv[1])
        for shot in sys.argv[2:] or [s["shot"] for s in m.shots()]:
            print(f"\n{shot}  {m.shot(shot)['place']}")
            for r in rows(m, shot):
                if r["kind"] == "place":
                    continue
                q, w = r["seen"], r["where"]
                print(f"  {r['kind']:9} {r['id']:16} {r['by']:20} {'at ' + ', '.join(f'{v:g} m' for v in w['at']) if w['at'] else 'at ' + ', '.join(f'{v:g}' for v in w['spot']) + ' of ' + w['painting'] if w['spot'] else '':28}"
                      f" pictures {r['there'][0]} to {r['there'][1]}, seen {100 * q['share']:.0f} %, {100 * q['large']:.0f} % large" + (f", under {', '.join(f'{a} {100 * v:.0f} %' for a, v in q['by'].items())}" if q["by"] else "")
                      + (f", {100 * q['cut']:.0f} % outside" if q["cut"] else "") + ("" if r["kind"] != "person" else ", NOBODY KNOWS WHERE ITS ARMS ARE" if r["parts"] is None else ", arms known"))
    except Wrong as e:
        sys.exit(print(f"CANNOT RUN: {e}") or 2)
