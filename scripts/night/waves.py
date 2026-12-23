"""Tools for sounds made by code: noise, filters, things that ring, rooms that answer, loudness. Only numpy.

A sound is an array of numbers, 48,000 for each second: one row (mono), or two columns (left, right). r is always a random generator with a fixed beginning:
the same name and number give the same sound on every computer."""
import zlib

import numpy as np

RATE = 48000
F = np.float32
TAU = 2 * np.pi


def chance(*what):
    """A random generator that is fixed by names and numbers."""
    return np.random.default_rng(zlib.crc32(" ".join(map(str, what)).encode()))


def size(sec):
    return max(1, int(round(sec * RATE)))


def T(sec):
    """The time in seconds, for every sample."""
    return np.arange(size(sec)) / RATE


def db(v):
    return 10. ** (np.asarray(v, float) / 20)


def line(t, *points):
    """A curve through (second, value) points."""
    return np.interp(t, [p[0] for p in points], [p[1] for p in points])


def noise(r, sec):
    return r.standard_normal(size(sec))


def fast(n):
    """The next length with which the Fourier transform is quick."""
    best = 1 << int(np.ceil(np.log2(max(n, 1))))
    for a in (1, 3, 5, 9, 15):
        k = a << max(0, int(np.ceil(np.log2(max(n, 1) / a))))
        if n <= k < best:
            best = k
    return best


# -------------------------------------------------------------------- filters
def _slope(s, order):
    return 1 + s if order == 1 else 1 + np.sqrt(2) * s + s * s


