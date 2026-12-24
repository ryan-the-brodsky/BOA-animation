"""Cards for the question "cutout": printed.py has found something that goes along without bending; an eye says whether it is a person who should bend, or a door that may not. For films of which there is only the file.
Measured on 151 slides, lifts and stiff walks that readers had written down in an old version of a film: the program suspects three of four of them, nearly always at the right moment, but in every third shot of the film."""
from pathlib import Path

import cv2
import numpy as np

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
            h, w = P[s, a].shape[:2]
            k = w / 1920
            x0, y0, x1, y1 = (v * k for v in box)
            wide = min(w, max(1.7 * (x1 - x0), 1.7 * (y1 - y0) * w / h, .5 * w))
            x, y = np.clip((x0 + x1 - wide) / 2, 0, w - wide), np.clip((y0 + y1 - wide * h / w) / 2, 0, h - wide * h / w)
            cut = []
            for f in F:
                im = P[s, f][int(y):int(y + wide * h / w), int(x):int(x + wide)].copy()
                cv2.rectangle(im, (max(1, int(x0 - x)), max(1, int(y0 - y))), (min(im.shape[1] - 2, int(x1 - x)), min(im.shape[0] - 2, int(y1 - y))), (40, 40, 255), 2)
                cut.append(cv2.resize(im, (WIDE, round(WIDE * h / w)), interpolation=cv2.INTER_AREA))
            out.append(dict(key=f"{s}-{a:03d}", piece=s, shot=s, seconds=seconds[s], file=str(card(Path(folder) / f"cutout-{s}-{a:03d}.jpg", cut, letters=["1", "2", "3"]))))
    return out
