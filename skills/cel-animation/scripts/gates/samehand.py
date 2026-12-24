"""Which of these was drawn by another hand? Every shot gives one or two crops: its largest figure, somebody small in the background, or the whole picture if nobody is in it. Five crops of one kind, out of five shots, lie on a card,
and every crop lies on three cards, each time among others. Nobody is judged by one card: what counts is how often a crop is picked out of how many cards, against chance."""
import json
import math
import random
from pathlib import Path

import cv2
import numpy as np

import onedrawing as D
from material import card, read, sha, write

FIVE, TIMES = 5, 3                                              # crops on a card; cards for every crop
TALL, WIDE = 380, 300                                           # the room for one crop
ALIKE = 7                                                       # mean difference of two small prints in grey levels: below it is the same picture in another shot, and one of them is enough
# How rare a count must be, if every crop were picked as often as all others are on the average (at least one time in ten). With one in five: three of three .008, two of three .10, four of six .017
FAULT, LOOK, SELDOM = .02, .11, .10


def by_chance(k, n, p):
    return sum(math.comb(n, j) * p ** j * (1 - p) ** (n - j) for j in range(k, n + 1))


def room(im):
    k = min(TALL / im.shape[0], WIDE / im.shape[1])
    return cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)


def crops_of(M, s, folder):
    """[{id, shot, kind, file}] of one shot, cut out once and kept as long as the shot does not change."""
    pr = M.pieces("shot", [s["shot"]])[0].print
    f = s["n"] // 2
    who = M.people(s["shot"], f)
    note = folder / f"hand-{s['shot']}-{pr}-{sha(who)[:6]}.json"
    if (old := read(note)) is not None and all(Path(c["file"]).exists() for c in old):
        return old
    im = M.pictures([(s["shot"], f)], 1920)[s["shot"], f]
    h, w = im.shape[:2]
    P = []
    for q in who.values():
        if q.get("box"):
            x0, y0, x1, y1 = q["box"]
            x0, y0, x1, y1 = max(0, x0), max(0, y0), min(w, x1), min(h, y1)
            if x1 - x0 > 50 and y1 - y0 > 90:
                P.append((y1 - y0, (x0, y0, x1, y1)))
    P.sort(key=lambda q: -q[0])
    take = [("figure", P[0][1])] if P else [("picture", (0, 0, w, h))]
    if len(P) > 1 and P[-1][0] < .55 * P[0][0]:
        take.append(("small", P[-1][1]))
    out = []
    for kind, (x0, y0, x1, y1) in take:
        m = .04 * (y1 - y0)
        c = im[int(max(0, y0 - m)):int(y1 + m), int(max(0, x0 - m)):int(x1 + m)]
        if kind != "picture" and c.shape[0] > 1.6 * c.shape[1]:      # a long figure: down to the knees, so that the face is not too small
            c = c[:int(1.6 * c.shape[1]) if c.shape[1] > 200 else c.shape[0]]
        file = folder / f"hand-{s['shot']}-{pr}-{kind}.png"
        cv2.imwrite(str(file), room(c))
        out.append(dict(id=f"{s['shot']} {kind}", shot=s["shot"], kind=kind, file=str(file), print=pr))
    write(note, out)
    return out


def small(c):
    im = cv2.imread(c["file"])
    return cv2.resize(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), (24, 30), interpolation=cv2.INTER_AREA).astype(np.int16)


