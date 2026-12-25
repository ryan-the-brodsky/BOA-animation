"""Cards for the question "stillthere": two shots of the same place, close to each other in the film. Is everything still there that nobody has taken away? For films of which there is only the file; for films made
here goeson and arrive ask the storyboard. Eighteen readers of a finished film of 22 minutes found this kind of fault more often than any other, and no question asked for it."""
import tempfile
from pathlib import Path

import cv2
import numpy as np

import exam_scenes
import filmstats
from material import card, write, write_numbers

NEAR = 60                                                      # seconds between two shots, from which on anything may have happened
SAME, FAR, ALIKE = .04, .08, .55                               # share of the fields in which both have the same lines, within a scene and across scenes; share of the colours, where no line fits. Tried on 5687 pairs of a film of 343 shots
CLOSE = .55                                                    # an earlier picture that is so much nearer shows too little of the place
WIDE = 760                                                     # of each picture: a bottle on a table has to be seen


def ends(s):
    """The first and the last picture of a shot; not the very first and last, there may be a wipe."""
    return min(3, s["n"] - 1), max(0, s["n"] - 4)


def colours(p):
    q = cv2.cvtColor(cv2.resize(p, (160, 90), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2LAB)
    h = cv2.GaussianBlur(cv2.calcHist([q], [1, 2], None, [32, 32], [64, 192, 64, 192]), (3, 3), 0)
    return h / h.sum()


def pairs(M, want):
    """[(earlier shot, later shot)]: every shot with the last one before it that shows the same place, and with the one that shows most of it. Lines that fit (filmstats.Alike) say which shot is wider, colours only that it may be the same room."""
    S, K, seen, out = M.shots(), filmstats.Alike(), {}, []

    def points(s, end):
        """Lines and colours of both ends. Kept where the computer cleans up by itself: several processes cut the cards, and each needs the twenty shots before its own."""
        if s["shot"] not in seen:
            f = Path(tempfile.gettempdir()) / "stillthere-points" / f"{s['print']}.npz"
            if not f.exists():
                P = M.pictures([(s["shot"], x) for x in ends(s)], 640)
                f.parent.mkdir(parents=True, exist_ok=True)
                Q = [(*K.points(cv2.cvtColor(P[s["shot"], x], cv2.COLOR_BGR2GRAY)), colours(P[s["shot"], x])) for x in ends(s)]
                write_numbers(f, np.savez, **{f"{n}{i}": v for i, q in enumerate(Q) for n, v in zip("kpc", q) if v is not None})
            with np.load(f) as z:
                seen[s["shot"]] = [((z[f"k{i}"], z[f"p{i}"] if f"p{i}" in z else None), z[f"c{i}"]) for i in (0, 1)]
        return seen[s["shot"]][end]
    for j, s in enumerate(S):
        lines, room = [], None
        for a in reversed(S[:j]) if s["shot"] in want else ():
            if s["first"] - a["first"] - a["n"] > NEAR * M.fps:
                break
            (p, c), (q, d) = points(a, 1), points(s, 0)
            (same, size, _), like, scene = K(p, q, 640), float(np.minimum(c, d).sum()), a["scene"] == s["scene"]
            if same >= (SAME if scene else FAR) and like > .3:
                lines.append((a["shot"], same, min(size, 4.)))
            elif room is None and like >= ALIKE and scene and a["place"] == s["place"]:
                room = a["shot"]
        if lines:                                              # the newest comes first
            most = max(size for *_, size in lines)
            large = [q for q in lines if q[2] >= .7 * most]
            wide = next(a for a, same, _ in large if same >= .7 * max(q[1] for q in large))
            last = next((a for a, _, size in lines if size >= CLOSE), wide)
            out += [(a, s["shot"]) for a in dict.fromkeys((last, wide))]
        elif room:
            out.append((room, s["shot"]))
    return out


def cards(M, pieces, folder):
    out, by = [], {p.key: p for p in pieces}
    two_ = pairs(M, set(by)) if not M.made else []
    for k in by if not M.made else ():
        write(M.out / "corner" / f"{k}.json", [a for a, b in two_ if b == k])
    for a, b in two_:
        x, y = M.shot(a), M.shot(b)
        F = [(a, ends(x)[1]), (b, ends(y)[0])]
        P, gone = M.pictures(F, 1280), (y["first"] - x["first"] - x["n"]) / M.fps
        if all(f in P for f in F):
            out.append(dict(key=f"{a}-{b}", piece=b, shot=b, seconds=by[b].seconds, say="2 follows directly on 1" if gone < .1 else f"{gone:.0f} seconds with other pictures lie between 1 and 2",
                            file=two(Path(folder) / f"stillthere-{a}-{b}.jpg", [P[f] for f in F])))
    return out


def two(file, P):
    return str(card(file, [cv2.resize(p, (WIDE, round(WIDE * p.shape[0] / p.shape[1])), interpolation=cv2.INTER_AREA) for p in P], letters=["1  earlier", "2  later"]))


def planted(folder):
    """A table of the drawing kit, twice: once something is gone, has changed sides or is another one, once only the frame, the light or somebody's arm is different."""
    return [({"key": name, "say": "2 follows directly on 1", "file": two(Path(folder) / f"stillthere-{i}.jpg", P)}, truth) for i, (name, truth, P, _) in enumerate(exam_scenes.scene("stillthere"))]
