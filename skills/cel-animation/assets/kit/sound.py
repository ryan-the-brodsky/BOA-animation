"""Sound from the same frame numbers as the picture.   python sound.py out.wav     mixes it and checks that every sound comes on its frame

The cues stand in one table, CUES in shots/cues.py:   (shot, frame, noise, strength, options)
frame is a number, or the name of a cue of that shot (cues=dict(touch=54) in @shot), so that a change of the picture moves the sound with it.
Noises: step cup door cloth wind hum leaf chime. Each is a function(sec, seed) that returns the samples and the moment of its attack; add your own below."""
import sys
import wave
import zlib
from pathlib import Path
import numpy as np
from scipy import signal
import film
import style

SR = 48000
LOUD = -20.                                                   # wanted loudness of the whole film in LUFS
SLOW = {"wind", "hum"}                                        # noises without an attack: they lie under a scene


# ------------------------------------------------------------------ noises
def _t(sec):
    return np.arange(int(sec * SR)) / SR


def _hiss(sec, lo, hi, *seed):
    x = np.random.default_rng([ord(c) for c in repr(seed)]).normal(0, 1, int(sec * SR))
    return signal.sosfilt(signal.butter(2, (lo, hi), "bandpass", fs=SR, output="sos"), x)


def _ring(sec, tones):
    """Tones that die away: [(frequency, strength, seconds)]."""
    t = _t(sec)
    return sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, a, d in tones)


def step(sec=.3, seed=0):
    """A shoe on a wooden floor."""
    t = _t(sec)
    return _ring(sec, [(92, 1, .05), (178, .6, .03), (420, .25, .012)]) + .5 * _hiss(sec, 300, 2500, "step", seed) * np.exp(-t / .012), 0


def snow(sec=.4, seed=0):
    """A shoe in fresh snow: it breaks the crust, then it presses."""
    t = _t(sec)
    grain = .45 + .55 * np.abs(_hiss(sec, 20, 90, "grain", seed)) / .3
    return _hiss(sec, 700, 5200, "snow", seed) * grain * (np.exp(-t / .03) + .5 * np.exp(-((t - .13) / .05) ** 2)) + .5 * _ring(sec, [(84, 1, .04)]), 0


def cup(sec=.5, seed=0):
    """A full cup set down on a table: the table first, then the china."""
    t = _t(sec)
    return _ring(sec, [(140, .8, .05), (310, .5, .03), (1720, .30, .06), (2890, .22, .05), (4350, .12, .03)]) + .5 * _hiss(sec, 600, 5000, "cup", seed) * np.exp(-t / .006), 0


def door(sec=.9, seed=0):
    """A door that falls shut: the leaf, then the latch."""
    t = _t(sec)
    x = _ring(sec, [(64, 1, .12), (118, .8, .08), (236, .4, .05)]) + .6 * _hiss(sec, 150, 1800, "door", seed) * np.exp(-t / .03)
    k = int(.07 * SR)
    x[k:] += .5 * (_ring(sec, [(1150, .5, .02), (2300, .3, .012)]) + _hiss(sec, 900, 5000, "latch", seed) * np.exp(-t / .005))[:-k]
    return x, 0


def cloth(sec=.5, seed=0):
    """A sleeve that moves."""
    t = _t(sec)
    e = np.minimum(1, t / .012) * np.exp(-t / (sec * .28)) * (1 + .5 * np.sin(2 * np.pi * 9 * t + seed))
    return _hiss(sec, 700, 5200, "cloth", seed) * e, 0


def leaf(sec=.6, seed=0):
    """A small, soft pluck: something light is touched."""
    return _ring(sec, [(523, .7, .12), (1046, .5, .09), (1568, .25, .05), (3100, .15, .012)]) + .2 * _hiss(sec, 1500, 6000, "leaf", seed) * np.exp(-_t(sec) / .008), 0


def chime(sec=2.6, seed=0):
    """Two notes of a music box, the second a fifth above the first."""
    x = _ring(sec, [(392, .8, .8), (784, .5, .5), (1571, .3, .2), (2360, .12, .1)])
    k = int(.25 * SR)
    x[k:] += .9 * _ring(sec, [(587.3, .8, .9), (1174.7, .5, .5), (2352, .3, .2)])[:-k]
    return x, 0


def wind(sec=3., seed=0):
    """Wind round the houses, both ends faded."""
    t = _t(sec)
    g = 1 + .5 * np.sin(2 * np.pi * .31 * t + seed) + .3 * np.sin(2 * np.pi * .83 * t + 2 * seed)
    x = _hiss(sec, 180, 700, "wind", seed) * g + .25 * _hiss(sec, 700, 1500, "whistle", seed) * g ** 2
    return x * np.minimum(1, np.minimum(t, sec - t) / min(.4, sec / 3)), 0


