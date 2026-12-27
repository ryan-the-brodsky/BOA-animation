"""From a posed body to a finished drawing that the film machine can keep: the person file (cast/WHO.json) goes in, for each picture a list of painted shapes comes out.

    w = Wearer(look, body, pose, skin, view, eye)      pose(t) -> (G, P), skin(t) -> corners of the body; t in pictures
    w.at(t)                                            one after the other, never backwards: cloth and hair need the past

The drawing itself is made by wardrobe.py (clothes, hair, face; the words of the person file stand there), wear.py (how cloth and hair swing) and ink.py (line and shade). This file only translates."""
import gzip
import hashlib
import json
import os
import re
import time
from pathlib import Path

import numpy as np
import skia as sk
import ink
import wardrobe

TIGHT = 3.                                                     # points of the drawing for one point of the take: a head of 110 points is drawn 330 high


NOT_YET = ()      # garments that the wardrobe knows and still draws with faults. Take a word out when its drawings are good from all sides


class Missing(Exception):
    """A garment that nobody has sewn yet."""


_people = {}


def person(look, body):
    """(outfit, skin): what never changes. Made once for each person."""
    k = json.dumps(look, sort_keys=True), id(body)
    if k not in _people:
        for w in NOT_YET:
            if look.get(w) or any(isinstance(v, dict) and v.get("kind") == w for v in look.values()):
                raise Missing(f"the wardrobe cannot make this well yet: {w}. Choose something else in the cast file: trousers, shorts, a shirt, a blouse, a pullover, a tshirt")
        if isinstance(look.get("belt"), dict):
            look = {**look, "belt": look["belt"].get("colour", "3a302c")}
        try:
            _people[k] = wardrobe.person(look, body)
        except AttributeError as e:                            # a garment that nobody has sewn yet
            what = re.findall(r"'Outfit' object has no attribute '(\w+)'", str(e))
            if not what:
                raise
            raise Missing(f"the wardrobe cannot make this yet: {what[0]}. Choose something else in the cast file, for example trousers, a shirt or a pullover")
    return _people[k]


