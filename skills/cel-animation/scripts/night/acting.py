"""What a face does over time: the changes in the table, the mouth of a line that is spoken, and the blinks.

A person moves on twos: one drawing for two frames. Between two faces lies one drawing in between, more would look like rubber.
A mouth reads better one frame before its sound than one frame after it."""
import re

import numpy as np

from .face import CHANGES, MOUTHS, mix, numbers

# letters to mouths. Not a phonetic truth, but the eye asks for three things only: shut lips on m b p, a round mouth on o and u, an open one on loud vowels
LETTERS = [("sh|ch|s|z|c|x|j", "teeth", 1.), ("ph|f|v", "fv", 1.), ("m|b|p", "seal", 1.), ("th|l", "tongue", 1.), ("oo|ou|ow|qu|u|w", "purse", 1.4), ("oa|o", "round", 1.6),
           ("ee|ea|y", "teeth", 1.4), ("ai|ay|au|a", "wide", 1.7), ("i", "open", 1.4), ("e", "small", 1.2), ("[a-z]", "small", .8), (r"[.!?;:]", "rest", 2.6), (",", "rest", 1.6), (r"\s+", None, .3)]
FIRST = "seal shout yell wide open round fv purse teeth small tongue rest".split()      # when two sounds fall into one drawing, the one named first is drawn
CRY = {-6: -2., -4: -3.5, -2: -4., 0: 4., 2: 6., 4: 5., 6: 3.5, 8: 2., 10: 1.}      # degrees the head goes back before a shout, and forward with it
SHOUT = dict(round="shout", wide="yell", open="yell", small="open")      # what a mouth becomes in a word that is shouted


def shouted(text):
    """For every letter of a line: is it shouted? A word in CAPITALS whose sentence ends with an exclamation mark: "GO, GO! Out of here." """
    out = []
    for sentence in re.findall(r"[^.!?]*[.!?]*", text):
        loud = "!" in sentence
        for word in re.findall(r"\s+|\S+", sentence):
            letters = re.sub(r"[^A-Za-z]", "", word)
            out += [loud and len(letters) > 1 and letters.isupper()] * len(word)
    return out


def mouths(text, stretches, loud, n, lead=1):
    """One mouth for every frame of a line. stretches: the parts of the line in which there is a voice, as frames. loud(f): 0 ... 1. Back: {frame: (mouth, strength)}."""
    parts = []
    rest = text.lower().strip()
    cries = shouted(text.strip())
    while rest:
        for letters, mouth, long in LETTERS:
            m = re.match(letters, rest)
            if m:
                parts.append((SHOUT.get(mouth, mouth) if cries[len(cries) - len(rest)] else mouth, long))
                rest = rest[m.end():]
                break
        else:
            rest = rest[1:]                                    # quotation marks and the like
    while parts and parts[-1][0] in ("rest", None):
        parts.pop()
    total, room = sum(k for _, k in parts), sum(b - a for a, b in stretches)
    if not parts or room <= 0:
        return {}

    def when(x):                                               # from "so much of the line" to a frame: the pauses are left out
        x *= room / total
        for a, b in stretches:
            if x <= b - a:
                return a + x
            x -= b - a
        return stretches[-1][1]
    at, found = 0., {}
    for mouth, long in parts:
        a, b = when(at) - lead, when(at + long) - lead
        at += long
        for i, slot in enumerate(range(int(a) // 2 * 2, max(int(np.ceil(b)), int(a) + 1), 2)):
            if mouth and 0 <= slot < n and (slot not in found or FIRST.index(mouth) < FIRST.index(found[slot][0])):
                k = 1. if mouth in ("seal", "rest", "teeth", "fv") else .85 + .2 * loud(slot + lead) if mouth in ("shout", "yell") else .55 + .5 * loud(slot + lead)
                if i > 1 and mouth not in ("seal", "rest"):    # a long sound is not one frozen mouth: it closes a little with every drawing
                    k *= max(.3, .87 ** (i - 1))
                found[slot] = mouth, round(min(k, 1.05), 2)
    return found


def blinks(n, seed, quiet=()):
    """The frames on which somebody begins to blink: every 2.5 to 5 seconds, never at a cut, never on a stressed word."""
    r = np.random.default_rng(abs(hash_of(seed)) % 2 ** 32)
    out, f = [], int(r.uniform(26, 80))
    while f < n - 12:
        f = f // 2 * 2
        if f >= 10 and not any(f - 3 <= q <= f + 6 for q in quiet):
            out.append(f)
            f += int(r.uniform(60, 120))
        else:
            f += 4
    return out


def hash_of(text):
    """The same number for the same text on every computer and in every run."""
    h = 2166136261
    for b in str(text).encode():
        h = (h ^ b) * 16777619 & 0xffffffff
    return h


def split(words):
    """What the face tool does, and what the drawing itself has to know (an own state such as "wet")."""
    face = {k: v for k, v in words.items() if k in CHANGES or k == "listen"}
    return face, {k: v for k, v in words.items() if k not in face}


def play(row, n, face, talk, seed, hears=None):
    """The faces of one person in one shot. row: the person's line in the table. talk: {frame: (mouth, strength)}.
    Back: for every second frame (face in numbers, own states of the drawing)."""
    words, own = split({**row.get("state", {}), **row.get("face", {})})
    steps = [(-9, dict(words), dict(own))]
    for when, change in sorted(((hears if q[0] == "hears" else q[0], q[1]) for q in row.get("changes", ()) if q[0] != "hears" or hears is not None), key=lambda q: q[0]):
        a, b = split(change)
        if "listen" in a:                                      # a new way to listen replaces what brows, lids and corners did before
            words = {k: v for k, v in words.items() if k not in ("brow", "lids", "squint", "smile")}
        words, own = {**words, **a}, {**own, **b}
        steps.append((int(when), dict(words), dict(own)))
    faces = [numbers(w, face) for _, w, _ in steps]
    told = row.get("blinks", True)
    if told is True:
        told = blinks(n, seed, [f for f, (m, k) in talk.items() if m in ("wide", "open") and k > .95])
    shut = {f + d: k for f in (told or ()) for d, k in ((0, .55), (2, 1.), (4, .5))}
    cries = [f for f, (m, _) in sorted(talk.items()) if m in ("shout", "yell")] if getattr(face, "mouth", None) else []
    beat = {f + d: k for f in cries if not any(f - 9 < q < f for q in cries) for d, k in CRY.items()}      # the head shouts too
    out = []
    for f in range(0, n, 2):
        i = max(j for j, (when, _, _) in enumerate(steps) if when <= f)
        now = faces[i]
        if i and f - steps[i][0] < 2:                          # the drawing in between
            now = mix(faces[i - 1], now, .5)
            if np.hypot(*(faces[i]["look"] - faces[i - 1]["look"])) > .5:      # eyes that jump take the lids along
                now = {**now, "lids": max(now["lids"], .55)}
        if f in talk:
            m, k = talk[f]
            now = {**now, "mouth": {**mix(MOUTHS["rest"], MOUTHS[m], k), "blunt": MOUTHS[m]["blunt"], "full": MOUTHS[m]["full"]}}
        if f in shut:
            now = {**now, "lids": max(now["lids"], shut[f])}
        if f in beat:
            now = {**now, "nod": now["nod"] + beat[f]}
        out.append((now, steps[i][2]))
    return out


def key(face):
    """Two faces with the same key are the same drawing."""
    flat = lambda v: tuple(flat(q) for q in v.values()) if isinstance(v, dict) else tuple(np.round(np.ravel(v), 3).tolist())
    return flat(face)
