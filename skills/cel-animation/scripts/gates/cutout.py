"""Cards for the question "cutout": printed.py has found something that goes along without bending; an eye says whether it is a person who should bend, or a door that may not. For films of which there is only the file.
Measured on 151 slides, lifts and stiff walks that readers had written down in an old version of a film: the program suspects three of four of them, nearly always at the right moment, but in every third shot of the film."""
from pathlib import Path

import cv2
import numpy as np

import exam_scenes
import printed
from material import card

MOST, WIDE = 2, 480                                            # suspicions of one shot; width of a picture
WAY = 24                                                       # points of 1920 that something has to travel: less is a breath


def cards(M, pieces, folder):
    if M.made:
        return []
    out, by = [], {}
    for q in printed.unbent(M, {p.key for p in pieces}):
        s, _, a, b, words, box = q
        way = float(next((w for w in words.replace("(", " ").split() if w.replace(".", "", 1).isdigit() and "points" in words.partition(w)[2][:8]), 0))
        if way >= WAY and (box[2] - box[0]) * (box[3] - box[1]) > .012 * 1920 * 1080:      # a strip of a sleeve is nobody
            by.setdefault(s, []).append((way * (box[2] - box[0]) * (box[3] - box[1]), a, b, box))
    seconds = {p.key: p.seconds for p in pieces}
    for s, Q in by.items():
        done = []
        for _, a, b, box in sorted(Q, key=lambda q: -q[0]):
            if len(done) == MOST or any(a <= y and b >= x for x, y in done):
                continue
            done.append((a, b))
            F = [a, (a + b) // 2, b]
            P = M.pictures([(s, f) for f in F], 1280)
            if len(P) < 3:
                continue
            out.append(dict(key=f"{s}-{a:03d}", piece=s, shot=s, seconds=seconds[s], file=three([P[s, f] for f in F], [v * P[s, a].shape[1] / 1920 for v in box], Path(folder) / f"cutout-{s}-{a:03d}.jpg")))
    return out


def three(P, box, file):
    """Three moments, cut out round the red frame. box: in points of these pictures."""
    h, w = P[0].shape[:2]
    x0, y0, x1, y1 = box
    wide = min(w, max(1.7 * (x1 - x0), 1.7 * (y1 - y0) * w / h, .5 * w))
    x, y = np.clip((x0 + x1 - wide) / 2, 0, w - wide), np.clip((y0 + y1 - wide * h / w) / 2, 0, h - wide * h / w)
    cut = []
    for p in P:
        im = p[int(y):int(y + wide * h / w), int(x):int(x + wide)].copy()
        cv2.rectangle(im, (max(1, int(x0 - x)), max(1, int(y0 - y))), (min(im.shape[1] - 2, int(x1 - x)), min(im.shape[0] - 2, int(y1 - y))), (40, 40, 255), 2)
        cut.append(cv2.resize(im, (WIDE, round(WIDE * h / w)), interpolation=cv2.INTER_AREA))
    return str(card(file, cut, letters=["1", "2", "3"]))


def planted(folder):
    """The people of the kit and the example film. The faulty ones are one drawing that goes along; healthy are a door, a car, a cloud, a camera that pans, and everybody who bends."""
    out = []
    film = [(n, {"what": [3]} if bad else {}, P, None) for n, (bad, P) in exam_scenes.film(3).items() if n != "ann sits down"]
    for name, truth, P, _ in exam_scenes.scene("cutout") + film:
        d = np.max([np.abs(p.astype(np.int16) - P[0]).max(2) for p in P[1:]], axis=0) > 28
        ys, xs = np.where(cv2.morphologyEx(d.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5))))
        box = [np.percentile(xs, 1), np.percentile(ys, 1), np.percentile(xs, 99), np.percentile(ys, 99)]
        out.append(({"key": name, "file": three(P, box, Path(folder) / f"cutout-{len(out)}.jpg")}, truth))
    return out
