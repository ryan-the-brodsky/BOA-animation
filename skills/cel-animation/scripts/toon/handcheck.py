#!/usr/bin/env python3
"""Are the hands of a finished take right? For people whom your own code draws ("by" in the cast file, Toon.md). It reads the bones in FILM/takes, draws nothing, changes nothing,
and needs a tenth to half a second for a take. The seconds are well spent after every chart.py make: a hand that flickers for two pictures is not seen on a strip.

    python3 scripts/toon/handcheck.py FILM                      every take of the film
    python3 scripts/toon/handcheck.py FILM TAKE [TAKE ...]      only these
    ... --from 40 --to 60                                       only these pictures
    ... --numbers                                               what each hand does in every drawing, in words

One line for each finding: take, pictures, how long it stands, person, hand, what one sees, and what the chart says there.

    turns over       palm and back change places for a moment and change back: it flickers
    no edge          the hand goes from its back to its palm between two drawings, and none shows it from the edge
    rolls            the hand turns round what it holds for one drawing and back
    leaps            the hand is somewhere else for one drawing: a free arm that comes late takes the shortest turn, and that may go behind the back
    changes places   two arms that cross, or an arm and the trunk: the other one lies on top for a moment
    thumb below      a hand that points or reaches sideways with its thumb underneath
    from the back    one single finger is raised and we see the back of the hand
    at the camera    the forearm points at us (less than 35 degrees beside the camera): a stump
    folded           the wrist is bent more than any wrist can
    elbow jumps      the elbow leaps out and comes back while the hand is quiet
    on the face      a finger, a hand or a forearm lies on the nose, the eyes or the mouth
    head             the head is tilted further than a head is drawn for

A finding is a question, not a verdict: a hand before the eyes can be the whole point of a drawing. Look at the drawing, then decide. So it always ends with 0, unless it cannot run.
Its limits come from the hands of one film with large heads and three fingers. It does not know what a hand holds, whether a grip fits, or which hand of two people covers the other.
A take of somebody in the ink of the stage has no bones in it: such people are counted as skipped, never as passed."""
if __name__ == "__main__":                                     # the Python that has the packages
    import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import right_python; right_python.go()
    del sys.path[1]                                            # this folder itself: its files are toon.rig, toon.pen ... and never plain names
import argparse
import glob
import gzip
import json
import os
import sys
import time

import numpy as np

SIDE = {"R": "right hand", "L": "left hand"}
FINGERS = (1, 2, 3, 4, 5)
AT_CAMERA, FOLDED, FLIP, HEAD_BACK = .82, 82, 40, 50          # cosine of 35 degrees; degrees; degrees; degrees
FINGER, ARM = .085, .13                                       # half the thickness of a drawn finger and of a sleeve, in heads


def unit(v): return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def matrices(q):
    x, y, z, w = np.moveaxis(unit(np.asarray(q, float)), -1, 0)
    return np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1).reshape(*x.shape, 3, 3)