class Wearer:
    def __init__(self, look, body, pose, skin, cam, scale=TIGHT, side="left"):
        """cam: the camera of the take (plain.camera), a head has 110 points in it. side: where the light comes from in the picture. It stands high and near the lens, so most of a person is lit and the shade is one calm shape."""
        light = np.array(cam["right"]) * (-.55 if side == "left" else .55) - np.array(cam["fwd"]) * .62 + np.array([0, 0, .80])
        self.outfit, self.skin = person(look, body)
        self.states, self.held = {}, {}
        self.things = lambda t: {}                             # what is in the hands on picture t: holds.held(person)
        eye = np.array(cam["at"], float)
        self.cloth = wardrobe.Dressed(self.outfit, pose, skin)
        self.view = ink.View(eye, cam["right"], cam["up"], cam["fwd"], cam["f"], 0, 0)
        self.scale, self.light, self.middle = scale, light, (cam["W"] // 2, cam["H"] // 2)      # drawn round the middle: a take that becomes wider keeps its drawings
        self.name = hashlib.sha1(json.dumps([engine(), look, scale, side, [np.round(np.asarray(cam[q], float), 5).tolist() for q in ("at", "right", "up", "fwd", "f")]], sort_keys=True).encode() + np.round(body.V, 5).tobytes())

    def ahead(self, times):
        """All drawings of a movement are looked at before the first one is drawn, so that the shade can stay on the cloth (steady.py)."""
        import steady
        self.states = {t: self.cloth.to(t) for t in sorted(times)}
        rows = []
        for t in sorted(times):
            q = self.view(np.concatenate([x for n, x in self.states[t].items() if n not in ("G", "P")]))[:, :2]
            lo, hi, k = np.floor(q.min(0)) - 12, np.ceil(q.max(0)) + 12, self.scale
            rows.append(wardrobe.draw(self.skin, self.states[t], self.view.scaled(k, lo[0], lo[1]), *(int(v) for v in (hi - lo) * k), k * .62, {}, sun=self.light, only="light"))
        self.held = steady.settle(sorted(times), rows)

    def ask(self, t, face={}):
        """(name, draw): the name is made from everything one can see in the drawing (pose, cloth, hair, person, light, version of the engine), draw() makes it. Ask one after the other, never backwards."""
        st, held, things, name = self.states[t] if t in self.states else self.cloth.to(t), self.held.get(t), self.things(t), self.name.copy()
        for side in sorted(things):
            q = things[side]
            name.update(side.encode() + np.round(np.r_[q["at"], q["sheet"]] if "sheet" in q else np.r_[q["at"], q["axis"], q["wide"], q["deep"]], 4).tobytes())
        for k in sorted(held or ()):
            name.update(k.encode() + np.round(held[k], 2).astype("f2").tobytes())
        for k in sorted(st):
            for q in ([st[k]] if isinstance(st[k], np.ndarray) else [st[k][j] for j in sorted(st[k])]):
                name.update(np.round(np.asarray(q, float), 4).tobytes())
        name.update(json.dumps(face, sort_keys=True).encode())
        return name.hexdigest()[:24], lambda: self.draw(st, face, held, things)

    def at(self, t, face={}):
        return moved(self.ask(t, face)[1](), *self.middle)

    def draw(self, st, face={}, held=None, things={}):
        k = self.scale
        q = self.view(np.concatenate([x for n, x in st.items() if n not in ("G", "P")]))[:, :2]
        lo, hi = np.floor(q.min(0)) - 12, np.ceil(q.max(0)) + 12
        W, H = (int(v) for v in (hi - lo) * k)
        view = self.view.scaled(k, lo[0], lo[1])
        paint = wardrobe.draw(self.skin, st, view, W, H, k * .62, face, sun=self.light, held=held)
        return self.keep(paint, st, lo, k, things)

    def keep(self, paint, st, lo, k, things={}):
        """The painted shapes in the points of the take, each with the name of its part. Paths as text, so a take is a file."""
        m = sk.Matrix()
        m.setScale(1 / k, 1 / k)
        m.postTranslate(float(lo[0]), float(lo[1]))
        texts, number, ops, shade = [], {}, [], []

        def text(p):
            q = sk.Path(p)
            q.transform(m)
            s = _svg(q)
            if s not in number:
                number[s] = len(texts)
                texts.append(s)
            return number[s]
        def add(part, q, inside=None):
            """inside: only this region of the sheet (a hand that is held in front of what usually covers it)."""
            if q[0] == "group":
                return [add(names.get(id(r), "body"), r, q[1]) for r in q[2]]
            clip, shape, rest = (None, q[1], q[2:]) if q[0] in ("fill", "line") else (q[1], q[2], q[3:])
            if inside is not None:
                clip = inside if clip is None else sk.Op(clip, inside, sk.PathOp.kIntersect_PathOp) or inside
            clip = None if clip is None else text(clip)
            if id(q) in paint.sheet.tint:
                shade.append([paint.sheet.tint[id(q)], len(ops)])
            if q[0] in ("fill", "clip"):
                ops.append([part, "fill", clip, text(shape), rest[0], 0])
            else:
                ops.append([part, "line", clip, text(shape), rest[1] if len(rest) > 1 else ink.INK, round(float(rest[0]) / k, 2)])
        names = {k: "arm" + (v[5] if v[5:6] in ("L", "R") else "R") if v.startswith("thing") else v for k, v in paint.sheet.names.items()}      # what is in a hand goes with the arm
        for q in paint.ops:
            if q[0] == "bent":                                 # what changes with the face lies in the pile where the head lies, a mouth over its beard
                for r in paint.face.get(q[1], ()):
                    add(names.get(id(r), "face"), r)
            else:
                add(names.get(id(q), "body"), q)
        for e in ("1", "-1"):                                  # the film machine moves the white and the iris. Shade over the eye, lids and lashes stay on the face
            mine = [i for i, o in enumerate(ops) if o[0] == "eye" + e]
            iris = [i for i, o in enumerate(ops) if o[0] == "iris" + e]
            skin = ops[mine[0]][2] if mine else None
            white = max((i for i in mine if iris and i < iris[0] and ops[i][2] == skin), default=None)
            for i in mine:
                if white is None or i < white or i > iris[-1]:
                    ops[i][0] = "face"
        lo_, hi_ = np.array(lo, float), np.array(lo) + np.array([paint.sheet.W, paint.sheet.H]) / k
        import holds
        def alone(q):
            p = sk.Path(q)
            p.transform(m)
            return _svg(p)
        fronts = {side: alone(p) if (p := holds.front(paint.sheet, q, 1.15 * k * .62)) is not None else "" for side, q in things.items()}      # what of this person lies before the thing in that hand; "": nothing
        return dict(**({"fronts": fronts} if fronts else {}), paths=texts, ops=ops, shade=shade, box=[round(float(v), 1) for v in (*lo_, *hi_)], hands=hands(paint.sheet, self.skin, paint), apart=apart(paint.sheet))


def hands(sheet, skin, paint=None):
    """What one sees of each hand: {"right": [share, the piece that covers most of the rest, metres from that piece back to the hand, metres the wrist is nearer to us than the spine, is it held on our side of the body]}.
    The bare body cannot tell: a pullover hangs several centimetres in front of the belly, and a hand that is free of the skin is still inside the wool."""
    out = {}
    for x, side in (("L", "left"), ("R", "right")):
        i = next((i for i, p in enumerate(sheet.p) if p.name == "arm" + x), None)
        if i is None:
            continue
        p = sheet.p[i]
        ys, xs = np.nonzero(p.mask & (p.tid >= 0) & skin.hand[skin.T[p.name]].reshape(len(p.T), -1).all(1)[p.tid.clip(0)])
        X, Y = xs + p.box[0], ys + p.box[1]
        on = (X >= 0) & (Y >= 0) & (X < sheet.W) & (Y < sheet.H)
        if on.sum() < 60:
            continue
        ys, xs, X, Y = ys[on], xs[on], X[on], Y[on]
        top = np.where(sheet.again[p.name][ys, xs], i, sheet.top[Y, X]) if p.name in sheet.again else sheet.top[Y, X]
        by, many = np.unique(top[(top != i) & (top >= 0)], return_counts=True)
        q, back = None, 0.
        if len(by):
            q, m = sheet.p[int(by[many.argmax()])], top == by[many.argmax()]
            d = p.far[ys[m], xs[m]] - q.far[Y[m] - q.box[1], X[m] - q.box[0]]
            back = float(np.median(d[np.isfinite(d)])) if np.isfinite(d).any() else 0.
        out[side] = [round(float((top == i).mean()), 2), q.name if q is not None else "", round(back, 3), round(sheet.deep[x] - sheet.deep["wrist." + x], 3), x in sheet.ours, forearm(sheet, x), bitten(paint, skin, x) if paint is not None else 0.]
    return out


def bitten(paint, skin, x):
    """What is painted over a hand that should lie free, measured in the finished colours and not in the plan: the larger of (share of its skin in another colour, share of its outline without a line), 0 is right.
    A strip of wool that reaches over a seam cut a thumb off, and every mask said that the hand is whole. A sound hand has a line all the way round."""
    import cv2
    sheet = paint.sheet
    i = next(i for i, p in enumerate(sheet.p) if p.name == "arm" + x)
    p, u = sheet.p[i], sheet.u
    r = int(4 * u) + 3
    x0, y0, x1, y1 = max(p.box[0], r), max(p.box[1], r), min(p.box[2], sheet.W - r), min(p.box[3], sheet.H - r)
    if x1 - x0 < 8 or y1 - y0 < 8:
        return 0.
    A = np.s_[y0 - p.box[1]:y1 - p.box[1], x0 - p.box[0]:x1 - p.box[0]]
    arm = (p.hand["mask"] if getattr(p, "hand", None) else p.mask)[A]      # the form that is drawn: narrow gaps between fingers are closed in it
    n, lab, info, _ = cv2.connectedComponentsWithStats((~arm).astype("u1"), connectivity=4)
    arm = arm | np.isin(lab, [j for j in range(1, n) if info[j, 4] < (.09 * wardrobe.tall(sheet)) ** 2])      # a small hole in a closed fist is not drawn
    hand = arm & (cv2.dilate(((p.tid[A] >= 0) & skin.hand[skin.T[p.name]].reshape(len(p.T), -1).all(1)[p.tid[A].clip(0)]).astype("u1"), np.ones((5, 5), "u1")) > 0)
    if hand.sum() < 80:
        return 0.
    seen = (sheet.top[y0:y1, x0:x1] == i) | (sheet.again[p.name][A] if p.name in sheet.again else False)
    if (hand & seen).sum() < .5 * hand.sum():                  # behind the back, in a pocket: nothing should lie free here
        return 0.
    over = np.isin(sheet.top[y0:y1, x0:x1], [k for k, q in enumerate(sheet.p) if k != i and (q.name.startswith(("arm", "thing", "head", "cap", "strap", "dial")) or q.name.startswith(("sleeve", "armc")) and q.name.replace(" inside", "")[-1] != x)]) & ~seen
    ys, xs = np.nonzero(hand)
    a, b, w, h = xs.min() - r, ys.min() - r, xs.max() - xs.min() + 1 + 2 * r, ys.max() - ys.min() + 1 + 2 * r
    s = sk.Surface.MakeRasterN32Premul(int(w), int(h))
    c = s.getCanvas()
    c.translate(-float(x0 + a), -float(y0 + b))
    for q in paint.ops:
        for v in paint.face.get(q[1], ()) if q[0] == "bent" else (q,):
            wardrobe.one(c, v)
    got = s.makeImageSnapshot().toarray(colorType=sk.ColorType.kRGBA_8888_ColorType)[..., :3].astype(int)
    window = lambda m: np.pad(m, r)[b + r:b + r + h, a + r:a + r + w]
    hand, arm, seen, over = window(hand), window(arm), window(seen), window(over)
    dark = got.max(2) < 110
    k = lambda n: np.ones((2 * int(n) + 1,) * 2, "u1")
    free = cv2.erode((hand & seen).astype("u1"), k(2)) > 0
    own = np.array([[int(v[j:j + 2], 16) for j in (0, 2, 4)] for v in sheet.c.skin if v])
    skin_ = (~dark & (np.abs(got[:, :, None] - own).max(3).min(2) > 46))[free].mean() if free.sum() > 80 else 0.
    edge = hand & (cv2.erode(arm.astype("u1"), k(1)) == 0) & ~(cv2.dilate((arm & ~hand).astype("u1"), k(.16 * wardrobe.tall(sheet))) > 0) & ~(cv2.dilate(over.astype("u1"), k(2 * u)) > 0) & (cv2.dilate((hand & seen).astype("u1"), k(2 * u)) > 0)      # not at the wrist, not under the cuff, and not where a thing or the other hand lies over it
    wrist = sheet.view(sheet.forearm[x][1][None])[0, :2] - [x0 + a, y0 + b]
    Y, X = np.mgrid[:h, :w]
    edge &= np.hypot(X - wrist[0], Y - wrist[1]) > .24 * wardrobe.tall(sheet)      # inside the cuff nobody draws an outline
    line = (~(cv2.dilate(dark.astype("u1"), k(1.6 * u)) > 0))[edge].mean() if edge.sum() > 40 else 0.
    return round(float(max(skin_, line)), 3)


def forearm(sheet, x, parts=10):
    """How much of the length of a forearm one sees, 0 to 1; what only the own hand or the own sleeve covers counts as seen. A hand at the edge of the body whose forearm lies behind the back is a hand from nowhere, also where it touches the body."""
    mine = [i for i, p in enumerate(sheet.p) if p.name.replace(" inside", "") in [n + x for n in ("arm", "sleeve", "armc", "strap", "dial", "thing")]]
    (elbow, wrist), have, seen = sheet.forearm[x], np.zeros(parts), np.zeros(parts)
    way = wrist - elbow
    for i in mine:
        p = sheet.p[i]
        if p.name not in sheet.lower:
            continue
        t = ((p.V[p.T].mean(1) - elbow) @ way) / (way @ way)
        ys, xs = np.nonzero(p.mask & (p.tid >= 0) & (sheet.lower[p.name] & (t > 0) & (t < 1))[p.tid.clip(0)])
        X, Y = xs + p.box[0], ys + p.box[1]
        on = (X >= 0) & (Y >= 0) & (X < sheet.W) & (Y < sheet.H)
        ys, xs, X, Y = ys[on], xs[on], X[on], Y[on]
        k = (t[p.tid[ys, xs]] * parts).astype(int).clip(0, parts - 1)
        free = np.isin(sheet.top[Y, X], mine) | (sheet.again[p.name][ys, xs] if p.name in sheet.again else False)
        have += np.bincount(k, minlength=parts)
        seen += np.bincount(k[free], minlength=parts)
    many = have > max(12, .15 * have.max())
    return round(float((seen[many] > .3 * have[many]).mean()), 2) if many.any() else 1.


def apart(sheet, least=.004):
    """A person is one shape. What is painted away from the body, with nothing between: a hand without its forearm, a foot without a leg. -> names of the pieces, [] is right. least: smaller crumbs are not counted, in squares of a head.
    For the people in the ink of the stage. Whom a file of the film draws, toon/one_piece.py asks."""
    import cv2
    thing = [i for i, p in enumerate(sheet.p) if p.name.startswith("thing")]
    m = (sheet.top >= 0) & ~np.isin(sheet.top, thing)
    n, lab, info, _ = cv2.connectedComponentsWithStats(cv2.dilate(m.astype("u1"), np.ones((5, 5), "u1")))
    if n < 3:
        return []
    body, out = 1 + int(info[1:, 4].argmax()), []
    for c in range(1, n):
        q = sheet.top[(lab == c) & m]
        if c != body and len(q) > least * wardrobe.tall(sheet) ** 2:
            out.append(sheet.p[int(np.bincount(q).argmax())].name)
    return sorted(set(out))


_engine = []


def engine():
    """The version of everything that draws: a changed program or body makes new drawings."""
    if not _engine:
        h = hashlib.sha1(f"{sk.__version__} {np.__version__}".encode())
        for n in ("ink", "wear", "drawn", "wardrobe", "freehand", "necks", "dressed", "holds", "doll", "body", "bodies", "plain"):
            h.update((Path(__file__).resolve().parent / f"{n}.py").read_bytes())
        h.update((Path(__file__).resolve().parents[1] / "cutsafe.py").read_bytes())
        _engine.append(h.hexdigest())
    return _engine[0]


def moved(d, x, y):
    """A drawing lies x, y further: every path, whole points only."""
    def shift(text):
        n = [0]

        def one(m):
            n[0] += 1
            return f"{float(m.group()) + (x if n[0] % 2 else y):.1f}".removesuffix(".0")
        return re.sub(r"-?[\d.]+", one, text)
    return dict(d, **({"fronts": {k: shift(p) for k, p in d["fronts"].items()}} if "fronts" in d else {}), paths=[shift(p) for p in d["paths"]], box=[round(v + (x, y)[i % 2], 1) for i, v in enumerate(d["box"])])


class Kept:
    """Finished drawings of a film, each under a name made from its content. A stopped run goes on where it stopped, one changed key draws only what changed, and two programs share the work."""

    def __init__(self, folder):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)

    def get(self, name):
        p = self.folder / f"{name}.json.gz"
        try:
            d = json.loads(gzip.decompress(p.read_bytes()))
        except (OSError, EOFError, ValueError):                # not there, or half written by a computer that went out
            return None
        os.utime(p)
        return d

    def put(self, name, d):
        t = self.folder / f"{name}.{os.getpid()}"
        t.write_bytes(gzip.compress(json.dumps(d, separators=(",", ":")).encode(), 5, mtime=0))
        os.replace(t, self.folder / f"{name}.json.gz")
        (self.folder / f"{name}.lock").unlink(missing_ok=True)

    def mine(self, name):
        """True: nobody else is drawing this, now it is ours."""
        p = self.folder / f"{name}.lock"
        for _ in range(2):
            try:
                with open(p, "x") as f:
                    f.write(str(os.getpid()))
                if self.get(name) is not None:                # somebody has finished it between the two questions
                    p.unlink(missing_ok=True)
                    return False
                return True
            except FileExistsError:
                try:
                    who, old = int(p.read_text() or 0), time.time() - p.stat().st_mtime
                    if who == os.getpid():                     # begun by this run and given up after a fault
                        return True
                    if who:
                        os.kill(who, 0)
                    if who and old < 900 or not who and old < 5:
                        return False
                except (ProcessLookupError, ValueError):       # whoever began it is gone
                    pass
                except FileNotFoundError:
                    continue
                except PermissionError:
                    return False
                p.unlink(missing_ok=True)
        return False

    def tidy(self, days=30):
        for p in self.folder.iterdir():
            try:
                old = time.time() - p.stat().st_mtime > days * 86400
            except FileNotFoundError:                          # another run has just finished with it
                continue
            if old:
                p.unlink(missing_ok=True)


