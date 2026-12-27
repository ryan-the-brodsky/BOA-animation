"""What moves inside a place that is drawn by code: a door, a lamp with an old plug, what hangs on a nail. The film machine has effects of its own (effects.py, airs.py). These belong to one place, and its file draws them.

    # places/office.py
    from night.acts import between, pulse, sway

    def wall(c, state):
        if state.get("door") != "acts": leaf(c, 0)                    # the layer leaves out what an effect draws
    def door(c, i, e): leaf(c, between(e, i))                         # draw(c, i, e). i: the number of the drawing, a new one on every second picture. e.row: what the table says in that line
    def lamp(c, i, e): glow(c, .7 + .3 * pulse(i, 3))
    ACTS = {"door": door, "lamp": lamp}
    EFFECTS = [{"effect": "lamp", "layer": "wall"}]                   # this one lives there, in every shot

    in the table, in the shot in which the door opens:
    "state": {"door": "acts"},  "effects": [{"effect": "door", "layer": "wall", "at": [[0, 0], [54, 0], [58, 1.1], [60, 1]]}]

    between(e, i)                the value on this drawing. "at": [[picture, value], ...], evenly from one to the next. n=2: two values
    swings(e, i)                 what was knocked swings, less and less, and comes to rest. "at": [[picture, how strong], ...]
    hold(i, seed, (4, 9), n)     which of n drawings lies there: each one stays 4 to 9 drawings long, never in a beat, and the next one is another one
    pulse(i, seed)               a light that is not quite steady, 0 to 1: calm for two or three seconds, then a short dip or two
    sway(c, x, y, degrees, draw) what hangs on a nail at (x, y): draw(c), turned about it
"""
import math
import sys

import numpy as np

from .drawing import KIT

if str(KIT) not in sys.path:
    sys.path.append(str(KIT))
from pen import noise, rnd  # noqa: E402  (the pen of the kit: the same numbers in every print)


def _rows(e):
    at = e.row.get("at") or [0, 0]
    return [list(q) for q in at] if isinstance(at[0], (list, tuple)) else [[0, *at]]


def between(e, i, n=1, usual=1.):
    """What stands under "at", on drawing i: one value, or n of them in a list. usual: a value that a line leaves out."""
    rows, f = _rows(e), e.first + 2 * i
    v = [float(np.interp(f, [q[0] for q in rows], [q[j] if len(q) > j else usual for q in rows])) for j in range(1, n + 1)]
    return v[0] if n == 1 else v


def swings(e, i, turn=24., dies=30.):
    """How far it is out of its rest, about -1 to 1. turn: pictures for one swing to and fro. dies: after so many a third is left."""
    s, f = 0., e.first + 2 * i
    for at, strong in ((q[0], q[1] if len(q) > 1 else 1.) for q in _rows(e)):
        if 0 <= f - at < 6 * dies:
            s += strong * math.exp((at - f) / dies) * math.sin(math.tau * (f - at + 2) / turn)       # + 2: on the very picture of the knock it has moved
    return s


def hold(i, seed, long=(4, 9), n=2, start=0):
    """The number of the drawing that lies there on drawing i."""
    t, k, now = 0, 0, start % n
    while True:
        t += int(long[0] + (long[1] - long[0] + 1) * rnd(seed, k, 1))
        if i < t:
            return now
        k += 1
        now = (now + 1 + int((n - 1) * rnd(seed, k, 2))) % n if n > 1 else 0


def pulse(i, seed, often=26., deep=.5):
    """1 bright, 0 dark. often: so many drawings it is calm, more or less. deep: how far it dips."""
    t, k = 0, 0
    while True:
        calm, which = int(often * (.5 + rnd(seed, k, 1))), rnd(seed, k, 2)
        dips = (1, .45, .85, .30, .9) if which < .4 else (.55, .9) if which < .75 else (.35, .5, .8)
        if i < t + calm:
            return 1. - .05 * (1 + float(noise((i + seed * 9) / 3.1, 1)))
        if i < t + calm + len(dips):
            return max(0., 1 - (1 - dips[i - t - calm]) * deep / .5)
        t, k = t + calm + len(dips), k + 1


def sway(c, x, y, degrees, draw):
    c.save()
    c.translate(x, y)
    c.rotate(degrees)
    c.translate(-x, -y)
    draw(c)
    c.restore()
