"""Cards for the question "unringed": the whole picture, and a ring round every hand that the program knows. Every other question about hands begins with a hand that somebody has named, so one that nobody has named was in none of them: the hand in the
mirror, the one that comes in at the edge, the third one of a figure that a file draws, the glove under the table. Here somebody counts what is really in the picture and lays it against the list.
For films made here, whose drawings say where the hands are. A shot whose table names nobody: undeclared."""
from pathlib import Path

import cv2
import numpy as np

import armsseen
import unmeasured as U

PICTURES = 2                                                   # of a shot: the one with most hands, and the one that is most unlike it
RED, WHITE = (40, 40, 225), (255, 255, 255)


def ringed(im, hands):
    """hands: [(x, y, radius)] in a picture 1920 wide -> the picture with a ring round each and a number beside it"""
    im, k = im.copy(), im.shape[1] / 1920
    for i, (x, y, r) in enumerate(hands, 1):
        p, r = (int(x * k), int(y * k)), max(9, int(r * k))
        for wide, c in ((6, WHITE), (3, RED)):
            cv2.circle(im, p, r, c, wide, cv2.LINE_AA)
        q = (min(im.shape[1] - 26, max(2, p[0] + int(.72 * r))), min(im.shape[0] - 6, max(22, p[1] - int(.72 * r))))
        for wide, c in ((6, WHITE), (2, RED)):
            cv2.putText(im, str(i), q, cv2.FONT_HERSHEY_SIMPLEX, .75, c, wide, cv2.LINE_AA)
    return im


def known(M, name):
    """{picture of the shot: [(x, y, radius)]}: every hand of which a drawing says where it is, also one that something covers"""
    out, tall = {}, U._tall(M)
    for figures in U.spots(M, name).values():
        for mine in figures:
            for f, (box, (_, high), hand) in mine.items():
                out.setdefault(f, [])
                if high >= U.TINY * tall:
                    out[f] += [(*hand[s], .55 * high) for s in ("left", "right") if hand.get(s) is not None and -.3 * high < hand[s][0] < 1920 + .3 * high and -.3 * high < hand[s][1] < tall + .3 * high]
    return out


def cards(M, pieces, folder):
    out = []
    for p in pieces if M.made else ():
        if not M.shot(p.key).get("people"):
            continue
        K = known(M, p.key)
        if not K:
            continue
        F = sorted(K)
        P = M.pictures([(p.key, f) for f in F], wide=armsseen.WIDE)
        best = max(F, key=lambda f: (len(K[f]), -abs(f - F[len(F) // 2])))
        X = [cv2.resize(cv2.cvtColor(P[p.key, f], cv2.COLOR_BGR2GRAY), (32, 18), interpolation=cv2.INTER_AREA).astype(np.float32) for f in F]
        away = [float(np.percentile(np.abs(x - X[F.index(best)]), 96)) for x in X]
        far = F[int(np.argmax(away))]
        for f in [best, far][:PICTURES] if max(away) >= armsseen.LEAST and far != best else [best]:
            file = Path(folder) / f"unringed-{p.key}-{f:04d}.jpg"
            cv2.imwrite(str(file), ringed(P[p.key, f], K[f]), [cv2.IMWRITE_JPEG_QUALITY, 90])
            out.append(dict(key=f"{p.key}-{f:04d}", piece=p.key, shot=p.key, file=str(file), seconds=p.seconds, say=f"{len(K[f])} rings" if K[f] else "no ring: by the list no hand is in this picture"))
    return out


# -------------------------------------------------------------------- the exam
def _two(T, jobs, a, b, W, H, mirrored=False):
    """Two exam people side by side on paper, and where their hands are"""
    import onedrawing as D
    im, hands = np.full((H, W, 3), D.PAPER, np.uint8), []
    for i, n in enumerate((a, b)):
        t, who = T[n], jobs[n][2]
        d = t["people"][who]["drawings"][0]
        x0, y0, x1, y1 = d["box"]
        k = .84 * H / (y1 - y0)
        one = D.layer(t, who, 0, (x0, y0, x1, y1), k)
        flip = mirrored and i == 1
        if flip:
            one = one[:, ::-1]
        one = one[:, :W // 2]
        x, y, al = int(W * (.25 + .5 * i) - one.shape[1] / 2), H - one.shape[0], one[:, :, 3:] / 255.
        x = min(max(0, x), W - one.shape[1])
        im[y:, x:x + one.shape[1]] = (one[:, :, :3] * al + im[y:, x:x + one.shape[1]] * (1 - al)).astype(np.uint8)
        for s in ("left", "right"):
            J = {q: (np.array(d["joints"][f"{s} {q}"], float) - (x0, y0)) * k for q in ("elbow", "wrist")}
            h = U._hand(*J["elbow"], *J["wrist"], d["head"] * k)
            hx = one.shape[1] - h[0] if flip else h[0]
            z = 1920 / W
            hands.append(((x + hx) * z, (y + h[1]) * z, .55 * d["head"] * k * z))
    if mirrored:                                               # the second one hangs in a frame on the wall
        cv2.rectangle(im, (W // 2 + 6, 6), (W - 8, H - 8), (60, 90, 120), 9)
    return im, hands


def planted(folder):
    import exam_people as X
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    W, H = armsseen.WIDE, round(armsseen.WIDE * 9 / 16)
    jobs = {n: (q[1], q[2], ("woman", "man")[i % 2]) for i, (n, q) in enumerate(X.meaning().items()) if n in ("waits", "hip", "points", "telephone", "walks", "sits", "cheers", "scratches")}
    T, out = X.draw(jobs), []
    pairs = [q for q in (("waits", "hip"), ("points", "telephone"), ("walks", "scratches"), ("cheers", "sits"), ("telephone", "waits"), ("hip", "points")) if all(n in T for n in q)]
    for i, (a, b) in enumerate(pairs):
        for how in (None, ("one without a ring", "in the mirror", "an empty ring")[i % 3]):
            im, hands = _two(T, jobs, a, b, W, H, mirrored=how == "in the mirror")
            truth = {}
            if how == "one without a ring":
                hands, truth = hands[:3], {"extra": [2]}
            elif how == "in the mirror":
                hands, truth = hands[:2], {"extra": [1, 2]}
            elif how:
                hands, truth = hands + [(960, 130, hands[0][2])], {"empty": [1]}
            f = folder / f"unringed-{i}-{'bad' if how else 'ok'}.jpg"
            cv2.imwrite(str(f), ringed(im, hands), [cv2.IMWRITE_JPEG_QUALITY, 90])
            out.append((dict(key=f"{how or 'ok'} {a} {b}", shot="exam", file=str(f), seconds=1, say=f"{len(hands)} rings"), truth))
    return out
