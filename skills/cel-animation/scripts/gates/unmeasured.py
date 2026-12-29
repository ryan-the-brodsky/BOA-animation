"""Cards for the question "unmeasured": everybody whose neck, shoulders or arms nobody has looked at (their hands: gradedhands). The checkers of arms, hands and necks (swarm.py) see only what a program could cut out: a body with joints. Somebody drawn flat, by a file
of the film, from behind without a chin, never on one of the chosen pictures, or so near the edge that no joint was left, was cut out nowhere, and "nothing to ask" had counted as passed. Here such a person is shown whole, beside the whole
picture, and stays open until somebody has answered. Nobody has to call it: the line makes these cards as soon as the checkers of arms have been there (waits).
What is left out: a head smaller than TINY of the picture, and whoever is outside the picture. For a film made elsewhere, whose people have no joints at all, it asks about necks; its arms have a question of their own (wholearms)."""
from pathlib import Path

import cv2
import numpy as np

import armsseen
import swarm
from material import Wrong

TINY = 1 / 30                                                  # GUESS: of the height of the picture. A smaller head is 36 points high in a picture of 1080: nobody sees whether its neck is right
SEEN = .1                                                      # of a head: so much of somebody lies in the picture at least
MOST, LOOKS = 2, 5                                             # cards for one person in one shot; moments that are compared
EVERY, WAY = 12, .3                                            # hands: at most so many moments; a hand that has gone on so far (heads) is another moment. Five looks evenly spread had left out what lay between them
HIGH, WIDE = 620, 760                                          # the height of a card, the width of the whole picture on it
BODY = 5.5                                                     # heads from the hair down: below that hang no hands
QUESTIONS = {"neck": ("neck",), "collar": ("neck",), "arms": ("left arm", "right arm")}      # which question looks at which part. Hands: gradedhands


def _asked(M):
    import line
    return line.asks_arms(M)


def waits(M, p):
    """Have the checkers of arms, hands and necks still to go through this person? Before that nobody knows what they leave out."""
    from material import read
    r = (read(M.out / "gates" / "swarm.json") or {}).get(p.key)
    return _asked(M) and (r is None or r.get("print") != p.print or bool(r.get("open")))


def parts(M, p):
    """What nobody has looked at, of this person in this shot"""
    who, shot = p.about["who"], p.shots[0]
    if not _asked(M):
        return [x for x in swarm.PARTS if M.made or not x.endswith("arm")]
    if not M.made:                                             # who.py has read a box and a head off the picture, and nobody a joint
        Q = [v[who] for k, v in M.joints().items() if k.rpartition("_")[0] == shot and who in v]
        if Q and not any(q.get(k) for q in Q for k in ("left", "right", "neck", "neck_l", "same")):
            return list(swarm.PARTS)
    return swarm.unmeasured(M.home / "out" / "swarm", shot, who)


def spots(M, name):
    """As _spots, kept: two questions ask for the same places"""
    kept = M.__dict__.setdefault("_spots", {})
    if name not in kept:
        kept[name] = _spots(M, name)
    return kept[name]


