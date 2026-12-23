"""What lives by itself in a place: one wind for the whole shot, and the phases of trees, grass, cloth and water that it plays.

The wind is calm, and every few seconds a gust comes. It crosses the ground at 9 m a second, so what stands to windward moves first. Trees, leaves and smoke of a shot all go with the same wind. The
first gust comes early, so that a short shot lives too. No two gusts are alike. A phase is held for two to four pictures in a gust, much longer when it is calm, and nobody changes in step with the others.
Which phase lies there when is worked out for the whole shot before the first picture is painted; so the same film is printed twice alike."""
import numpy as np

from .acting import hash_of

SPEED, GAP, LONG = 9., (4.2, 7.6), (1.5, 2.8)                   # metres a second; from one gust to the next, and how long each lasts, in seconds
SLOW = dict(tree=(.22, .55), bush=(.12, .35), grass=(.08, .30), edge=(.05, .25), sheet=(.12, .45), curtain=(.30, .80))        # how fast each kind gives way, and comes back
HOLD = dict(tree=((4, 6), (4, 4, 6, 2), (4, 4, 2, 6)), bush=((4, 6), (4, 4, 2, 6), (4, 2, 4)), grass=((4, 6), (4, 4, 6), (4, 2, 4)), edge=((4, 6), (4, 2, 4), (2, 4, 2)),
            sheet=((4, 6), (4, 4, 6), (4, 2, 4)), curtain=((6, 8), (6, 4, 6), (4, 6)))      # pictures for each phase, one of these: in a light wind, a fresh one, a strong one. All on twos


class Wind:
    def __init__(self, place, force):
        self.force, self.r, self.gusts, self.end = max(0., min(1., float(force))), np.random.default_rng(hash_of(f"wind {place}")), [], 0.
        self.waits = list(self.r.uniform(*GAP, 3))             # three gusts are over when the shot begins, the next one comes within two seconds
        self.end = float(self.r.uniform(-1., 2.)) - sum(self.waits)

    def __call__(self, t, along=0.):
        """How strong it blows, 0 to 1, at second t for what stands so many metres down the wind. t may be a list of seconds."""
        t = np.atleast_1d(np.asarray(t, float)) - along / SPEED
        while self.end < t.max() + 9:
            n = float(self.r.uniform(*LONG))
            self.gusts.append((self.end, n, float(self.r.uniform(.62, 1.)), float(self.r.uniform(0, 6.28))))
            self.end += self.waits.pop() if self.waits else float(self.r.uniform(*GAP))
        out = np.zeros(len(t))
        for a, n, strong, beat in self.gusts:
            u = (t - a) / n
            k = np.clip(u / .28, 0, 1) * np.clip((1 - u) / .5, 0, 1)
            out = np.maximum(out, strong * k * k * (3 - 2 * k) * (1 + .13 * np.sin(beat + 5.2 * (t - a))))
        return np.clip(out * self.force * 1.45, 0, 1)


def words(row, place):
    """(how strong the wind may get, does nothing live). The shot is asked first, then the place. Both words also work as a state of the place."""
    own = {**(place.told.get("wind") or {}), **{k: v for k, v in row.get("state", {}).items() if k in ("wind", "still")}, **{k: row[k] for k in ("wind", "still") if k in row}}
    return float(own.get("wind", own.get("force", .5))), bool(own.get("still", False))


def play(kind, phases, n, start, fps, wind, along, name, quiet=(), many=1, taken=None):
    """The number of the phase for every picture of a shot, or None where it is not seen. quiet: pictures on which it has to keep still, because somebody speaks before it.
    many: how much lives in this picture. The more there is, the longer each one rests, or a park would be restless.
    taken: how many others change on each picture. Of a few moments that would do, the one is taken at which nobody else moves: so little is enough to keep a picture alive.
    Everything changes on twos, on the same pictures of the film; how long one phase stays is never the same for long, or it would be a clock."""
    r, lead, on = np.random.default_rng(hash_of(f"{name} {start}")), 3 * fps, start % 2
    out, f = [], -on - 2 * int(r.integers(0, 4))
    if kind in ("water", "light"):                             # there and back through the row, so it never jumps
        i, way, slow = int(r.integers(len(phases))), 1, (4, 6, 4, 8, 6)
        if kind == "light":                                    # all things in the light of one fire change together
            r = np.random.default_rng(hash_of(f"{name.rsplit(' ', 2)[0]} {start}"))
            f, i = -on - 2 * int(r.integers(0, 4)), int(r.integers(len(phases)))
        while f < n:
            hold = int(r.choice(slow if kind == "light" else (4, 4, 2) if wind((start + f) / fps, along)[0] > .3 else (4, 6, 6, 8)))
            out += [(f + j, i) for j in range(hold)]
            f += hold
            if f not in quiet:
                way = -way if not 0 <= i + way < len(phases) or r.random() < .12 else way
                i = min(max(i + way, 0), len(phases) - 1)
        return [i for f, i in out if 0 <= f < n]
    if kind == "pass":                                         # somebody crosses, far away: once at the beginning or soon after, then not for a good while
        out, f, long = [None] * n, -on + 2 * int(r.integers(3 * fps, 5 * fps) if name[-1] in "24" else r.integers(-len(phases) // 3, fps)), 2 * len(phases)
        while f < n:
            if not any(j in quiet for j in range(f, f + long)):
                for j in range(max(f, 0), min(f + long, n)):
                    out[j] = (j - f) // 2
            f += long + 2 * int(r.integers(5 * fps, 9 * fps))
        return out
    blows, give, back = wind((start + np.arange(-lead, n + 1)) / fps, along), *(1 / (s * fps) for s in SLOW[kind])
    free = lambda hold: min((hold() for _ in range(4)), key=lambda j: taken[f + j] if taken is not None and 0 <= f + j < len(taken) else 0)
    lv, felt = 0., []
    for w in blows:                                            # a crown is heavy: it gives way slowly and comes back more slowly
        lv += (w - lv) * min(1., give if w > lv else back)
        felt.append(lv)
    levels, find, turns = sorted({q for q, _ in phases}), {(q, t): i for i, (q, t) in enumerate(phases)}, 1 + max(t for _, t in phases)
    nearest = lambda f: int(np.argmin([abs(q - felt[min(max(f, -lead), n) + lead]) for q in levels]))
    at, turn = nearest(f), int(r.integers(turns))
    while f < n:
        silent, near, old = f in quiet, nearest(f), at
        if near != at and abs(levels[near] - felt[f + lead]) + .05 < abs(levels[at] - felt[f + lead]):
            at += 1 if near > at else -1                       # never two steps at once: that would be a jump
        at = max(0, min(at, old - 1)) if silent else at
        hold = free(lambda: int(r.choice(HOLD[kind][min(2, (at - 1) * 3 // max(1, len(levels) - 1))]))) if at else free(lambda: 2 * int(r.integers(5, 12) * min(max(.6, (many / 11) ** 1.5), 1.6) * (1.8 if kind == "grass" else 1)))
        if at == 0:                                            # calm. A gust that comes in the meantime is not slept through
            hold = next((j for j in range(4 if old else 2, hold, 2) if f + j < n and nearest(f + j)), hold)
        out += [(f + j, find[levels[at], turn]) for j in range(hold)]
        f += hold
        if not (silent and at == 0):                           # mostly the wave runs on; now and then it only gets stronger or weaker
            turn = (turn + (0 if at != old and r.random() < .35 else 1)) % turns
    return [i for f, i in out if 0 <= f < n]
