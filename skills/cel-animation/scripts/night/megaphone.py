#!/usr/bin/env python3
"""A voice comes through something: a megaphone, a telephone, a radio, a wall. A sound file goes in, a sound file comes out, as long and as loud as before.

    megaphone.py IN.wav OUT.wav                    a paper cone, as a film director of 1930 had it
    megaphone.py IN.wav OUT.wav --how electric     the one with a battery: it clips, it whistles a little before the first word
    megaphone.py IN.wav OUT.wav --how telephone | radio | wall
    megaphone.py IN.wav OUT.wav --much .55         only partly: a light horn, the bare voice stays under it (1 is all of it)
    megaphone.py IN.wav OUT.wav --room .28         in a small room: a few early answers and a short tail (seconds)
    megaphone.py IN.wav OUT.wav --echo .8          and the houses opposite answer after a moment (seconds of echo)

The words stay clear: what carries speech, 700 to 3000 Hz, is lifted. The paper cone only turns the chest of a voice down. Our first one cut everything below 460 Hz off and rang on four sharp tones, as a real cone does
in a measurement, and the client heard "a computer". A known voice must stay that person's voice: offer light and strong and the bare one beside each other, on the picture.
How much of the chest (80 to 300 Hz) is lost, measured on five real takes at the same loudness: cone 5 dB, at --much .55 it is 2; radio 4, electric 14, telephone 18. The self-test holds these limits.
In a storyboard the line takes the new file: {"who": "ann", "says": "...", "file": "shout.wav"}, the file lies in FILM/sounds."""
if __name__ == "__main__":                                     # the Python that has the packages
    import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import right_python; sys.path.pop(0); right_python.go()
import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path[0] = str(Path(__file__).resolve().parents[1])

import numpy as np

from night.waves import RATE, TAU, T, band, chance, db, echo, energy, fast, lufs, noise, soft, stereo

# hums: what the thing itself resonates at (Hz, how sharp, how strong beside the voice); lo, hi: what it lets through; push: how hard it is driven (it squashes the loud and lifts the soft)
# back, long: the part that its open end throws back, and after how many seconds. chest: under so many Hz so many dB less; knobs: soft humps (Hz, how narrow, dB), like the knobs of a mixing desk
# beside: whoever shouts into it stands there, and one hears them too: so many dB softer, below so many Hz. Without it nothing is left of a person
WAYS = dict(
    cone=dict(chest=(330, -16), knobs=[(950, 1.1, 10), (2300, 1.3, 6)], hi=5200, push=2.),
    electric=dict(lo=520, hi=3600, order=3, hums=[(900, 3.5, .9), (1650, 4., 1.1), (2700, 5., .9)], push=3.6, long=.0021, back=.25, beside=(-14, 500)),
    telephone=dict(lo=320, hi=3300, order=4, hums=[(1050, 2.5, .35), (2300, 3., .5)], push=1.8, long=0, back=0),
    radio=dict(lo=240, hi=4200, order=2, hums=[(420, 3., .5), (1500, 2.5, .35)], push=2.0, long=0, back=0),
    wall=dict(lo=60, hi=620, order=2, hums=[(140, 3., .5), (290, 4., .4)], push=1., long=0, back=0))