def _svg(p):
    """A path as short text. even-odd shapes begin with E."""
    out = ["E"] if p.getFillType() == sk.PathFillType.kEvenOdd else []
    n = lambda *v: " ".join(f"{x:.1f}".rstrip("0").rstrip(".") for x in v)
    for verb, q in p:
        name = str(verb).split(".")[-1]
        if name.startswith("kMove"):
            out.append("M" + n(q[0].x(), q[0].y()))
        elif name.startswith("kLine"):
            out.append("L" + n(q[1].x(), q[1].y()))
        elif name.startswith("kQuad"):
            out.append("Q" + n(*(v for r in q[1:3] for v in (r.x(), r.y()))))
        elif name.startswith("kConic"):
            out.append("Q" + n(*(v for r in q[1:3] for v in (r.x(), r.y()))))
        elif name.startswith("kCubic"):
            out.append("C" + n(*(v for r in q[1:4] for v in (r.x(), r.y()))))
        elif name.startswith("kClose"):
            out.append("Z")
    return "".join(out)


def path(s):
    """The text back into a path."""
    p = sk.Path()
    if s.startswith("E"):
        p.setFillType(sk.PathFillType.kEvenOdd)
    for v, nums in re.findall(r"([MLQCZ])([^MLQCZ]*)", s):
        q = [float(x) for x in nums.split()]
        {"M": p.moveTo, "L": p.lineTo, "Q": p.quadTo, "C": p.cubicTo, "Z": p.close}[v](*q)
    return p
