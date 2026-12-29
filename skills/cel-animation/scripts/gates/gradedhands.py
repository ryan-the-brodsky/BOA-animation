"""Cards for the question "gradedhands": every hand that no checker of hands was shown (swarm.unmeasured), above all the hands of somebody drawn flat by a file of the film. A grade from 0 to 10 against four sound hands, and no yes or no: asked "does it stay
or go back?" a checker lets a weak hand stay; asked for its weakest thing and a grade, it looks. 4 and less is a fault, 5 to 7 wait for a written answer for each hand, 8 and more pass. Two readers do not give the same grade, so one alone is no proof. Every page holds a hand that
is plainly bad and one that is good; whoever misjudges them is not believed about the others.
Does the drawing say where the hand is (c.arm, c.hand, joints)? Then it is cut out large, beside its person. Else the person alone is shown, as large as possible: better a c.arm with three points.
In the film a hand shorter than SMALL is a small thing, and the checker sees it enlarged: a low grade is no fault then, it asks for somebody who looks at the picture itself."""
from pathlib import Path

import cv2
import numpy as np

import armsseen
import swarm
import unmeasured as U
from handform import SMALL                                     # points in a picture 1920 x 1080: nobody sees the fingers of a smaller hand

HAND = .75                                                     # a hand is so long, in heads
TALL, SIDE = 900, 620                                          # a person alone on a card; a hand cut out
GOOD, BAD = [("points", "right"), ("walks", "right"), ("waits", "right"), ("hip", "right"), ("sits", "right"), ("scratches", "right"), ("telephone", "right"), ("belly", "right")], ["sausages", "lump", "sausages", "spikes"]
FREE = [("waits", "right"), ("walks", "right"), ("points", "left"), ("cheers", "right"), ("cheers", "left")]      # hands before the empty paper: here another hand can be put in without a seam


def waits(M, p):
    return U.waits(M, p)


def _cell(im, box, high, wide):
    h, w = im.shape[:2]
    x0, y0, x1, y1 = (int(v) for v in box)
    x0, y0 = min(max(0, x0), w - 24), min(max(0, y0), h - 24)
    c = im[y0:max(y0 + 24, min(h, y1)), x0:max(x0 + 24, min(w, x1))]
    z = min(high / c.shape[0], wide / c.shape[1])
    return cv2.resize(c, None, fx=z, fy=z, interpolation=cv2.INTER_AREA if z < 1 else cv2.INTER_CUBIC)