def coloured(x, m, chest, knobs, hi, push):
    """The gentle way: nothing is cut off and nothing rings. m: how much of it, 0 to 1."""
    n = fast(len(x) + RATE // 2)
    s = 1j * np.fft.rfftfreq(n, 1 / RATE)
    a, w = db(chest[1] * m), s / chest[0]
    h = (w + a) / (w + 1) / (1 + 1.414 * s / hi + (s / hi) ** 2)
    for hz, narrow, d in knobs:
        a, w = 10 ** (d * m / 40), s / hz
        h *= (1 + w * a / narrow + w * w) / (1 + w / (a * narrow) + w * w)
    v = np.fft.irfft(np.fft.rfft(x, n) * h, n)[:len(x)]
    p, k = np.percentile(np.abs(v), 99.7) + 1e-9, 1 + (push - 1) * m
    v = np.tanh(k * v / p) / np.tanh(k) * p                     # a little rasp when it is loud
    return m * v * np.sqrt((x ** 2).mean() / ((v ** 2).mean() + 1e-12)) + (1 - m) * x


def around(v, sec, seed):
    """A small room: four early answers and a short soft tail. Longer by sec."""
    k = int(sec * RATE)
    r, ir = chance("small room", seed), np.zeros((k, 2))
    ir[0] = 1
    for i, at in enumerate((.0045, .009, .013, .021)):
        ir[int(at * RATE) + 13 * (i % 2), :] += .25 * .8 ** i * (1 if i % 2 else -1)
    t = np.arange(k) / RATE
    tail = np.stack([band(noise(r, sec + .01)[:k] * np.exp(-6.9 * t / sec) * (t > .012), 250, 3200) for _ in (0, 1)], 1)
    ir += .08 * tail / (np.abs(tail).max() + 1e-9)
    n = fast(len(v) + k)
    return np.fft.irfft(np.fft.rfft(v, n, axis=0) * np.fft.rfft(ir, n, axis=0), n, axis=0)[:len(v) + k]


def through(y, how="cone", much=1., hall=0., seed=0, room=0.):
    """A sound (one or two columns, 48000 a second) through a thing. As long (without room and hall) and as loud as it was."""
    if how not in WAYS:
        raise ValueError(f"nothing is called {how!r}. There are: {', '.join(WAYS)}")
    q, bare = WAYS[how], stereo(np.asarray(y, float))
    x = bare.mean(1)
    if np.abs(x).max() < 1e-5:
        return bare.astype("f4")
    r = chance("megaphone", how, seed)
    if "chest" in q:
        return _loud(stereo(coloured(x, much, **q)), bare, 1., hall, room, seed)
    n = fast(len(x) + RATE // 2)
    X, f = np.fft.rfft(band(x, q["lo"], 0, min(2, q["order"])), n), np.fft.rfftfreq(n, 1 / RATE)
    h = np.ones(len(f), complex)
    for hz, sharp, k in q["hums"]:                             # what hums along
        s = 1j * f / hz
        h += k * (s / sharp) / (1 + s / sharp + s * s)
    if q["back"]:                                              # one part runs back to the mouth and comes again
        h /= 1 + q["back"] * np.exp(-1j * TAU * f * q["long"]) / (1 + 1j * f / 2600)
    v = np.fft.irfft(X * h, n)[:len(x)]
    # pressed: the loud syllables no longer stand far over the soft ones
    e = np.sqrt(np.maximum(0, band(v * v, 0, 22, 1))) + 1e-6
    loud = np.percentile(e, 95)
    v = v * (np.maximum(e, loud * .05) / loud) ** (-.38 if how in ("electric", "radio", "telephone") else -.22)
    v = v * np.clip(e / (loud * .035), 0, 1) ** .8             # but a breath and a smack of the lips between the words are not lifted with them
    v = v / (np.percentile(np.abs(v), 99.5) + 1e-9)
    p = q["push"]
    v = np.tanh(p * (v + .06 * p)) - np.tanh(.06 * p * p) if p > 1 else v      # it is not driven equally in both directions: that is the rasp
    v = band(band(v, q["lo"] * .8, q["hi"], min(3, q["order"])), 0, q["hi"], 2)
    if how == "electric":                                      # it is switched on, it whistles for a moment, it hisses as long as the button is down
        t = np.arange(len(v)) / RATE
        first = max(0., float(np.argmax(np.abs(x) > .06 * np.abs(x).max())) / RATE)
        if first > .25:
            whistle = np.sin(TAU * np.cumsum(1980 + 60 * np.exp(-t / .1)) / RATE) * np.exp(-((t - first * .45) / min(.16, first * .3)) ** 2)
            v = v + .10 * whistle
        v = v + .006 * band(noise(r, len(v) / RATE)[:len(v)], 700, 3600)
    elif how == "radio":
        v = v + .004 * band(noise(r, len(v) / RATE)[:len(v)], 400, 4000)
    v = stereo(v)
    if "beside" in q:
        k, hz = q["beside"]
        v = v * db(lufs(energy(bare, len(bare))) - lufs(energy(v, len(v)))) + db(k) * stereo(band(x, 0, hz, 1))
    return _loud(v, bare, much, hall, room, seed)


def _loud(v, bare, much, hall, room, seed):
    """As loud as before, and then the place around it."""
    keep = lufs(energy(bare, len(bare)))
    even = lambda z: z * db(keep - lufs(energy(z, len(z))))
    v = even(v)
    if much < 1:
        v = even(v * much + bare * (1 - much))
    if room:
        v = even(around(v, room, seed))
    if hall:
        k = len(v)
        late = np.zeros((k, 2))                                # the houses on the other side
        for at, g, side in ((.11, .20, -.5), (.19, .13, .6)):
            a = int(at * RATE)
            late[a:] += band(v[:max(0, k - a)], 300, 2200) * g * np.array([1 - side, 1 + side])
        v = soft(echo(np.pad(v + late, ((0, int(hall * RATE)), (0, 0))), hall, .16, 2400)[:k + int(hall * RATE)], .001, .05)
    top = np.abs(v).max()
    if top > .89:                                              # the peaks are bent, not the whole line made softer
        v = np.tanh(1.1 * v / top) / np.tanh(1.1) * .89
        v = v * min(1., db(keep - lufs(energy(v, len(v)))))
    return v.astype("f4")


def main(a):
    q = argparse.ArgumentParser(prog="megaphone.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    q.add_argument("sound"), q.add_argument("out")
    q.add_argument("--how", default="cone", choices=list(WAYS))         # the ways are in WAYS, above
    q.add_argument("--much", type=float, default=1.)
    q.add_argument("--room", type=float, default=0.)
    q.add_argument("--echo", type=float, default=0.)
    q = q.parse_args(a)
    if not Path(q.sound).exists():
        return f"There is no file {q.sound}"
    if Path(q.sound).resolve() == Path(q.out).resolve():
        return "Give the new sound another name, or the bare voice is lost"
    tool = os.environ.get("FFMPEG", "ffmpeg")
    sides = subprocess.run([tool, "-i", q.sound], capture_output=True).stderr.decode(errors="replace")
    sides = 1 if re.search(r"Audio:.*\bmono\b", sides) else 2      # asked for two sides, ffmpeg makes one side 3 dB softer
    raw = subprocess.run([tool, "-v", "error", "-i", q.sound, "-f", "f32le", "-ar", str(RATE), "-ac", str(sides), "-"], capture_output=True)
    if raw.returncode or not raw.stdout:
        return f"{q.sound} cannot be read: {raw.stderr.decode()[-300:]}"
    y = np.repeat(np.frombuffer(raw.stdout, "f4").reshape(-1, sides), 3 - sides, 1)
    v = through(y, q.how, q.much, q.echo, room=q.room)
    sides = 2 if q.room or q.echo else sides
    Path(q.out).parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([tool, "-v", "error", "-y", "-f", "f32le", "-ar", str(RATE), "-ac", str(sides), "-i", "-", *(["-c:a", "pcm_s24le"] if q.out.endswith(".wav") else []), q.out], input=np.ascontiguousarray(v[:, :sides]).tobytes(), check=True)
    print(f"{q.out}: {len(v) / RATE:.2f} s through a {q.how}, {lufs(energy(v, len(v))):.1f} LUFS as before ({lufs(energy(y, len(y))):.1f})")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