class Take:
    """All drawings of one person at once. Directions are those of the picture: x to the right, y up, z towards us"""
    def __init__(self, person, length):
        D = [d for d in person["drawings"] if "rig" in d]
        self.rows = [r for r, d in zip(person["rows"], person["drawings"]) if "rig" in d]
        self.long = [b - a for a, b in zip(self.rows, self.rows[1:] + [length])]
        self.names = D[0]["rig"]["bones"]; self.at = {n: i for i, n in enumerate(self.names)}; self.faces = [d.get("face") or {} for d in D]
        get = lambda k, n: np.array([d["rig"][k] for d in D], float).reshape(len(D), -1, n)
        self.P = get("places", 3); self.E = self.P + np.einsum("tnij,tnj->tni", matrices(get("turns", 4)), get("ends", 3) - get("rest", 3))
        ax = get("axes", 3); self.view = np.stack([ax[:, 0], ax[:, 1], -ax[:, 2]], 1); self.eye = np.array([d["rig"]["eye"] for d in D], float)
        self.head = float(person.get("head") or 1); self.pixels = [self.lens(d, i, ax[i]) for i, d in enumerate(D)]; self.hands = {s: self.hand(s) for s in "RL"}

    def bone(self, name, end=False): return (self.E if end else self.P)[:, self.at[name]]

    def turn(self, v): return np.einsum("tij,tj->ti", self.view, v)

    def lens(self, d, i, ax):
        """Room -> point of the drawing, found from the joints that are known in both"""
        same = [(f"{b}.{s}", f"{side} {j}") for b, j in (("upperarm01", "shoulder"), ("lowerarm01", "elbow"), ("wrist", "wrist"), ("upperleg01", "hip")) for s, side in (("R", "right"), ("L", "left"))]
        same = [(b, j) for b, j in same if b in self.at and j in d.get("joints", {})]
        def flat(x): v = (np.asarray(x) - self.eye[i]) @ ax.T; return np.concatenate([v[..., :2] / v[..., 2:3], np.ones_like(v[..., :1])], -1)
        if len(same) < 4: return None
        M = np.linalg.lstsq(flat(np.array([self.P[i, self.at[b]] for b, _ in same])), np.array([d["joints"][j] for _, j in same], float), rcond=None)[0]
        return lambda x: flat(x) @ M

    def hand(self, s):
        W, elbow = self.bone("wrist." + s), self.bone("lowerarm01." + s)
        F = np.stack([np.stack([self.bone(f"finger{i}-{j}.{s}") for j in (1, 2, 3)] + [self.bone(f"finger{i}-3.{s}", True)], 1) for i in FINGERS], 1)      # drawing, finger, joint, place
        way = unit(F[:, 1:, 0].mean(1) - W); side = F[:, 1, 0] - F[:, 4, 0]; side = unit(side - (side * way).sum(-1, keepdims=True) * way); palm = np.cross(side, way) if s == "R" else np.cross(way, side); arm = unit(W - elbow)
        joints = unit(np.diff(F[:, 1:], axis=2)); room = np.stack([way, side, palm], 1); flat = np.einsum("tfji,tki->tfjk", joints, room); fan = np.arctan2(flat[:, :, 0, 1], np.maximum(flat[:, :, 0, 0], .3))[..., None]
        bend = np.degrees(np.unwrap(np.arctan2(flat[..., 2], flat[..., 0] * np.cos(fan) + flat[..., 1] * np.sin(fan)), axis=-1))[..., 2]
        return dict(way=self.turn(way), side=self.turn(side), palm=self.turn(palm), arm=self.turn(arm), wrist=np.degrees(np.arccos(np.clip((arm * way).sum(-1), -1, 1))), bend=bend, F=F, W=W, elbow=elbow, shoulder=self.bone("upperarm01." + s))


def joined(hits, T, strongest=max):
    """[(drawing, value)] -> [(first, last, pictures, value)]: drawings that follow one another are one finding"""
    out = []
    for i, v in hits:
        if out and out[-1][1] == i - 1: out[-1][1] = i; out[-1][2] += T.long[i]; out[-1][3].append(v)
        else: out.append([i, i, T.long[i], [v]])
    return [(T.rows[a], T.rows[z], n, strongest(v)) for a, z, n, v in out]


def turns_over(T, h):
    a = np.degrees(np.arcsin(np.clip(h["palm"][:, 2], -1, 1))); hits = []; i = 1
    while i < len(a) - 1:
        for j in (i, i + 1):
            if j + 1 < len(a) and abs(a[j] - a[i]) < 12 and (a[i] - a[i - 1]) * (a[j + 1] - a[j]) < 0 and min(abs(a[i] - a[i - 1]), abs(a[j + 1] - a[j])) > FLIP and T.rows[j + 1] - T.rows[i] <= 4:
                hits.append((T.rows[i], T.rows[j], T.rows[j + 1] - T.rows[i], f"{'palm' if a[i] > a[i - 1] else 'back'} for a moment, before and after it the {'back' if a[i] > a[i - 1] else 'palm'}")); i = j; break
        i += 1
    return hits


def no_edge(T, h):
    a, w = h["palm"][:, 2], h["way"][:, :2]; hits = []
    for i in range(1, len(a)):
        same = float(w[i] @ w[i - 1] / (np.linalg.norm(w[i]) * np.linalg.norm(w[i - 1]) + 1e-9))
        if a[i] * a[i - 1] < 0 and min(abs(a[i]), abs(a[i - 1])) > .35 and same > .5 and T.rows[i] - T.rows[i - 1] <= 3:
            hits.append((T.rows[i - 1], T.rows[i], T.rows[i] - T.rows[i - 1], f"goes from the {'back' if a[i] > 0 else 'palm'} to the {'palm' if a[i] > 0 else 'back'} without a drawing from the edge"))
    return hits


def alone(hits, T):
    """A hand that scribbles, shakes or claps leaps in every drawing: that is the movement. A fault stands alone"""
    at = [T.rows.index(h[0]) for h in hits]; return [h for h, i in zip(hits, at) if sum(abs(i - j) <= 5 for j in at) < 3]


