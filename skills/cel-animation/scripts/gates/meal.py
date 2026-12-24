"""Cards for the question "meal": eight pictures of a shot in which somebody eats, drinks or kisses, as the table or the storyboard says. Works for any film. Page: systems/4-movement.md"""
import re
from pathlib import Path

import cv2
import numpy as np

from material import card

WORDS = re.compile(r"\b(drinks?|drinking|sips?|sipping|gulps?|swallow\w*|eats?|eating|bites?|biting|chew\w*|lick\w*|taste[sd]?|tasting|kiss\w*|smok\w+|forks?|spoons?|straws?|glass(es)? of|glass|cups?|mugs?|bottles?|wine|champagne|coffee|tea|soup|cigar\w*)\b", re.I)
NOT = re.compile(r"\b(looks?|over|through|his|her|with|in|wears?|and|takes? off|pushes?|cleans?) (his |her |the )?glasses\b", re.I)
LONG = 130                                                     # pictures: a longer shot gives two cards


def about(s):
    return " ".join(str(x) for x in (s.get("what"), s.get("because"), *(a[1] for a in s.get("alive") or () if isinstance(a, (list, tuple)) and len(a) > 1), *(q["says"] for q in s.get("says") or ())) if x)


def cards(M, pieces, folder):
    out = []
    for p in pieces:
        s = M.shot(p.key)
        if not WORDS.search(NOT.sub(" ", about(s))) or s["n"] < 8:
            continue
        parts = max(1, min(3, round(s["n"] / LONG)))
        for k in range(parts):
            a, b = s["n"] * k // parts, s["n"] * (k + 1) // parts - 1
            F = [int(round(x)) for x in np.linspace(a + 1, b - 1, 8)]
            P = M.pictures([(s["shot"], f) for f in F], 960)
            P = [cv2.resize(P[s["shot"], f], (480, 270), interpolation=cv2.INTER_AREA) for f in F if (s["shot"], f) in P]
            if len(P) == 8:
                f = card(Path(folder) / f"meal-{p.key}-{k + 1}.jpg", P, across=2, letters=[str(i) for i in range(1, 9)])
                out.append(dict(key=f"{p.key}-{k + 1}", piece=p.key, shot=p.key, seconds=p.seconds, file=str(f)))
    return out