def deal(todo, pool, folder, seconds=lambda c: 1.):
    """The cards: every crop of `todo` on TIMES of them, each time with others; `pool` fills what is missing."""
    out, by = [], {}
    for c in pool:
        by.setdefault(c["kind"], []).append(c)
    for kind, all_ in by.items():
        mine, met = [c for c in all_ if c["id"] in {t["id"] for t in todo}], {}
        if len({c["shot"] for c in all_}) < FIVE:              # too few to compare with
            continue
        for r in range(TIMES if mine else 0):
            rest = sorted(mine, key=lambda c: sha(c["id"], r))
            while rest:
                five = [rest.pop(0)]
                for source in (rest, sorted(all_, key=lambda c: sha(c["id"], r, five[0]["id"]))):
                    for c in list(source):
                        if len(five) < FIVE and c["shot"] not in {x["shot"] for x in five} and not any(frozenset((c["id"], x["id"])) in met for x in five):
                            five.append(c)
                            if source is rest:
                                rest.remove(c)
                for c in sorted(all_, key=lambda c: sha(c["id"], r, [x["id"] for x in five])):      # a short film: the same two may meet again
                    if len(five) < FIVE and c["shot"] not in {x["shot"] for x in five}:
                        five.append(c)
                for a in five:
                    for b in five:
                        if a is not b:
                            met[frozenset((a["id"], b["id"]))] = 1
                first = five[0]
                random.Random(sha([c["id"] for c in five], r)).shuffle(five)
                key = f"{kind} {sha([(c['id'], c['print']) for c in five], r)[:8]}"
                f = card(folder / f"samehand-{key.replace(' ', '-')}.jpg", [cv2.imread(c["file"]) for c in five])
                out.append(dict(key=key, piece=first["shot"], shot=first["shot"], file=str(f), say="", seconds=seconds(first), of=[{k: c[k] for k in ("id", "shot", "print")} for c in five]))
    return out


def cards(M, pieces, folder):
    if not pieces:
        return []
    now, pool, known = {p.key for p in pieces}, [], []
    for s in M.shots():
        if M.made and any(not M.take_file(t).exists() for t in s["takes"].values()):
            continue
        for c in crops_of(M, s, folder):
            p = small(c)
            if c["shot"] in now and any(k == c["kind"] and np.abs(p - q).mean() < ALIKE for k, q in known):
                continue
            known.append((c["kind"], p))
            pool.append(c)
    return deal([c for c in pool if c["shot"] in now], pool, folder, lambda c: M.shot(c["shot"])["n"] / M.fps)


def tally(book):
    """Over all cards: {crop: result}. Called by cards.judge instead of looking at each card alone."""
    n, k, why, where, of, waits = {}, {}, {}, {}, {}, set()
    for c in book.values():
        for x in c["of"]:
            of[x["id"], x["print"]] = x
        if c.get("asked"):
            waits |= {(x["id"], x["print"]) for x in c["of"]}
        for v in c["seen"]:
            picked = {ord(x) - 65 for x in v["said"] if x}     # the first one and the second one
            for j, x in enumerate(c["of"]):
                q = x["id"], x["print"]
                n[q] = n.get(q, 0) + 1
                if j in picked:
                    k[q] = k.get(q, 0) + 1
                    why.setdefault(q, []).append(v["sees"])
                    where[q] = c["file"], "ABCDE"[j]
    out, all_, every = {}, sum(k.values()), sum(n.values())
    for q, x in of.items():
        a, b = k.get(q, 0), n.get(q, 0)
        if b < TIMES and q not in waits and b and not a:       # it only filled a place on somebody else's card
            continue
        p = by_chance(a, b, min(.4, max(SELDOM, (all_ - a) / max(1, every - b)))) if a else 1.
        w = 2 if p < FAULT else 1 if p < LOOK and a > 1 else 0
        out[x["id"]] = {"piece": x["shot"], "shot": x["shot"], "print": x["print"], "ok": None if q in waits or not b else not w, "weight": w,
                        "say": f"the {x['id'].split()[-1]} in this shot falls out of the film: {a} of {b} who knew nothing said that somebody else drew it ({'; '.join(why.get(q, ())[:3])}). Draw it like the others: the same line, the same shade, the same build" if w else "",
                        "picture": f"{where[q][0]} ({where[q][1]})" if w else "", "by": f"{b} cards", "sees": why.get(q, [])[:3], "picked": [a, b]}
    return out


