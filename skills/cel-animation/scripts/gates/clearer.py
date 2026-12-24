"""Which take is clearer: the one in the film, or another one that lies in sounds/takes/ under the same name (ann-1.wav and takes/ann-1.b.wav)? Always asked in both orders; only what is said in both counts."""
from pathlib import Path

import numpy as np

import _talk
import ears
from night.waves import RATE

NAMES = ["the first", "the second"]
MOST = 2                                                       # other takes of one line that are asked about


def pair(key, shot, d, mine, other, name, seconds=1.):
    """Two cards: the take of the film first, and the same two the other way round."""
    gap, out = np.zeros((RATE, 2), "f4"), []
    for way, (a, b) in enumerate([(mine, other), (other, mine)]):
        file = _talk.save(_talk.file(d, "clearer", key, way), np.vstack([a, gap, b]))
        out.append({"key": f"{key}-{way}", "piece": key.partition("=")[0], "twin": f"{key}-{1 - way}", "shot": shot, "file": file, "seconds": seconds, "choices": {"which": NAMES}, "right": {"which": way},
                    "tell": {"which": f"The other one is the take {name}, in both orders: use that one"}})
    return out


def cards(m, P, d):
    out = []
    for p in _talk.recorded(m, P):
        f = Path(p.about["file"])
        for i, o in enumerate(sorted((f.parent / "takes").glob(f"{f.stem}.*"))[:MOST]):
            y, z = ears.load(f), ears.load(o)
            if len(y) and len(z):
                out += pair(f"{p.key}={i}", p.shots[0], d, _talk.level(y), _talk.level(z), o.name, p.seconds)
    return out


def planted(d):
    out = []
    for i, (_, _, y) in enumerate(_talk.spoken(d)):
        soft = [_talk.level(_talk.hall(y, 2., 0)), _talk.level(_talk.whisper(y))][i % 2]
        bad = i % 5 < 2                                        # the bad one is in the film; otherwise the good one, and the bad one was put aside
        for c in pair(f"p{i}", "x", d, soft if bad else y, y if bad else soft, "b"):
            out.append((c, {"which": True} if bad else {}))
    return out