def hum(sec=3., seed=0):
    """An old lamp in a quiet room."""
    t = _t(sec)
    x = _ring(sec, [(100, .5, 1e9), (200, .3, 1e9), (300, .1, 1e9)]) + .8 * _hiss(sec, 80, 420, "room", seed)
    return x * np.minimum(1, np.minimum(t, sec - t) / min(.25, sec / 3)), 0


# ------------------------------------------------------------------ the mix
def cues():
    """[(film frame, name, strength, options, 'shot @ frame')] for every sound of the film."""
    film.load()
    m = sys.modules.get("cues")
    out, inside = [], {s.name: s for s in film.order()}
    for row in getattr(m, "CUES", ()):
        shot, f, name, k, *opt = row
        if shot not in inside:
            continue                                          # the shot is not in the film at the moment
        if name.startswith("_") or not callable(globals().get(name)):
            raise KeyError(f"shots/cues.py: no noise called {name!r}")
        s = inside[shot]
        if isinstance(f, str):
            if f not in s.cues:
                raise KeyError(f"shots/cues.py: the shot {shot} has no cue {f!r}, only {list(s.cues)}")
            f = s.cues[f]
        out.append((film.start(shot) + f, name, k, opt[0] if opt else {}, f"{shot} @ {f}"))
    return sorted(out, key=lambda q: q[0])


def loudness(x):
    """Loudness of a stereo mix in LUFS, as in ITU-R BS.1770."""
    y = signal.lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585], x, axis=0)
    y = signal.lfilter([1, -2, 1], [1, -1.99004745483398, .99007225036621], y, axis=0)
    n, h = int(.4 * SR), int(.1 * SR)
    p = np.array([(y[i:i + n] ** 2).mean(0).sum() for i in range(0, max(1, len(y) - n + 1), h)]) + 1e-12
    db = lambda v: -.691 + 10 * np.log10(v)
    p = p[db(p) > -70]
    if not len(p):
        return -99.
    return float(db(p[db(p) > db(p.mean()) - 10].mean()))


def mix(table=None):
    """The whole film as stereo samples, as long as the picture to the sample, at the wanted loudness."""
    x = np.zeros((round(film.length() * SR / style.FPS), 2))
    for n, name, k, opt, where in cues() if table is None else table:
        opt = dict(opt)
        pan = opt.pop("pan", 0.)                              # -1 left … 1 right
        for ch in (0, 1):
            y, hit = globals()[name](**{**opt, "seed": opt.get("seed", zlib.crc32(f"{name} {where}".encode()) % 9973) + (100 * ch if name in SLOW else 0)})
            y = y / (np.abs(y).max() + 1e-9) * k * np.cos((pan * (1 if ch == 0 else -1) + 1) * np.pi / 4) * 1.2
            a = max(0, round((n / style.FPS - hit) * SR))
            y = y[:max(0, len(x) - a)]
            x[a:a + len(y), ch] += y
    if np.abs(x).max() > 0:
        x *= 10 ** ((LOUD - loudness(x)) / 20)
        x = np.tanh(x / .89) * .89 if np.abs(x).max() > .89 else x        # no peak above -1 dB
    return x


def check(x, table=None):
    """Is there an attack within one frame of every cue? Returns a list of complaints."""
    out, one = [], SR / style.FPS
    y = np.abs(signal.sosfilt(signal.butter(2, 250, "highpass", fs=SR, output="sos"), x.mean(1)))
    w = int(.012 * SR)
    e = np.r_[np.zeros(1), np.cumsum(y ** 2)]
    for n, name, k, opt, where in cues() if table is None else table:
        if name in SLOW:
            continue
        at = round(n * one)
        lo, hi = max(w, int(at - 6 * one)), min(len(y) - w, int(at + 6 * one))
        t = np.arange(lo, hi, 48)
        rise = 10 * np.log10((e[t + w] - e[t] + 1e-9) / (e[t] - e[t - w] + 1e-9))
        near = np.abs(t - at) <= one
        if not near.any() or rise[near].max() < 4:
            out.append(f"{name} at {where} (film frame {n}): " + ("comes too early or too late" if rise.max() >= 6 else "cannot be heard over the rest"))
    return out


def write(path, table=None):
    """Mix the film into a wav file. False if there is no sound."""
    if not cues():
        return False
    x = mix(table)
    with wave.open(str(path), "wb") as f:
        f.setnchannels(2)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    return True


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    if not write(sys.argv[1]):
        raise SystemExit("there are no cues for the shots in the film")
    x = mix()
    bad = check(x)
    for n, name, k, _, where in cues():
        print(f"{n:6d}  {name:7s} {k:.2f}  {where}")
    print(f"{Path(sys.argv[1])}  {len(x) / SR:.3f} s, {loudness(x):.1f} LUFS, peak {20 * np.log10(np.abs(x).max()):.1f} dB")
    print("\n".join(bad) or "every sound comes within one frame of its cue")
    raise SystemExit(bool(bad))
