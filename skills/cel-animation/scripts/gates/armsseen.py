"""Cards for the question "armsseen": whole pictures of a shot, as the audience sees them. No finder stands between the film and the checker, so whoever a finder does not know is asked about all the same.
(In a finished film the finder had known nobody in 123 of 347 shots. They counted as checked, and in one of them the director stumbled over an arm that grew out of a lapel.)
Which pictures: the ones of the shot that differ most, three, or four of a long one."""
from pathlib import Path

import cv2
import numpy as np

MOST, LONG, LEAST = 3, 200, 18.                                # pictures of a shot; from so many on one more; two pictures that differ less (0 to 255, at the 96th of 100 places) show the same pose
WIDE, LOOKS = 1100, 24                                         # width of a card; of a film made here so many small pictures of a shot are compared
NOBODY = ("-", "nobody")


def choose(X, most=MOST, least=LEAST):
    """X: small prints of the pictures, in order -> the places of those that differ most: first the middle one, then always the one farthest from those we have"""
    X = np.asarray(X, np.float32).reshape(len(X), -1)
    got = [len(X) // 2]
    while len(got) < min(most, len(X)):
        away = np.min([np.percentile(np.abs(X - X[j]), 96, axis=1) for j in got], axis=0)
        i = int(np.argmax(away))
        if away[i] < least:
            break
        got.append(i)
    return sorted(got)


def which(M, s):
    """The numbers of the pictures of this shot that are shown. Its first and last three may still be a change from the shot before."""
    n = s["n"]
    a, b = min(3, n // 4), n - min(3, n // 4)
    most = MOST + (n > LONG)
    if M.made:
        F = sorted({int(round(x)) for x in np.linspace(a, b - 1, min(LOOKS, b - a))})
        P = M.pictures([(s["shot"], f) for f in F], wide=320)
        X = [cv2.resize(cv2.cvtColor(P[s["shot"], f], cv2.COLOR_BGR2GRAY), (32, 18), interpolation=cv2.INTER_AREA) for f in F]
    else:
        F = list(range(a, b, max(1, (b - a) // 60)))
        X = M.small()[[s["first"] + f for f in F]]
    return [F[i] for i in choose(X, most)]


def cards(M, pieces, folder):
    out = []
    for p in pieces:
        s = M.shot(p.key)
        who = s.get("people")
        if (M.made and not who) or (who and all(str(w).strip() in NOBODY for w in who)):
            continue                                           # the table of the film itself says that nobody is there. That a finder has found nobody does not count
        F = which(M, s)
        P = M.pictures([(s["shot"], f) for f in F], wide=WIDE)
        for f in F:
            file = Path(folder) / f"armsseen-{p.key}-{f:04d}.jpg"
            cv2.imwrite(str(file), P[s["shot"], f], [cv2.IMWRITE_JPEG_QUALITY, 90])
            out.append(dict(key=f"{p.key}-{f:04d}", piece=p.key, shot=p.key, file=str(file), seconds=p.seconds / len(F)))
    return out


def planted(folder):
    """The people of the exam of "wholearms" in a picture as large as a real one: an arm out of the chest, one that is far too long, a stub; and sound ones."""
    import wholearms as W
    out, home = [], Path(folder) / "people"
    home.mkdir(parents=True, exist_ok=True)
    for i, (c, truth) in enumerate(W.planted(home)):
        how = c["key"].split()[0]
        if how not in ("ok", "chest", "long", "stub"):
            continue
        im = cv2.imread(c["file"])[W.STRIP:]                   # without the strip with the arrow
        h, w = round(WIDE * 9 / 16), WIDE
        k = min(.96 * h / im.shape[0], .9 * w / im.shape[1])
        im = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
        z = np.full((h, w, 3), im[2, 2], np.uint8)
        x = (w - im.shape[1]) * (1 + i % 3) // 4
        z[h - im.shape[0]:, x:x + im.shape[1]] = im
        f = Path(folder) / f"armsseen-{i}.jpg"
        cv2.imwrite(str(f), z, [cv2.IMWRITE_JPEG_QUALITY, 90])
        out.append((dict(key=c["key"], shot="exam", file=str(f), seconds=1), {"start": "either", "length": "either", "elbow": "either", "viewer": [1, 2, 3]} if truth else {}))
    return out


def pairs(both, folder):
    """Real ones, for cards.py exam armsseen pairs=FOLDER: whole pictures. both: [(name, picture, was it named?)] -> [(card, truth)]"""
    out = []
    Path(folder).mkdir(parents=True, exist_ok=True)
    for i, (n, im, bad) in enumerate(both):
        f = Path(folder) / f"armsseen-{i}.jpg"
        k = WIDE / im.shape[1]
        cv2.imwrite(str(f), cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC), [cv2.IMWRITE_JPEG_QUALITY, 90])
        out.append((dict(key=f"{n}{'*' if bad else ''}", shot="exam", file=str(f), seconds=1), {"start": "either", "length": "either", "elbow": "either", "viewer": [1, 2, 3]} if bad else {}))
    return out