def rolls(T, h):
    M = np.stack([h["way"], h["side"], h["palm"]], 1); ang = lambda i, j: float(np.degrees(np.arccos(np.clip((np.trace(M[i].T @ M[j]) - 1) / 2, -1, 1))))
    return alone([(T.rows[i], T.rows[i], T.long[i], f"the hand is turned by {round(ang(i - 1, i))} degrees for one drawing and turns back") for i in range(1, len(M) - 1) if min(ang(i - 1, i), ang(i, i + 1)) > 60 and ang(i - 1, i + 1) < 60], T)


def leaps(T, h):
    w = h["W"] - T.bone("spine02"); out = []
    for i in range(1, len(w) - 1):
        off = np.linalg.norm(w[i] - (w[i - 1] + w[i + 1]) / 2)
        if off > .12 and np.linalg.norm(w[i + 1] - w[i - 1]) < off: out.append((T.rows[i], T.rows[i], T.long[i], f"the hand is {round(100 * off)} cm away for one drawing and comes back"))
    return alone(out, T)


def moments(v, meant, long):
    """[[(first, last), ...]] of what is so for at most two drawings, and otherwise before and after them. Moments that follow one another are one finding, and what is so for the shorter time is the fault"""
    i, runs = 0, []
    while i < len(v):
        j = i
        while j + 1 < len(v) and v[j + 1] == v[i]: j += 1
        runs.append((i, j)); i = j + 1
    out = []
    for n, (i, j) in enumerate(runs[1:-1], 1):
        if j - i < 2 and any(meant[i:j + 1]):
            if out and out[-1][-1][1] == n - 1: out[-1].append(((i, j), n))
            else: out.append([((i, j), n)])
    chains = []
    for chain in out:
        two = [[r for r, _ in chain if bool(v[r[0]]) == w] for w in (True, False)]; two = [t for t in two if t]
        chains.append(min(two, key=lambda t: sum(sum(long[i:j + 1]) for i, j in t)))
    return chains


def changes_places(T):
    """What lies on top is decided in every drawing by a mean distance of the joints. Where the difference is small, it flickers. The cure: 5 cm more of it in the chart, straight away from us; in the picture nothing moves."""
    def seen(name): q = T.turn(T.bone(name) - T.eye); return q[:, :2] / -q[:, 2:], -q[:, 2]
    J = {f"{b}.{s}": seen(f"{b}.{s}") for b in ("upperarm01", "lowerarm01", "wrist", "finger3-1") for s in "LR"}; spine = [seen(n) for n in ("spine05", "spine02", "spine03")]; size = .23 / seen("head")[1]; u = np.linspace(0, 1, 9)[None, :, None]
    line = lambda a, b: a[:, None] + (b - a)[:, None] * u; apart = lambda p, q: np.linalg.norm(p[:, :, None] - q[:, None], axis=-1).min((1, 2)) / size
    lower = {s: line(J["lowerarm01." + s][0], J["wrist." + s][0] + 1.2 * (J["finger3-1." + s][0] - J["wrist." + s][0])) for s in "LR"}; far = lambda s, *b: np.mean([J[f"{x}.{s}"][1] for x in b], 0); out = []
    def say(chain, text, d):
        i, j = chain[0][0], chain[-1][1]; which = ", ".join(str(T.rows[a]) if a == z else f"{T.rows[a]}-{T.rows[z]}" for a, z in chain); cm = max(100 * abs(d[k]) for a, z in chain for k in range(a, z + 1))
        out.append((T.rows[i], T.rows[j], sum(sum(T.long[a:z + 1]) for a, z in chain), f"{text} {'for a moment' if len(chain) == 1 else 'again and again: ' + which}, not before and not after it (at most {cm:.1f} cm decide)"))
    d = far("R", "lowerarm01", "wrist") - far("L", "lowerarm01", "wrist")
    for q in moments(d > 0, apart(lower["L"], lower["R"]) < .28, T.long): say(q, f"the {'left' if d[q[0][0]] > 0 else 'right'} arm lies on top of the other one", d)
    for s in "LR":
        d = far(s, "lowerarm01", "wrist", "upperarm01") - (spine[1][1] + spine[2][1]) / 2 - .06
        for q in moments(d > 0, apart(lower[s], line(spine[0][0], spine[1][0])) < .45, T.long): say(q, f"the {'left' if s == 'L' else 'right'} arm lies {'behind' if d[q[0][0]] > 0 else 'before'} the trunk", d)
    return out