def answer(n, lo=0, hi=0, order=2):
    """What a Butterworth filter does to each frequency of a transform of n samples. It never sounds before its cause."""
    w = np.tan(np.pi * np.minimum(np.arange(n // 2 + 1) / n, .49999))
    h = np.ones(len(w), complex)
    if hi and hi < RATE * .49:
        h /= _slope(1j * w / np.tan(np.pi * hi / RATE), order)
    if lo:
        s = 1j * w / np.tan(np.pi * lo / RATE)
        h *= s ** order / _slope(s, order)
    return h


def band(y, lo=0, hi=0, order=2):
    """Only what lies between two pitches."""
    y = np.asarray(y, float)
    n = fast(len(y) + int(RATE * min(.5, 3 / (lo or hi or 1000))) + 64)
    h = answer(n, lo, hi, order)
    return np.fft.irfft(np.fft.rfft(y, n, axis=0) * (h[:, None] if y.ndim == 2 else h), n, axis=0)[:len(y)]


def through(x, freqs, t60, amps=1., tail=0.):
    """A noise or knocks sent through a body that rings at these pitches (a cup, a door leaf, a mouth)."""
    freqs = np.atleast_1d(np.asarray(freqs, float))
    t60, amps = np.broadcast_to(t60, freqs.shape), np.broadcast_to(amps, freqs.shape)
    n = len(x) + size(tail) if tail else len(x)
    m = fast(n + int(RATE * min(2., float(t60.max()))))
    z = np.exp(-1j * TAU * np.arange(m // 2 + 1) / m)
    h = 0
    for f, q, a in zip(freqs, t60, amps):
        g = np.exp(-6.91 / (q * RATE))
        h = h + a * (1 - g) / (1 - 2 * g * np.cos(TAU * f / RATE) * z + g * g * z * z)
    return np.fft.irfft(np.fft.rfft(x, m) * h, m)[:n]


def spread(x, mid, wide=.5, loud=None):
    """Air that moves: noise whose colour travels. mid(t), wide(t) and loud(t) are curves [(second, Hz)], [(second, octaves)], [(second, 0...1)]."""
    t = np.arange(len(x)) / RATE
    n = fast(len(x))
    X, f = np.fft.rfft(x, n), np.maximum(np.fft.rfftfreq(n, 1 / RATE), 1)
    c = np.log2(line(t, *mid)) if isinstance(mid, (list, tuple)) else np.full(len(t), np.log2(mid))
    w = line(t, *wide) if isinstance(wide, (list, tuple)) else wide
    out = np.zeros(len(x))
    lo, hi = max(4.5, c.min() - 2.5 * np.max(w)), min(14.4, c.max() + 2.5 * np.max(w))
    for b in np.arange(lo, hi + .3, .4):
        piece = np.fft.irfft(X * np.exp(-.5 * ((np.log2(f) - b) / .24) ** 2), n)[:len(x)]
        out += piece * 2. ** (-(b - 10) / 2) * np.exp(-.5 * ((b - c) / w) ** 2)
    return out * (line(t, *loud) if loud else 1.)


def coloured(r, n, points, slow=0.):
    """n samples of a steady noise whose spectrum goes through (Hz, dB) points. End and beginning fit together, so it can be repeated without a seam."""
    f = np.fft.rfftfreq(n, 1 / RATE)
    a, b = zip(*points)
    level = np.interp(np.log2(np.maximum(f, 1)), np.log2(a), b, left=b[0] - 60, right=b[-1] - 40)
    level[f < 25] = -200
    z = (r.standard_normal(len(f)) + 1j * r.standard_normal(len(f))) * db(level)
    y = np.fft.irfft(z, n)
    if slow:                                                   # it swells and falls, also in a circle
        y *= db(slow * circle(r, n))
    return y / np.sqrt(np.mean(y ** 2))


def circle(r, n, parts=6):
    """A slow, uneven wave between about -1 and 1 that ends where it began."""
    t = np.arange(n) / n
    y = sum(r.normal() / k ** .6 * np.sin(TAU * (k * t + r.random())) for k in range(1, parts + 1))
    return y / (np.abs(y).max() + 1e-9)


# -------------------------------------------------------------------- things that sound
def ring(sec, freqs, t60, amps=1., r=None, soft=.0003, beat=.0):
    """Something hard that is struck: its tones die away, each in its own time (t60: seconds until it is 60 dB quieter). The blow is at 0."""
    t = T(sec)
    freqs = np.atleast_1d(np.asarray(freqs, float))
    y = np.zeros(len(t))
    for f, q, a in zip(freqs, np.broadcast_to(t60, freqs.shape), np.broadcast_to(amps, freqs.shape)):
        if 20 < f < 19000:
            u = t[:size(min(sec, 1.2 * q))]
            e = a * np.exp(-6.91 * u / q)
            y[:len(u)] += e * np.sin(TAU * f * u)
            if beat:
                y[:len(u)] += .3 * e * np.sin(TAU * f * (1 + beat) * u + (r.random() * 6 if r else 1))
    return y * (1 - np.exp(-t / soft))


def tick(r, sec, lo, hi, fall):
    """A very short burst of noise: the click of a contact. fall: seconds until it is about a third."""
    return band(noise(r, sec), lo, hi) * np.exp(-T(sec) / fall)


def thump(sec, high, low, fall=.03, long=.08, soft=.0015):
    """A blow that one feels: a low tone that falls from high to low (Hz), and the dull noise of the material round it. A bare tone would be a drum.
    Recorded steps, chairs and cases have 10 dB less under 130 Hz than one thinks: keep it small."""
    t = T(sec)
    tone = np.sin(TAU * (low * t + (high - low) * fall * (1 - np.exp(-t / fall))))
    dull = band(chance("thump", sec, high, low).standard_normal(len(t)), low * .9, high * 2.4)
    return (.38 * tone + .30 * dull / (np.std(dull) + 1e-9)) * np.exp(-t / long) * (1 - np.exp(-t / soft))


def grains(r, sec, many, long, lo, hi, shape=None, top=1.):
    """Many tiny cracks: gravel, paper, fire. many: how many in a second. long: (shortest, longest) in seconds. shape: curve [(second, 0...1)] for how dense they lie."""
    n = size(sec)
    y = np.zeros(n + size(long[1]))
    t = np.linspace(0, sec, 400)
    dense = line(t, *shape) if shape else np.ones(400)
    where = np.cumsum(dense) / dense.sum()
    for u in r.random(r.poisson(many * sec * dense.mean() / (dense.max() or 1))):
        i = min(int(np.interp(u, where, t) * RATE), n - 1)
        k = size(r.uniform(*long))
        y[i:i + k] += r.lognormal(-1, .8) * r.standard_normal(k) * np.exp(-np.arange(k) / k * 5)
    y = band(y[:n], lo, hi)
    return y / (np.abs(y).max() + 1e-9) * top


def reed(phase, parts=24, dark=1.):
    """A buzzing tone with overtones, from its phase in turns (cumsum of Hz / RATE). dark: how fast they get weaker."""
    y = np.zeros(len(phase))
    top = np.gradient(phase).max() * RATE
    for h in range(1, parts + 1):
        if h * top < 18000:
            y += np.sin(TAU * h * phase) / h ** dark
    return y


def squeak(r, sec, f0, f1, rough=.05):
    """Wood or a hinge that sticks and slips: small jerks, f0 to f1 of them in a second, no two alike. Send it through() the thing that rings."""
    t = T(sec)
    wob = np.interp(t, np.linspace(0, sec, 9), r.normal(0, .09, 9))
    phase = np.cumsum(line(t, (0, f0), (sec * .5, (f0 + f1) / 2 * r.uniform(.85, 1.2)), (sec, f1)) * (1 + wob)) / RATE
    k = int(phase[-1]) + 3
    own = np.interp(phase, np.arange(k), r.normal(0, rough, k)) + phase
    return np.diff(np.floor(own), prepend=0).clip(0, 1) * np.interp(phase, np.arange(k), r.lognormal(0, .45, k))


# -------------------------------------------------------------------- putting together
def soft(y, a=.002, b=.03):
    """A soft beginning and end, so nothing clicks."""
    y = np.array(y, float)
    u, v = min(len(y), size(a)), min(len(y), size(b))
    up, down = np.sin(np.linspace(0, np.pi / 2, u)) ** 2, np.cos(np.linspace(0, np.pi / 2, v)) ** 2
    y[:u] *= up[:, None] if y.ndim == 2 else up
    y[len(y) - v:] *= down[:, None] if y.ndim == 2 else down
    return y


def lay(*parts):
    """Sounds over each other: a sound, or (second, sound), or (second, sound, strength)."""
    parts = [p if isinstance(p, tuple) else (0, p) for p in parts]
    parts = [(size(p[0]) if p[0] > 0 else 0, np.asarray(p[1]), p[2] if len(p) > 2 else 1.) for p in parts]
    two = any(y.ndim == 2 for _, y, _ in parts)
    n = max(i + len(y) for i, y, _ in parts)
    out = np.zeros((n, 2) if two else n)
    for i, y, k in parts:
        out[i:i + len(y)] += k * (y[:, None] if two and y.ndim == 1 else y)
    return out


def one(y):
    """The same sound with its highest point at 1."""
    return y / (np.abs(y).max() + 1e-12)


def stereo(y):
    return np.stack([y, y], 1) if y.ndim == 1 else y


def pan(y, p):
    """p from -1 (left) to 1 (right): a number, or one for each sample. The strength stays the same."""
    p = np.clip(np.asarray(p, float), -1, 1)
    k = np.stack(np.broadcast_arrays(np.sqrt(1 - p), np.sqrt(1 + p)), -1)
    return stereo(y) * k


def wide(y, ms=9, much=.35):
    """One channel becomes two that are not quite the same."""
    k = int(ms * RATE / 1000)
    a, b = np.r_[y, np.zeros(k)], np.r_[np.zeros(k), y]
    return np.stack([a + much * b, a - much * b], 1)


def faster(y, k):
    """Played faster and higher (k over 1), or slower and lower."""
    return np.interp(np.arange(0, len(y) - 1, k), np.arange(len(y)), y)


_halls = {}


def echo(y, sec, much=.15, dark=4000, near=.004):
    """The room answers. sec: until the echo is gone (60 dB). much: how strong the echo is, 1 is as strong as the sound. dark: walls swallow what is higher."""
    k = round(sec, 3), dark, near
    if k not in _halls:
        n = size(sec)
        t = np.arange(n) / RATE
        ir = np.zeros((n + size(near), 2))
        for ch in (0, 1):
            r = chance("hall", k, ch)
            x = r.standard_normal(n)
            tail = .6 * band(x, 150, dark) * np.exp(-6.91 * t / sec) + .4 * band(x, 150, dark * .35) * np.exp(-6.91 * t / (sec * 1.15))
            for d in np.sort(r.uniform(.002, min(.05, sec / 4), 7)):       # the first walls
                tail[size(d)] += r.choice((-1, 1)) * np.abs(tail).max() * 4 * np.exp(-6.91 * d / sec)
            ir[size(near):, ch] = band(tail, 150, dark)
        _halls[k] = ir / np.sqrt((ir ** 2).sum(0).mean())
    ir, y = _halls[k], stereo(np.asarray(y))
    n, block = len(y) + len(ir) - 1, min(len(y), 10 * RATE)
    m = fast(block + len(ir))
    wall, out = np.fft.rfft(ir, m, axis=0) * much, np.zeros((n, 2), F if len(y) > block else float)
    for i in range(0, len(y), block):                          # ten seconds at a time, so a long piece needs little memory
        piece = np.fft.irfft(np.fft.rfft(y[i:i + block], m, axis=0) * wall, m, axis=0)[:n - i]
        out[i:i + len(piece)] += piece
    out[:len(y)] += y
    return out


# -------------------------------------------------------------------- measuring
def ear(n):
    """The weighting of ITU-R BS.1770 for a transform of n samples: low sounds count less, as in the ear."""
    z = np.exp(-1j * TAU * np.arange(n // 2 + 1) / n)
    a = (1.53512485958697 - 2.69169618940638 * z + 1.19839281085285 * z * z) / (1 - 1.69065929318241 * z + .73248077421585 * z * z)
    b = (1 - 2 * z + z * z) / (1 - 1.99004745483398 * z + .99007225036621 * z * z)
    return a * b


HOP = 480                                                      # 10 ms
_ears = {}


def energy(part, n):
    """The energy that the ear hears, for each 10 ms, both sides together. part(i, j) gives the samples i to j, so a long film needs little memory."""
    if isinstance(part, np.ndarray):
        whole = stereo(part)
        part = lambda i, j: whole[i:j]
    out = np.zeros(-(-n // HOP))
    block, before = min(20 * RATE, max(n, HOP)), RATE // 2
    m = fast(block + (before if n > block else 2400))
    if m not in _ears:
        _ears.clear() if len(_ears) > 12 else None
        _ears[m] = ear(m)[:, None]
    k = _ears[m]
    for i in range(0, n, block):
        a, j = max(0, i - before), min(n, i + block)
        y = np.fft.irfft(np.fft.rfft(part(a, j), m, axis=0) * k, m, axis=0)[i - a:j - a]
        e = (y ** 2).sum(1)
        e = np.pad(e, (0, -len(e) % HOP)).reshape(-1, HOP).sum(1) / HOP
        out[i // HOP:i // HOP + len(e)] = e
    return out


def lufs(e):
    """Loudness of a whole piece from its energies, with the two gates of ITU-R BS.1770."""
    say = lambda v: -.691 + 10 * np.log10(v + 1e-14)
    c = np.r_[0, np.cumsum(e)]
    w = min(40, len(e))
    p = (c[w:] - c[:-w])[::10] / w if len(e) > 50 else np.array([e.mean()])
    p = p[say(p) > -70]
    if not len(p):
        return -99.
    return float(say(p[say(p) >= say(p.mean()) - 10].mean()))


def strong(y, sec=.1):
    """How loud a short sound is at its loudest moment, as the ear hears it, in dB (the same scale as LUFS)."""
    e = energy(stereo(y), len(y))
    w = max(1, int(sec * 100))
    c = np.r_[0, np.cumsum(np.r_[e, np.zeros(w)])]
    return float(-.691 + 10 * np.log10((c[w:] - c[:-w]).max() / w + 1e-14))