def _spots(M, name):
    """{who: [{picture: (box, the head as x, y above, height, {left: middle of the hand or nothing, right: ...})}, ...]}, in a picture 1920 wide: also of somebody who has no joints. One entry for each figure of that name"""
    n, out = M.shot(name)["n"], {}
    if not M.made:
        F = sorted({int(round(x)) for x in np.linspace(min(3, n - 1), max(0, n - 4), LOOKS)} | {int(k.rpartition("_")[2]) for k in M.joints() if k.rpartition("_")[0] == name})
        for f in F:
            for w, q in M.people(name, f).items():
                top, chin = (q["joints"].get(k) for k in ("hair_top", "chin"))
                if q.get("box"):
                    high = chin[1] - top[1] if top and chin else .2 * (q["box"][3] - q["box"][1])
                    hand = {s: _hand(*(q["joints"].get(s) or {}).get("elbow") or (None, None), *(q["joints"].get(s) or {}).get("wrist") or (None, None), high) for s in swarm.SIDES}
                    out.setdefault(w, [{}])[0][f] = q["box"], (top or [(q["box"][0] + q["box"][2]) / 2, q["box"][1]], high), hand
        return out
    from night import film
    s = M.machine.shot(name)
    s.arrange(1.)
    z = 1920 / M.machine.w
    for p in s.persons:
        if p.row.get("only_things") or p.row.get("wanted"):
            continue
        taken, mine = isinstance(p, film.Taken), {}
        T = [f for f in range(s.n) if p.there(f)]
        for f in sorted({T[int(round(x))] for x in np.linspace(0, len(T) - 1, LOOKS)} | (_ways(p, T) if taken else set())) if T else ():
            cam = s.camera.matrix(p.away, s.camera.u(f))
            if taken:
                d = p.told["drawings"][p.number(f)]
                x0, y0, x1, y1 = d["box"]
                arm = {w: (d["joints"].get(f"{w} elbow"), d["joints"].get(f"{w} wrist")) for w in swarm.SIDES}
                on, side = p.matrix(None), -1 if p.row.get("mirror") else 1
                x, y = p.head_now(f)
                head = cam.mapXY(float(x), float(y))
                high = p.size * cam.getScaleX() * z
                head = [head.x() * z, head.y() * z - .5 * high]
            else:
                d = p.first[0]
                on, side = p.matrix(d), 1
                x0, y0, x1, y1 = d.box.left(), d.box.top(), d.box.right(), d.box.bottom()
                high = d.head * on.getScaleX() * cam.getScaleX() * z
                head, arm = None, {w: ((q := (d.places.get("arms") or {}).get(w) or {}).get("elbow"), q.get("wrist")) for w in swarm.SIDES}
                for q in d.places.get("hands") or ():          # c.hand says it itself
                    if q.get("wrist") is not None and q.get("arm") in arm:
                        arm[q["arm"]] = np.subtract(q["wrist"], q["fingers"]), q["wrist"]
            see = lambda a, b: (lambda q: cam.mapXY(q.x(), q.y()))(on.mapXY(side * float(a), float(b)))
            C = [see(a, b) for a in (x0, x1) for b in (y0, y1)]
            flat = lambda q: (None, None) if q is None else (lambda s: (s.x() * z, s.y() * z))(see(*q))
            hand = {w: _hand(*flat(e), *flat(r), high) for w, (e, r) in arm.items()}
            if p.row.get("mirror"):                            # laid the other way round: the right arm of a take becomes a left one, and swarm.py calls it so too. A drawing of your own keeps its names, and only looks like that
                hand = {"left": hand["right"], "right": hand["left"]} if taken else {**hand, "flip": True}
            X, Y = [q.x() * z for q in C], [q.y() * z for q in C]
            if head is None and "head" in p.first[0].places:
                q = (lambda q: cam.mapXY(q.x(), q.y()))(on.mapXY(*map(float, p.first[0].places["head"]["crown"])))
                head = [q.x() * z, q.y() * z]
            mine[f] = [min(X), min(Y), max(X), max(Y)], (head or [(min(X) + max(X)) / 2, min(Y)], high), hand
        if one := next((q for q in out.setdefault(p.who, []) if not set(q) & set(mine)), None):      # two takes one after the other are one figure
            one.update(mine)
        else:
            out[p.who].append(mine)
    return out


def _ways(p, T):
    """The moments of a take at which a hand is somewhere else than on any that we have: beginning with the drawings that lie farthest apart, until every drawing has one beside it that is shown"""
    first = {}
    for f in T:
        first.setdefault(p.number(f), f)
    D, F, X = p.told["drawings"], [], []
    for i, f in first.items():
        J, high = D[i]["joints"], max(1e-6, float(D[i]["head"]))
        at = [J.get(f"{w} wrist") for w in swarm.SIDES]
        if any(q is None for q in at) or not J.get("neck"):
            continue
        F.append(f)
        X.append(np.concatenate([np.subtract(q, J["neck"]) / high for q in at]))
    if not X:
        return set()
    X, got = np.array(X, float), [0]
    while len(got) < min(EVERY, len(X)):
        far = np.min([np.maximum(*np.hypot((X - X[j])[:, ::2], (X - X[j])[:, 1::2]).T) for j in got], axis=0)
        if far.max() < WAY:
            break
        got.append(int(far.argmax()))
    return {F[i] for i in got}


def _hand(ex, ey, x, y, high):
    """The middle of a hand: from the wrist on in the way of the forearm"""
    if x is None:
        return None
    way = np.subtract((x, y), (ex, ey)) if ex is not None else np.array((0., 1.))
    way = way / max(1e-6, float(np.hypot(*way)))
    return [float(x + way[0] * .35 * high), float(y + way[1] * .35 * high)]


def _in(box, head, tall):
    """Is enough of this person in the picture, and is the head large enough?"""
    x0, y0, x1, y1 = box
    return head[1] >= TINY * tall and min(x1, 1920) - max(x0, 0) > SEEN * head[1] and min(y1, tall) - max(y0, 0) > SEEN * head[1]