def thumb_below(T, h):
    """Sideways in the picture, and the side of the first finger points down. A hand that lies flat or hangs is not meant"""
    long = np.hypot(h["way"][:, 0], h["way"][:, 1]); folded = np.sort(h["bend"][:, 1:], 1)[:, 0] > 120
    hits = [(i, round(float(-h["side"][i, 1]), 2)) for i in range(len(T.rows)) if long[i] > .55 and abs(h["way"][i, 1]) < .62 and h["side"][i, 1] < -.6 and h["bend"][i, 0] < 60 and folded[i]]
    return [(a, z, n, "points sideways with the thumb underneath") for a, z, n, _ in joined(hits, T) if n >= 3]


def from_the_back(T, h):
    hits = [(i, 0) for i in range(len(T.rows)) if h["bend"][i, 0] < 60 and h["bend"][i, 1:].min() > 150 and h["palm"][i, 2] < -.5 and h["way"][i, 1] > .6]
    return [(a, z, n, "one raised finger, and we see the back of the hand") for a, z, n, _ in joined(hits, T)]


def at_the_camera(T, h):
    """Four pictures and more: on its way an arm may point anywhere for a moment"""
    return [(a, z, n, f"the forearm points at us, {round(np.degrees(np.arccos(min(1, v))))} degrees beside the camera") for a, z, n, v in joined([(i, float(v)) for i, v in enumerate(h["arm"][:, 2]) if v > AT_CAMERA], T) if n >= 4]


def folded(T, h):
    return [(a, z, n, f"the wrist is bent {round(v)} degrees") for a, z, n, v in joined([(i, float(v)) for i, v in enumerate(h["wrist"]) if v > FOLDED], T)]


def elbow_jumps(T, h):
    e, w = ((T.turn(h[k] - h["shoulder"]) * 100)[:, :2] for k in ("elbow", "W")); hits = []
    for i in range(1, len(e) - 1):
        out = np.hypot(*(e[i] - (e[i - 1] + e[i + 1]) / 2))
        if out > 6 and np.hypot(*(w[i] - (w[i - 1] + w[i + 1]) / 2)) < 4 and max(np.hypot(*(w[i] - w[i - 1])), np.hypot(*(w[i + 1] - w[i]))) < 7: hits.append((i, float(out)))
    return [(a, z, n, f"the elbow leaps {round(v)} cm out and back, the hand is quiet") for a, z, n, v in joined(hits, T)]


def on_the_face(T, h):
    found = {}
    for i, f in enumerate(T.faces):
        p = f.get("points") or {}; see = T.pixels[i]
        if see is None or "nose tip" not in p or abs(f.get("turn", 0)) > 100: continue
        middle = lambda *k: np.mean([p[x] for x in k if x in p], 0); marks = {"nose": np.array(p["nose tip"], float), "mouth": np.array(p["mouth"], float)}
        for eye in ("left", "right"):
            if f"{eye} eye inner" in p and f"{eye} eye outer" in p: marks["eyes " + eye] = middle(f"{eye} eye inner", f"{eye} eye outer")
        deep = lambda x: (np.asarray(x) - T.eye[i]) @ T.view[i, 2]; front = deep(T.P[i, T.at["head"]])
        lines = [(h["elbow"][i], h["W"][i], ARM, "the forearm")] + [(h["W"][i], h["F"][i, k, 0], FINGER * 1.5, "the hand") for k in (1, 2, 4)] + [(h["F"][i, k, j], h["F"][i, k, j + 1], FINGER, "a finger") for k in (0, 1, 2, 4) for j in range(3)]
        for a, b, thick, who in lines:
            u = np.linspace(0, 1, 9)[:, None]; x = a + (b - a) * u; x = x[deep(x) > front + .02]
            if not len(x): continue
            x = see(x)
            for m, q in marks.items():
                r = np.linalg.norm(x - q, axis=1).min() / T.head
                if r < thick + (.05 if m == "nose" else .02): found.setdefault((m.split()[0], who), {})[i] = float(r)
    out = []
    for (m, who), hits in found.items():
        for a, z, n, v in joined(sorted(hits.items()), T, min): out.append((a, z, n, f"{who} lies on the {m}"))
    best = {}                                                 # one line for each place of the face and time: the hand and three fingers are one finding
    for a, z, n, text in sorted(out, key=lambda o: -o[2]):
        place = text.split()[-1]
        if not any(place == q and a <= z2 and z >= a2 for a2, z2, q in best): best[a, z, place] = (a, z, n, text)
    return sorted(best.values())


def head_too_far(T):
    hits = [(i, f["up"]) for i, f in enumerate(T.faces) if abs(f.get("up", 0)) > HEAD_BACK]
    return [(a, z, n, f"the head is tilted {round(abs(v))} degrees {'back' if v > 0 else 'forward'}{', seen from behind' if abs(T.faces[T.rows.index(a)].get('turn', 0)) > 100 else ''}") for a, z, n, v in joined(hits, T, lambda v: max(v, key=abs))]


