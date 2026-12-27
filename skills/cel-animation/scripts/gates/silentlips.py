"""Cards for the question "silentlips": twelve pictures out of two or three seconds of a shot without words in the shot list. Does a mouth talk all the same? Then the lips are wrong, or the list
lacks a line: nobody here can hear. For films of which there is only the file, with the words in the column "says" of shots.csv. Page: acting.md"""
from pathlib import Path

import cv2
import numpy as np

import exam_scenes
from material import Material, card

LEAST, LONG, MOST = .8, 48, 3                                  # seconds that a shot has to last; pictures on one card; cards of one shot
MANY, ACROSS, WIDE = 12, 3, 500                                # pictures on a card, side by side, and how wide each one is


def cards(M, pieces, folder):
    if M.made or not pieces:
        return []
    if not pieces[0].about["words known"]:
        if pieces[0].key == M.shots()[0]["shot"]:              # several processes cut the cards: one of them says it
            print("   silentlips asks nothing: fewer than a third of the shots in shots.csv have words in the column says, so nobody knows where the film is silent")
        return []
    out = []
    for p in pieces:
        s = M.shot(p.key)
        if s["says"] or p.seconds < LEAST:
            continue
        parts = max(1, min(MOST, round(s["n"] / LONG)))
        for k in range(parts):
            F = moments(s["n"] * k // parts, s["n"] * (k + 1) // parts)
            P = M.pictures([(p.key, f) for f in F], 1280)
            if f := sheet([P[p.key, f] for f in F if (p.key, f) in P], Path(folder) / f"silentlips-{p.key}-{k + 1}.jpg"):
                out.append(dict(key=f"{p.key}-{k + 1}", piece=p.key, shot=p.key, seconds=p.seconds, file=f))
    return out


def moments(a, b):
    return [int(round(x)) for x in np.linspace(a + 1, b - 2, MANY)]


def sheet(P, file):
    """The pictures, cut out round everything that moves, so that a mouth is as large as it can be. None: nothing moves, so no lips do."""
    if len(P) < MANY:
        return None
    h, w = P[0].shape[:2]
    m = np.max([np.abs(q.astype(np.int16) - P[0]).max(2) for q in P[1:]], axis=0) > 28
    ys, xs = np.where(cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3))))
    if len(xs) < 30:
        return None
    k = min(w, max(1.25 * np.ptp(xs), 1.25 * np.ptp(ys) * w / h, .4 * w))
    x, y = np.clip((xs.min() + xs.max() - k) / 2, 0, w - k), np.clip((ys.min() + ys.max() - k * h / w) / 2, 0, h - k * h / w)
    cut = [cv2.resize(q[int(y):int(y + k * h / w), int(x):int(x + k)], (WIDE, round(WIDE * h / w)), interpolation=cv2.INTER_AREA) for q in P]
    return str(card(file, cut, across=ACROSS, letters=[str(i + 1) for i in range(len(P))]))


def planted(folder):
    """The people of the kit, and the example film: the shots in which somebody speaks are shown as if nobody did."""
    M = Material(exam_scenes.KIT / "example-film")
    rows = [(n, truth, P) for n, truth, P, _ in exam_scenes.scene("silentlips")]
    for name, shot, a, truth in ("ann asks", "101", (94, 132), 3), ("ben answers", "102", (46, 94), 3), ("ann decides", "103", (66, 94), 3), ("ok ben waits", "102", (0, 44), 0), ("ok ann gets up", "104", (0, 44), 0):
        F = moments(*a)
        P = M.pictures([(shot, f) for f in F], 1280)
        rows.append((name, {"lips": [truth]} if truth else {}, [P[shot, f] for f in F]))
    return [({"key": n, "file": f}, truth) for i, (n, truth, P) in enumerate(rows) if (f := sheet(P, Path(folder) / f"silentlips-{i}.jpg"))]
