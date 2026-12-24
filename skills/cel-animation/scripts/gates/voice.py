"""Every recorded line for itself, and beside the other lines of the same person: broken, clipped, whispered, in an empty hall, with a hum, too soft, too fast, the voice of another age or sex, of somebody else.

The limits come from 152 lines that a client had accepted (one film, 20 voices, much shouting) and from 15 he had refused as "whispery, close to the microphone". "99 of 100" below: of the accepted ones."""
import re

import numpy as np

import ears

FLAT, PILE = .06, .7                                           # ears.flat and ears.pile: accepted at most 0 and 0.5; cut off at 0.8 of its height a line has 0.06 to 14, at half its height 0.4 to 140
BREATH, HISS = .5, (.64, -15)                                  # share of the loud parts that has a pitch; and with it the energy over 5,000 Hz in dB. Finds 13 of the 15 refused ones, names 1 of the 78 accepted ones that last 1.5 s
HALL = .31                                                     # seconds from 10 to 30 dB under the voice: 99 of 100 accepted ones fall quicker; in a hall of 1.2 seconds nine of ten do not
HUM = -32                                                      # dB under the voice: accepted at most -34
SOFT, SOFTER = -8, -12                                         # dB beside the usual loudness of the same person: 95 and 98 of 100 lie over it
FAST, SLOW = 8., 1.8                                           # syllables a second: accepted 2.6 to 7.6, for four syllables and more
EDGE, GAP = .8, 1.2                                            # seconds of silence before or after, and inside: accepted at most 0.67 and 0.85
HIGH_MAN, LOW_WOMAN, LOW_CHILD = 300, 135, 190                 # cycles a second, for a line that is not shouted: 97 of 100 calm lines of men lie under 300; women speak at 165 to 255, children of ten at 210 to 300 (textbooks)
USUAL_MAN = 235                                                # the middle of all calm lines of one man: accepted at most 230
OTHER = 1.35, 1.6                                              # how much nearer the colour of the voice is to somebody else than to the own lines: 98 of 100 accepted lines lie under 1.3


def look(m, P):
    L = ears.lines(m)
    calm = lambda p, q: "!" not in p.about["says"] and not re.search(r"\b[A-Z]{3,}\b", p.about["says"]) and q["talk"] > .8 and q["voiced"] > .5
    good = {k: v for k, v in L.items() if "broken" not in v[1]}
    by = {}
    for k, (p, q, c) in good.items():
        by.setdefault(p.about["who"], []).append(k)
    out = {}
    for p in P:
        if p.key not in L:                                     # no recording: the gate "voices" says so
            continue
        _, q, c = L[p.key]
        who, says = p.about["who"], []
        name = f"{who}, \"{p.about['says'][:40]}\" ({p.about['row'].get('file')})"
        if "broken" in q:
            out[p.key] = {"weight": 3, "say": f"{name}: the recording is of no use, {q['broken']}"}
            continue
        add = lambda w, t: says.append((w, t))
        n, one = ears.syllables(p.about["says"]), ears.person(m.home, who)
        others = [good[k][1] for k in by[who] if k != p.key]
        if q["flat"] > FLAT or q["pile"] > PILE or q["peak"] > .1:
            add(2, "its peaks are cut off, it rattles. Record or make it again with less level")
        if q["talk"] >= 1.5 and (q["voiced"] < BREATH or q["voiced"] < HISS[0] and q["air"] > HISS[1]) or q["talk"] >= .7 and q["voiced"] < .3:
            add(2, f"it is whispered, close to the microphone: only {100 * q['voiced']:.0f} % of it has a voice. Ask for somebody who speaks to a person across the table")
        if q["rings"] > HALL and q["talk"] > .7:
            add(2, f"it rings {q['rings']:.2f} s after a word, as in an empty hall. The room belongs to the place, never to the recording")
        if q["hum"] > HUM:
            add(1, f"there is a steady tone under it, {-q['hum']:.0f} dB under the voice")
        if len(others) >= 2:
            under = q["loud"] - float(np.median([o["loud"] for o in others]))
            if under < SOFT and "loud" not in p.about["row"]:
                add(2 if under < SOFTER and not p.about["says"].rstrip().endswith(("...", "…")) else 1, f"it is {-under:.0f} dB softer than the other lines of {who}: too quiet, it has to be said clearer")
        if n >= 4 and q["speed"] > FAST:
            add(2, f"{q['speed']:.1f} syllables a second: too fast to understand")
        elif n >= 4 and q["speed"] < SLOW:
            add(1, f"{q['speed']:.1f} syllables a second: it drags, or there is more in the recording than the words")
        if max(q["before"], q["after"]) > EDGE:
            add(1, f"there are {q['before']:.1f} s of silence before it and {q['after']:.1f} s after it: cut them off, the line comes late")
        if q["gap"] > GAP:
            add(1, f"there is a hole of {q['gap']:.1f} s in it")
        if q["pitch"] and calm(p, q):
            grown, usual = one.get("age", 0) >= 16, [o["pitch"] for k, o in ((k, good[k][1]) for k in by[who]) if calm(good[k][0], o)]
            is_ = f"{who} is {'a man' if one.get('sex') == 'm' else 'a woman'} of {one.get('age')}" if grown else f"{who} is {one.get('age')} years old"
            if grown and one.get("sex") == "m" and (q["pitch"] > HIGH_MAN or len(usual) > 2 and np.median(usual) > USUAL_MAN):
                add(2, f"{is_}, and this voice speaks at {q['pitch']:.0f} cycles a second: that is a woman or a child")
            elif grown and one.get("sex") == "f" and q["pitch"] < LOW_WOMAN:
                add(2, f"{is_}, and this voice speaks at {q['pitch']:.0f} cycles a second: that is a man")
            elif 0 < one.get("age", 0) <= 11 and q["pitch"] < LOW_CHILD:
                add(2, f"{is_}, and this voice speaks at {q['pitch']:.0f} cycles a second: that is a grown person")
        if c is not None and (o := stranger(p.key, by, good)):
            far, near = o
            if far > OTHER[0]:
                add(2 if far > OTHER[1] else 1, f"it sounds more like {near} than like the other lines of {who}. Is it the right voice?")
        if says:
            out[p.key] = {"weight": max(w for w, _ in says), "say": f"{name}: " + "; ".join(t for _, t in sorted(says, key=lambda s: -s[0])), "numbers": {k: q[k] for k in ("loud", "pitch", "voiced", "air", "rings", "speed") if k in q}}
    return out


def stranger(key, by, good):
    """(how much farther this line lies from the own ones than from those of somebody else, that person), if both have at least four that last long enough."""
    long = lambda ks: [k for k in ks if good[k][2] is not None and good[k][1]["talk"] > .8 and k != key]
    who, sets = good[key][0].about["who"], {w: long(ks) for w, ks in by.items()}
    sets = {w: ks for w, ks in sets.items() if len(ks) >= 4}
    if who not in sets or len(sets) < 2 or good[key][1]["talk"] <= .8:
        return None
    spread = np.mean([np.std([good[k][2] for k in ks], 0) for ks in sets.values()], 0) + 1e-6
    far = {w: float(np.linalg.norm((np.array(good[key][2]) - np.mean([good[k][2] for k in ks], 0)) / spread)) for w, ks in sets.items()}
    own = far.pop(who)
    near = min(far, key=far.get)
    return own / far[near], near