def picture(im, box, head, hand, file):
    """hand: its middle, or None. -> the card: the person with a thin red box round the hand, and beside it the hand"""
    k, (x0, y0, x1, y1), high = im.shape[1] / 1920, box, head[1]
    top, m = min(y0, head[0][1]), .25 * high
    body = [k * v for v in (x0 - m, top - m, x1 + m, min(y1 + m, top + U.BODY * high))]
    if hand is None:
        cells = [_cell(im, body, TALL, 1000)]
    else:
        r, t, mark = k * .62 * high, max(2, im.shape[1] // 480), im.copy()
        q = [k * hand[0] - r, k * hand[1] - r, k * hand[0] + r, k * hand[1] + r]
        cv2.rectangle(mark, (int(q[0]), int(q[1])), (int(q[2]), int(q[3])), (30, 30, 230), t)
        cells = [_cell(mark, [min(body[0], q[0]), min(body[1], q[1]), max(body[2], q[2]), max(body[3], q[3])], SIDE, 460), _cell(im, q, SIDE, SIDE)]
    tall = max(c.shape[0] for c in cells)
    cv2.imwrite(str(file), np.hstack([cv2.copyMakeBorder(c, 0, tall - c.shape[0], 0, 10, cv2.BORDER_CONSTANT, value=(255, 255, 255)) for c in cells]), [cv2.IMWRITE_JPEG_QUALITY, 92])
    return str(file)


def _seen(hand, high, tall):
    return -.2 * high < hand[0] < 1920 + .2 * high and -.2 * high < hand[1] < tall + .2 * high


def cards(M, pieces, folder):
    import cards as C
    q = C.forms(["gradedhands"])["gradedhands"]["ask"][0]
    out = []
    for p, side, f, small, known, card in seen(M, pieces, folder, "gradedhands"):
        weights = [min(a[1], 1) if small else a[1] for a in q["answers"][:8]] + [0] * 3 + [int(known)]
        out.append({**card, "weights": {q["id"]: weights}, "says": {q["id"]: [f"{side if known else 'a'} hand, {a[2]}" + (", but it is small in the film: look at the picture itself" if small and n < 8 else "") for n, a in enumerate(q["answers"])]}})
    return out


def seen(M, pieces, folder, name_):
    """[(piece, side, picture of the shot, is the hand small, does the drawing say where it is, the card)] of every hand that the checkers of arms were not shown. Two questions look at the same pictures (gradedhands, handfacts)"""
    out, by, tall = [], {}, U._tall(M)
    for p in pieces:
        if lost := [x.split()[0] for x in U.parts(M, p) if x.endswith("hand")]:
            by.setdefault(p.shots[0], []).append((p, lost))
    for name, Q in by.items():
        where = U.spots(M, name)
        want = [(p, lost, i, {f: v for f, v in mine.items() if U._in(*v[:2], tall)}) for p, lost in Q for i, mine in enumerate(where.get(p.about["who"], ()))]
        F = {(name, f) for *_, mine in want for f in mine}
        P = M.pictures(sorted(F), 1920) if F else {}
        for p, lost, i, mine in want:
            T = sorted(f for f in mine if (name, f) in P)
            if mine and not T:
                raise U.Wrong(f"{name}: not one picture of this shot could be read, so nobody can look at the hands of {p.about['who']}")
            for side in lost:
                S = [f for f in T if mine[f][2][side] is not None]
                blind = [f for f in T if f not in S] if side == lost[0] or any(mine[f][2][lost[0]] for f in T) else []      # both hands of somebody of whom no wrist is known are on one card
                for known, some in ((True, [f for f in S if _seen(mine[f][2][side], mine[f][1][1], tall)]), (False, blind)):
                    if not some:
                        continue
                    r = lambda f: [mine[f][2][side][0] - .62 * mine[f][1][1], mine[f][2][side][1] - .62 * mine[f][1][1], mine[f][2][side][0] + .62 * mine[f][1][1], mine[f][2][side][1] + .62 * mine[f][1][1]] if known else mine[f][0]
                    for f in (some[j] for j in armsseen.choose([U._small(P[name, f], r(f)) for f in some], U.EVERY)):
                        box, head, hand = mine[f]
                        key = f"{p.key}{f'-{i}' if i else ''}-{side if known else 'hands'}-{f:03d}"
                        out.append((p, side, f, HAND * head[1] < SMALL, known, dict(key=key, piece=p.key, shot=name, file=picture(P[name, f], box, head, hand[side] if known else None, Path(folder) / f"{name_}-{key}.jpg"), seconds=p.seconds,
                                                                                    say="the hand in the red box, large on the right" if known else "the hands of this person; the weaker one counts")))
    return out


# -------------------------------------------------------------------- the exam, and the two known hands of a page
def _one(t, who, side, how, dice=0):
    """One hand of the exam people as a card shows it: (picture, box, head, middle of the hand)"""
    import exam_people as X
    import onedrawing as D
    d = t["people"][who]["drawings"][0]
    x0, y0, x1, y1 = d["box"]
    k = 1000 / (y1 - y0)
    b, h = (x0 - 260 / k, y0 - 260 / k, x1 + 260 / k, y1 + 20 / k), d["head"] * k
    J = {a: (np.array(v, float) - b[:2]) * k for a, v in d["joints"].items()}
    im = D.layer(t, who, 0, b, k)
    if how:
        im = spoiled(im, J, how, h, side, X.CAST[who]["skin"])
    one = D.on_paper(im)
    z, hand = 1920 / one.shape[1], _middle(J, side, h)
    crown = J.get("crown", [np.mean([J["left shoulder"][0], J["right shoulder"][0]]), 260.])
    return one, [260 * z, 260 * z, (one.shape[1] - 260) * z, one.shape[0] * z], ([crown[0] * z, 260 * z], h * z), [v * z for v in hand]


def _middle(J, side, h):
    return U._hand(*J[f"{side} elbow"], *J[f"{side} wrist"], h)


def spoiled(im, J, how, h, side, skin):
    """The hand itself goes, and something no hand is comes in its place. sausages: four equal fingers like a comb. lump: a ball. spikes: five points on a stump"""
    out, ink = im.copy(), (34, 30, 30)
    skin = [int(skin[i:i + 2], 16) for i in (4, 2, 0)]
    for w in (side,):
        e, r = J[f"{w} elbow"], J[f"{w} wrist"]
        way = (r - e) / max(1., np.linalg.norm(r - e))
        over, at = np.array([-way[1], way[0]]), lambda a, b=0.: tuple(int(v) for v in r + way * a * h + np.array([-way[1], way[0]]) * b * h)
        cv2.line(out, at(.16), at(.8), (0, 0, 0, 0), int(.6 * h), cv2.LINE_8)      # what was the hand
        for more, c in ((.03 * h, ink), (0, skin)):
            if how == "lump":
                cv2.circle(out, at(.3), int(.27 * h + more / 2), (*c, 255), -1, cv2.LINE_AA)
                continue
            cv2.line(out, at(.05), at(.28), (*c, 255), int(.4 * h + more), cv2.LINE_AA)
        for i in range(0 if how == "lump" else 4 if how == "sausages" else 5):
            b = (i - 1.5) * .125 if how == "sausages" else (i - 2) * .1
            if how == "sausages":
                for more, c in ((.03 * h, ink), (0, skin)):
                    cv2.line(out, at(.34, b), at(.72, b), (*c, 255), max(2, int(.1 * h + more)), cv2.LINE_AA)
            else:
                T = np.array([at(.3, b - .06), at(.3, b + .06), at(.85, b * 2.2)], np.int32)
                cv2.fillPoly(out, [T], (*skin, 255), cv2.LINE_AA)
                cv2.polylines(out, [T], True, (*ink, 255), max(2, int(.02 * h)), cv2.LINE_AA)
    return out


def _people():
    import exam_people as X
    return X.draw({f"{n} {who}": (*X.meaning()[n][1:], who) for n in dict.fromkeys(g[0] for g in GOOD + FREE) for who in ("woman", "man")})


def _card(T, n, side, how, file):
    return dict(key=f"{how or 'ok'} {n} {side}", shot="exam", file=picture(*_one(T[n], n.split()[-1], side, how), file), say="the hand in the red box, large on the right", seconds=1)


def known(folder, dice):
    """For one page: a hand that is plainly none, and a good one"""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    T = _people()
    n, side = dice.choice([g for g in GOOD if f"{g[0]} man" in T])
    who, tag = dice.choice(("woman", "man")), dice.randrange(10 ** 6)
    m, other = dice.choice(FREE)
    return [(_card(T, f"{m} {who}", other, dice.choice(BAD), folder / f"known-{tag}-a.jpg"), False), (_card(T, f"{n} {who}", side, None, folder / f"known-{tag}-b.jpg"), True)]


def planted(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    T, L = _people(), [(f"{n} {('woman', 'man')[i % 2]}", s, None) for i, (n, s) in enumerate(GOOD)]
    L += [(f"{n} {('man', 'woman')[i % 2]}", s, BAD[i % len(BAD)]) for i, (n, s) in enumerate(FREE + FREE[:3])]
    return [(_card(T, n, s, how, folder / f"gradedhands-{i}.jpg"), {"hand": list(range(7))} if how else {}) for i, (n, s, how) in enumerate(L) if n in T]