# -------------------------------------------------------------------- the exam
def other_hand(im, how):
    """The same figure (BGRA) as somebody else would have done it."""
    a, rgb = im[:, :, 3], im[:, :, :3]
    n = max(im.shape[:2])
    soft = lambda s: cv2.GaussianBlur(rgb, (0, 0), s)
    on = a > 128
    if how in ("model", "model, a little"):                    # the look of a 3D program: no lines, every limb a smooth tube with a light side
        flat = cv2.medianBlur(cv2.morphologyEx(rgb, cv2.MORPH_CLOSE, np.ones((max(3, n // 130),) * 2, np.uint8)), 2 * (n // 160) + 3)
        d = np.minimum(cv2.distanceTransform(on.astype(np.uint8), cv2.DIST_L2, 5) / (n * .045), 1.)
        gx = cv2.GaussianBlur(cv2.Sobel(d, cv2.CV_32F, 1, 0, ksize=5), (0, 0), n * .006)
        light = np.clip(.62 + .5 * d - .06 * gx, .45, 1.2)
        full = np.clip(cv2.GaussianBlur(flat, (0, 0), n * .006) * light[:, :, None], 0, 255)
        out = full if how == "model" else full * .55 + rgb * .45
    elif how == "paint":                                       # brush strokes, no outline
        out = cv2.morphologyEx(rgb, cv2.MORPH_CLOSE, np.ones((max(3, n // 130),) * 2, np.uint8))
        r = np.random.default_rng(3)
        out = out.copy()
        for _ in range(2600):
            x, y = int(r.integers(im.shape[1])), int(r.integers(im.shape[0]))
            if on[y, x]:
                c = np.clip(out[y, x].astype(float) * r.uniform(.8, 1.2) + r.normal(0, 7, 3), 0, 255)
                t, m = r.uniform(.6, 1.2), n * r.uniform(.012, .03)
                cv2.line(out, (x, y), (int(x + m * np.cos(t)), int(y + m * np.sin(t))), c.tolist(), max(2, n // 110), cv2.LINE_AA)
    elif how == "marker":                                      # a thick line round everything
        e = cv2.dilate((rgb.max(2) < 48).astype(np.uint8) * 255, np.ones((max(3, n // 95),) * 2, np.uint8))
        out = np.where((e > 0)[:, :, None], 20, rgb)
    else:                                                      # clumsy: corners, few colours, no detail
        k = max(8, n // 46)
        s = cv2.resize(rgb, None, fx=1 / k, fy=1 / k, interpolation=cv2.INTER_AREA)
        b = cv2.resize(s, (im.shape[1], im.shape[0]), interpolation=cv2.INTER_CUBIC) // 44 * 44 + 22
        e = cv2.dilate(cv2.Canny(cv2.medianBlur(b.astype(np.uint8), 9), 30, 80), np.ones((max(2, n // 220),) * 2, np.uint8))
        out = np.where((e > 0)[:, :, None], 25, cv2.medianBlur(b.astype(np.uint8), 9))
    return np.dstack([np.clip(out, 0, 255).astype(np.uint8), a])


def planted(folder):
    """People of the other exams, each as a figure or as a head. Eight of forty are drawn anew by another hand, two of those only half. -> (cards, {crop: true if it was spoiled})"""
    import exam_people as X
    M, who, folder = X.meaning(), ("man", "woman"), Path(folder)
    jobs = {n: (q[1], q[2], who[i % 2]) for i, (n, q) in enumerate(M.items()) if n != "lies"}
    more = {n: (q[0], q[1], who[i % 2]) for i, (n, q) in enumerate(X.nothing().items())}
    T = X.draw({**jobs, **more})
    jobs.update(more)
    bad = {"points figure": "model", "sits figure": "model, a little", "belly figure": "clumsy", "walks figure": "marker", "waits face": "paint", "two paws face": "model", "across face": "model, a little", "telephone face": "clumsy"}
    grounds = [(214, 225, 230), (170, 190, 160), (120, 110, 150), (190, 170, 140), (90, 80, 70)]
    pool = []
    for n, t in T.items():
        d = t["people"][jobs[n][2]]["drawings"][0]
        b, P, h = d["box"], d["face"]["points"], d["head"]
        x, y = (np.array(P["crown"]) + P["chin"]) / 2
        for kind, box, k in (("figure", (b[0] - 12, b[1] - 12, b[2] + 12, b[3] + 4), 760 / (b[3] - b[1])), ("face", (x - .8 * h, y - .9 * h, x + .8 * h, y + 1.1 * h), 760 / (2 * h))):
            name = f"{n} {kind}"
            im = D.layer(t, jobs[n][2], 0, box, k)
            im = other_hand(im, bad[name]) if name in bad else im
            im = D.on_paper(im, grounds[len(pool) % 5])
            f = folder / f"{sha('hand', name)}.png"
            cv2.imwrite(str(f), room(im[:int(1.6 * im.shape[1])]))
            pool.append(dict(id=name, shot=n, kind=kind, file=str(f), print="exam"))
    return deal(pool, pool, folder), {c["id"]: c["id"] in bad for c in pool}