def picture(p, box, head, file):
    """The whole picture with a red frame round one person, and beside it this person from the hair to below the hands, large"""
    k, (h, w) = p.shape[1] / 1920, p.shape[:2]
    x0, y0, x1, y1 = box
    top, high = min(y0, head[0][1]), head[1]
    m = .25 * high
    c = [int(v * k) for v in (max(0, x0 - m), max(0, top - m), min(1920, x1 + m), min(y1 + m, top + BODY * high))]
    c = [min(c[0], w - 24), min(c[1], h - 24), max(min(c[2], w), c[0] + 24), max(min(c[3], h), c[1] + 24)]
    one = p[max(0, c[1]):c[3], max(0, c[0]):c[2]]
    z = min(HIGH / one.shape[0], WIDE / one.shape[1])
    one = cv2.resize(one, None, fx=z, fy=z, interpolation=cv2.INTER_AREA if z < 1 else cv2.INTER_CUBIC)
    whole, t = p.copy(), max(3, w // 300)
    cv2.rectangle(whole, (max(c[0], t), max(c[1], t)), (min(c[2], w - t), min(c[3], h - t)), (30, 30, 230), t)
    whole = cv2.resize(whole, (WIDE, round(WIDE * h / w)), interpolation=cv2.INTER_AREA)
    tall = max(one.shape[0], whole.shape[0])
    cells = [cv2.copyMakeBorder(i, 0, tall - i.shape[0], 0, 10, cv2.BORDER_CONSTANT, value=(255, 255, 255)) for i in (whole, one)]
    cv2.imwrite(str(file), np.hstack(cells), [cv2.IMWRITE_JPEG_QUALITY, 90])
    return str(file)


def cards(M, pieces, folder):
    import cards as C
    ask, out, by = C.forms(["unmeasured"])["unmeasured"]["ask"], [], {}
    for p in pieces:
        if lost := [x for x in parts(M, p) if not x.endswith("hand")]:      # a hand is no yes or no: it gets a grade (gradedhands)
            by.setdefault(p.shots[0], []).append((p, lost))
    for name, Q in by.items():
        where = spots(M, name)
        want = [(p, lost, i, {f: q for f, q in mine.items() if _in(*q[:2], _tall(M))}) for p, lost in Q for i, mine in enumerate(where.get(p.about["who"], ()))]
        F = {(name, f) for *_, mine in want for f in mine}
        P = M.pictures(sorted(F), 1920) if F else {}
        for p, lost, i, mine in want:
            T = sorted(f for f in mine if (name, f) in P)
            if mine and not T:                                 # no picture is not "nothing to ask"
                raise Wrong(f"{name}: not one picture of this shot could be read, so nobody can look at {p.about['who']}")
            if not T:
                continue
            X = [_small(P[name, f], mine[f][0]) for f in T]
            weights = {q["id"]: [0] * len(q["answers"]) for q in ask if not set(QUESTIONS[q["id"]]) & set(lost)}      # what others have looked at already is not named a second time
            for f in (T[j] for j in armsseen.choose(X, MOST)):
                key = f"{p.key}-{i}-{f:03d}" if i else f"{p.key}-{f:03d}"
                file = picture(P[name, f], *mine[f][:2], Path(folder) / f"unmeasured-{key}.jpg")
                out.append(dict(key=key, piece=p.key, shot=name, file=file, seconds=p.seconds, say="the person in the red frame; large on the right", **({"weights": weights} if weights else {})))
    return out


def _tall(M):
    return 1920 * M.machine.h / M.machine.w if M.made else 1080


def _small(p, box):
    k, (h, w) = p.shape[1] / 1920, p.shape[:2]
    x0, y0, x1, y1 = (int(v * k) for v in box)
    x0, y0 = min(max(0, x0), w - 8), min(max(0, y0), h - 8)
    return cv2.resize(cv2.cvtColor(p[y0:max(y0 + 8, min(h, y1)), x0:max(x0 + 8, min(w, x1))], cv2.COLOR_BGR2GRAY), (32, 32), interpolation=cv2.INTER_AREA)


# -------------------------------------------------------------------- the exam
def _spoiled(im, J, how, h):
    """im: one person without paper, J: the joints in its pixels, h: the height of the head"""
    from twolegs import _put
    n, m = im.shape[1], im.shape[0]
    skin = [int(v) for v in im[int(J["neck"][1] - .16 * h), int(J["neck"][0])][:3]]
    if how in ("long neck", "beside"):                         # the head goes up, or to the side, and a column of skin fills the way
        cut = int(J["neck"][1] - .16 * h)
        up, side = (.6 * h, 0) if how == "long neck" else (.12 * h, .55 * h)
        head, body = im.copy(), im.copy()
        head[cut:], body[:cut] = 0, 0
        x, r = int(J["neck"][0]), int(.2 * h)
        if how == "long neck":
            cv2.rectangle(body, (x - r, int(cut - up - .2 * h)), (x + r, cut + int(.06 * h)), (*skin, 255), -1)
            for q in (x - r, x + r):
                cv2.line(body, (q, int(cut - up - .2 * h)), (q, cut + int(.06 * h)), (34, 30, 30, 255), max(2, int(.02 * h)), cv2.LINE_AA)
        return _put(body, cv2.warpAffine(head, np.float32([[1, 0, side], [0, 1, -up]]), (n, m)))
    out = im.copy()
    for w in ("left", "right"):                                # "sausages": four equal fingers like a comb; "lump": a ball without fingers
        e, r = J[f"{w} elbow"], J[f"{w} wrist"]
        way = (r - e) / max(1., np.linalg.norm(r - e))
        over, a = np.array([-way[1], way[0]]), r + way * .1 * h
        if how == "lump":
            for more, c in ((.02 * h, (34, 30, 30)), (0, skin)):
                cv2.circle(out, tuple(int(v) for v in r + way * .32 * h), int(.34 * h + more), (*c, 255), -1, cv2.LINE_AA)
            continue
        for more, c in ((.035 * h, (34, 30, 30)), (0, skin)):
            cv2.line(out, tuple(int(v) for v in r), tuple(int(v) for v in r + way * .36 * h), (*c, 255), int(.62 * h + more), cv2.LINE_AA)
        for i in range(4):
            q = a + way * .3 * h + over * (i - 1.5) * .17 * h
            for more, c in ((.035 * h, (34, 30, 30)), (0, skin)):
                cv2.line(out, tuple(int(v) for v in q), tuple(int(v) for v in q + way * .5 * h), (*c, 255), max(2, int(.14 * h + more)), cv2.LINE_AA)
    return out


PLANTED = [("waits", "long neck"), ("hip", "long neck"), ("points", "long neck"), ("walks", "long neck"), ("waits", "beside"), ("scratches", "beside"), ("points", "beside"), ("sits", "long neck")]


def planted(folder):
    import exam_people as X
    import onedrawing as D
    jobs = {n: (q[1], q[2], ("woman", "man")[i % 2]) for i, (n, q) in enumerate(X.meaning().items()) if n not in ("lies", "crouches")}
    T, out = X.draw(jobs), []
    Path(folder).mkdir(parents=True, exist_ok=True)
    for i, (n, how) in enumerate([(n, None) for n in jobs] + PLANTED):
        if n not in T:
            continue
        t, p = T[n], jobs[n][2]
        d = t["people"][p]["drawings"][0]
        x0, y0, x1, y1 = d["box"]
        k = 900 / (y1 - y0)
        b, h = (x0 - 200 / k, y0 - 200 / k, x1 + 200 / k, y1 + 20 / k), d["head"] * k
        J = {a: (np.array(v, float) - b[:2]) * k for a, v in d["joints"].items()}
        im = D.layer(t, p, 0, b, k)
        im = _spoiled(im, J, how, h) if how else im
        yy, xx = np.nonzero(im[:, :, 3] > 40)
        z, one = 1920 / 1600, D.on_paper(im)
        paper = np.full((900, 1600, 3), one[2, 2], np.uint8)   # in a picture as large as a real one
        x = (1600 - one.shape[1]) * (1 + i % 3) // 4
        one = one[max(0, yy.min() - 40):][:900]
        paper[:one.shape[0], x:x + one.shape[1]] = one
        top = min(40, yy.min())
        box = [(xx.min() + x) * z, top * z, (xx.max() + x) * z, 900 * z]
        f = picture(paper, box, ([(xx.min() + xx.max()) / 2 * z, top * z], h * z), Path(folder) / f"unmeasured-{i}.jpg")
        out.append((dict(key=f"{how or 'ok'} {n}", shot="exam", file=f, say="the person in the red frame; large on the right", seconds=1),
                    {**{q: "either" for q in QUESTIONS}, "neck": [2, 3, 4]} if how else {}))
    return out
