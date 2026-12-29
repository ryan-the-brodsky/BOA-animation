"""Cards for the question "undeclared": pictures of every shot of a film made here whose table names nobody. Every other question about bodies goes by the people of the table, so somebody who is painted into a place, or drawn as a thing (a hand
that lies on a letter), was seen by none of them. A shot that names people is shown whole by armsseen."""
from pathlib import Path

import cv2

import armsseen


def cards(M, pieces, folder):
    out = []
    for p in pieces if M.made else ():
        s = M.shot(p.key)
        if s.get("people"):
            continue
        F = armsseen.which(M, s)[:2]                           # of those that differ most: somebody may come only later
        P = M.pictures([(s["shot"], f) for f in F], wide=armsseen.WIDE)
        for f in F:
            file = Path(folder) / f"undeclared-{p.key}-{f:04d}.jpg"
            cv2.imwrite(str(file), P[s["shot"], f], [cv2.IMWRITE_JPEG_QUALITY, 90])
            out.append(dict(key=f"{p.key}-{f:04d}", piece=p.key, shot=p.key, file=str(file), seconds=p.seconds / len(F)))
    return out


def planted(folder):
    """Places of the example film: empty, and with somebody in them"""
    import exam_people as X
    import onedrawing as D
    home, out, places = Path(__file__).resolve().parents[2] / "assets" / "example-film" / "places", [], []
    Path(folder).mkdir(parents=True, exist_ok=True)
    W, H = armsseen.WIDE, round(armsseen.WIDE * 9 / 16)
    for n in ("stop_wide", "stop_ann", "stop_ben"):
        im = None
        for part in ("sky", "far", "ground", "back"):          # from the farthest to the nearest
            q = cv2.imread(str(home / f"{n}.{part}.png"), cv2.IMREAD_UNCHANGED)
            if q is None:
                continue
            a = q[:, :, 3:] / 255. if q.shape[2] == 4 else 1.
            im = q[:, :, :3].astype(float) if im is None else q[:, :, :3] * a + im * (1 - a)
        h, w = im.shape[:2]
        for x, y, k in ((0., 0., 1.), (.3, .3, .6)):
            c = im[int(y * h):, int(x * w):][:int(k * w * 9 / 16), :int(k * w)]
            places.append(cv2.resize(c.clip(0, 255).astype("uint8"), (W, H), interpolation=cv2.INTER_AREA))
    jobs = {n: (q[1], q[2], ("woman", "man")[i % 2]) for i, (n, q) in enumerate(X.meaning().items()) if n in ("waits", "hip", "points", "telephone", "walks", "sits")}
    T = X.draw(jobs)
    for i, (n, im) in enumerate([(None, q) for q in places] + list(zip(jobs, places))):
        im = im.copy()
        if n:
            if n not in T:
                continue
            t, who = T[n], jobs[n][2]
            x0, y0, x1, y1 = t["people"][who]["drawings"][0]["box"]
            one = D.layer(t, who, 0, (x0, y0, x1, y1), .8 * H / (y1 - y0))
            x, y, a = int((W - one.shape[1]) * (1 + i % 3) / 4), H - one.shape[0], one[:, :, 3:] / 255.
            im[y:, x:x + one.shape[1]] = (one[:, :, :3] * a + im[y:, x:x + one.shape[1]] * (1 - a)).astype("uint8")
        f = Path(folder) / f"undeclared-{i}.jpg"
        cv2.imwrite(str(f), im, [cv2.IMWRITE_JPEG_QUALITY, 90])
        out.append((dict(key=n or f"ok {i}", shot="exam", file=str(f), seconds=1), {"who": [2, 3]} if n else {}))
    return out