CHECKS = [("turns over", turns_over, "palm"), ("no edge", no_edge, "palm"), ("rolls", rolls, "palm"), ("leaps", leaps, "to"),
          ("thumb below", thumb_below, "palm"), ("from the back", from_the_back, "palm"), ("at the camera", at_the_camera, "elbow"), ("folded", folded, "fingers"), ("elbow jumps", elbow_jumps, "elbow"), ("on the face", on_the_face, "to")]


def hint(chart, picture, side, word):
    """What the chart says for this hand in the drawing that is responsible"""
    rows = [d for d in chart if isinstance(d.get("pose"), dict) and isinstance(d["pose"].get(SIDE[side]), dict)]; before = [d for d in rows if d["at"] <= picture]
    if not before: return ""
    d = before[-1]; h = d["pose"][SIDE[side]]; where = f"chart {d['at']}" + ("" if d["at"] == picture else ", the last one before it")
    return f"   [{where}: no \"{word}\"]" if word not in h else f"   [{where}: \"{word}\" {json.dumps(h[word])}]"


def words(T, s, i):
    h = T.hands[s]; p, w = h["palm"][i, 2], h["way"][i]; clock = round(np.degrees(np.arctan2(w[0], w[1])) / 30) % 12 or 12
    side = "palm" if p > .3 else "back" if p < -.3 else f"edge, {'thumb' if h['side'][i, 2] > 0 else 'little finger'} nearest"
    fingers = f"{'at' if w[2] > 0 else 'away from'} us" if abs(w[2]) > .85 else f"to {clock} o'clock"
    return f"{T.rows[i]:>4} {SIDE[s]:<10} {side} ({p:+.2f}), fingers {fingers}, wrist {round(h['wrist'][i])}, forearm {h['arm'][i, 2]:+.2f}"


def read(film, name):
    with gzip.open(os.path.join(film, "takes", name + ".json.gz")) as f:
        return json.load(f)


def bones(person): return any("rig" in d for d in person["drawings"])


def check(film, name, q=None):
    """[(kind, who, side, first, last, pictures, text, hint)]"""
    q, c, out = q or read(film, name), os.path.join(film, "charts", name + ".json"), []
    try: chart = [d for d in json.load(open(c)).get("drawings", []) if "at" in d]
    except (OSError, ValueError, AttributeError): chart = []
    for who, person in q["people"].items():
        if not bones(person): continue
        T = Take(person, q["length"])
        for a, z, n, text in head_too_far(T): out.append(("head", who, "", a, z, n, text, ""))
        for a, z, n, text in changes_places(T): out.append(("changes places", who, "", a, z, n, text, ""))
        for s in "RL":
            for kind, f, word in CHECKS: out += [(kind, who, s, a, z, n, text, hint(chart if len(q["people"]) == 1 else [], a, s, word)) for a, z, n, text in f(T, T.hands[s])]
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("film")
    p.add_argument("takes", nargs="*")
    p.add_argument("--from", dest="first", type=int, default=0)
    p.add_argument("--to", type=int, default=10 ** 6)
    p.add_argument("--numbers", action="store_true")
    a, t, count, skipped = p.parse_args(), time.process_time(), 0, 0
    names = a.takes or [os.path.basename(f)[:-8] for f in sorted(glob.glob(os.path.join(a.film, "takes", "*.json.gz")))]
    for n in names:
        try:
            q = read(a.film, n)
        except (OSError, ValueError) as e:
            print(f"{n}: cannot be read ({e})")
            return 2
        skipped += sum(not bones(person) for person in q["people"].values())
        if a.numbers:
            for who, person in q["people"].items():
                if bones(person):
                    T = Take(person, q["length"])
                    print(f"{n} {who}", *(words(T, s, i) for i, r in enumerate(T.rows) if a.first <= r <= a.to for s in "RL"), sep="\n   ")
            continue
        for kind, who, s, first, last, long, text, h in sorted(check(a.film, n, q), key=lambda f: (f[3], f[0])):
            if last >= a.first and first <= a.to:
                count += 1
                print(f"{n} {first}{'' if first == last else f'-{last}'} ({long} pictures) {who}{', ' + SIDE[s] if s else ''}: {text}{h}", flush=True)
    if not a.numbers:
        print(f"{len(names)} takes, {count} questions, {time.process_time() - t:.1f} s" + (f". SKIPPED: {skipped} people without bones in their take" if skipped else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
