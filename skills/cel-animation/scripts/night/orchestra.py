"""The orchestra of the studio: players made by code, in a room. No recording is used, only numpy and scipy.

What keeps it from sounding like a keyboard:
- a wind, brass or string player plays a LINE, not single notes: one breath or one bow has one phase, pitch glides from note to note, vibrato comes late and is never the same
- loud is not only louder but brighter (brass most of all), and the bright part comes a little after the dark one
- a section is really that many players: each with an instrument (body) of their own, a chair of their own in the room, some milliseconds and some cents beside the others
- what is struck or plucked is made of its real modes: rosewood bars 1 : 3 : 6, steel bars 1 : 2.76 : 5.4, a kettle drum 1 : 1.5 : 2, a cymbal of 700 tones
- every chair has its own first echoes from the six walls; one common hall lies behind all of them

    sing(name, notes, sec, seed)      one player plays a line -> one channel, without a room
    bar, pluck, kettle, drum          one stroke: xylophone, celesta ... / harp, bass, pizzicato / timpani / drums, cymbals, blocks
    Stage(sec).play(name, notes)      a player or a whole section plays a line on its chairs
    Stage(sec).line(sound, chair)     anything else, laid on a chair
    Stage(sec).room(track)            everything together, and the hall answers -> two channels

A note is N(on, off, pitch, k, flags): seconds, seconds, half tones (60 = middle C), strength 0 (nothing) to 1 (as loud as it goes; mf is .57), and letters:
  s short   ~ tied to the next one (one bow, one breath)   > accent   / slides up or down into it   \\ falls off at its end   t trill   * tremolo   v no vibrato
  w wah (plunger opens)   W wah-wah-wah   f flutter   u scoop from below   b bends down and out of tune   n the next half tone up in the trill is a whole tone
"""
import zlib
from collections import namedtuple
from functools import lru_cache

import numpy as np
from scipy import fft as sfft
from scipy.signal import lfilter, oaconvolve

RATE = 48000
CR = 1000                                                      # steps a second for everything a player does with fingers, bow and breath
TAU = 2 * np.pi
F = np.float32
N = namedtuple("N", "on off p k fl", defaults=("",))

hz = lambda m: 440. * 2. ** ((np.asarray(m, float) - 69) / 12)
db = lambda v: 10. ** (np.asarray(v, float) / 20)
level = lambda k: db(36. * (np.asarray(k, float) - .57))       # pp -13, p -9, mf 0, f +5, ff +11 dB


def chance(*what):
    return np.random.default_rng(zlib.crc32(" ".join(map(str, what)).encode()))


def size(sec):
    return max(1, int(round(sec * RATE)))


def curve(r, n, many):
    """A random curve, `many` turns a second at CR steps: slow hands, never still. About -1 to 1."""
    k = int(n / CR * many) + 4
    x = np.linspace(0, k - 3.001, n) + r.random()
    p = r.standard_normal(k + 1) * .6
    i = x.astype(int)
    u = x - i
    u = u * u * (3 - 2 * u)
    return p[i] * (1 - u) + p[i + 1] * u


# ==================================================================== filters: bodies of instruments, mutes
def answer(n, direct=1., peaks=(), lo=0, hi=0, tilt=0.):
    """A small body as an answer of n samples. peaks: (Hz, how sharp, how strong). lo, hi: nothing below, nothing above. tilt: dB for each octave over 1000 Hz."""
    f = np.fft.rfftfreq(n * 2, 1 / RATE)
    s = 1j * f
    H = np.full(len(f), direct, complex)
    if lo:
        H *= (s / lo) ** 2 / (1 + 1.3 * s / lo + (s / lo) ** 2)
    if hi:
        H /= 1 + 1.3 * s / hi + (s / hi) ** 2
    if tilt:
        H *= np.maximum(f / 1000, .05) ** (tilt / 6.02)
    for f0, q, g in peaks:
        H += g * (s / f0 / q) / (1 - (f / f0) ** 2 + s / f0 / q)
    H[-1] = H[-1].real
    h = np.fft.irfft(H)[:n]
    return h * np.r_[np.ones(n - n // 4), np.cos(np.linspace(0, np.pi / 2, n // 4)) ** 2]


BOX = dict(                                                    # the four lowest resonances of the box, the hill of the bridge, how long the answer
    violin=([(278, 16, .85), (405, 24, .45), (462, 34, 1.15), (545, 36, 1.25)], 2500, 620, 4096),
    viola=([(222, 16, .85), (335, 24, .45), (372, 32, 1.1), (438, 34, 1.2)], 1950, 500, 6144),
    cello=([(98, 14, .8), (152, 20, .5), (178, 26, 1.1), (222, 26, 1.2)], 1450, 260, 9000),
    bass=([(62, 10, .8), (98, 14, 1.0), (118, 16, 1.1), (164, 18, .9)], 850, 190, 12000))


@lru_cache(200)
def box(kind, who):
    """The body of one string instrument. No two violins are alike, and vibrato sweeps the overtones over these peaks: that is what makes it a violin."""
    r = chance("box", kind, who)
    low, hill, first, n = BOX[kind]
    rows = [(f * r.uniform(.95, 1.05), q * r.uniform(.8, 1.2), g * r.uniform(.8, 1.2)) for f, q, g in low]
    f = first
    while f < 9500:
        o = np.log2(f / hill)
        shape = -3.5 * np.exp(-((o + 1.0) / .45) ** 2) + 2.6 * np.exp(-(o / .55) ** 2) - 14. * max(0., o - .40)
        rows.append((f, r.uniform(22, 48), float(db(shape)) * r.lognormal(0, .38) * r.choice((-1, 1)) * .8))
        f += r.exponential(46) * (f / 1000) ** .55 * (first / 620) ** .4 + 14
    t = np.arange(n) / RATE
    h = np.zeros(n)
    for f, q, g in rows:
        a = np.pi * f / q
        h += 2 * a * g / RATE * np.exp(-a * t) * np.sin(TAU * f * t + r.uniform(-.4, .4))
    h[0] += .06
    h[1:4] += .02
    f = np.fft.rfftfreq(n, 1 / RATE)
    s = 1j * f / (low[0][0] * 1.15)                            # under its lowest resonance a box gives hardly any sound: the ground note of a low string is only imagined
    H = np.fft.rfft(h) * s ** 2 / (1 + 1.3 * s + s ** 2)
    m = np.abs(H)
    k = np.arange(len(m))
    a, b, c = (k / 1.16).astype(int), np.minimum((k * 1.16).astype(int) + 1, len(m)), np.r_[0, np.cumsum(m * m)]
    H *= np.maximum(1, .42 * np.sqrt((c[b] - c[a]) / (b - a)) / (m + 1e-12))      # between two resonances lies a valley, but never a hole that swallows a note
    h = np.fft.irfft(H, n)
    m = np.abs(H)
    return h / np.sqrt(np.mean(m[(f > hill * .12) & (f < hill * 1.3)] ** 2))


# mutes and bells: (direct, peaks, lo, hi)
BELL = dict(
    open=(1., [], 0, 0), clarinet=(1., [(1250, 2.2, .25), (2900, 3, .2)], 0, 9000), flute=(1., [], 0, 9500), oboe=(.10, [(1020, 3.2, 1.), (2850, 5, .5)], 380, 8000),
    bassoon=(.26, [(470, 4., 1.), (1130, 4, .62), (2350, 5, .14)], 110, 6000), trumpet=(1., [(1250, 1.6, .3), (2600, 3, .15)], 0, 11000), trombone=(1., [(520, 2., .4), (1500, 3, .15)], 0, 8000),
    horn=(1., [(420, 2.2, .5), (820, 3, .12)], 0, 4200), tuba=(1., [(235, 2., .5), (480, 3, .2)], 0, 3000), straight=(.10, [(1900, 2.6, .9), (3250, 3.5, .8)], 1100, 9000), cup=(.12, [(880, 1.6, .9), (2700, 3, .10)], 280, 4200),
    harmon=(.30, [(2350, 5., .75), (3650, 6, .9), (5300, 3.5, .7)], 200, 11000), shut=(.05, [(480, 3.5, .55)], 200, 2200), wide=(.55, [(1350, 2., .9), (2700, 3, .3)], 250, 9000), sordino=(.5, [(950, 2.5, .7)], 150, 2100))


@lru_cache(100)
def bell(name, who=0):
    r = chance("bell", name, who)
    d, peaks, lo, hi = BELL[name]
    few = [(f, r.uniform(4, 9), r.uniform(-.12, .12)) for f in np.geomspace(350, 5200, 9) * r.uniform(.92, 1.08, 9)]      # small unevenness: every instrument has its own
    return answer(2048, d, [(f * r.uniform(.98, 1.02), q, g) for f, q, g in peaks] + (few if name != "open" else []), lo, hi)


# ==================================================================== tones that last: one turn of the wave, for five strengths and two shades
def _clarinet(f0, h, b):
    f = h * f0
    low = np.clip((np.log2(450 / f0)) * 1.5, 0, 1)             # 1 in the low register, 0 over the break
    inside = np.where(h % 2, 1., db(-(13 + 13 * low) * np.exp(-(f / (1500 + 900 * (1 - low))) ** 2))) / h * (.33 + .63 * b) ** ((h - 1) * (.55 + .15 * (1 - low)))
    return inside * (f / 1500) / np.sqrt(1 + (f / 1500) ** 2) / (1 + (f / 3300) ** 2)


def _flute(f0, h, b):
    up = np.clip(np.log2(f0 / 262) / 2, 0, 1)
    a = np.array([0., -4 - 11 * up + 5 * b, -9 - 19 * up + 7 * b, -15 - 20 * up + 9 * b, -21 - 23 * up + 11 * b])
    return db(np.where(h <= 5, a[np.minimum(h, 5) - 1], a[4] - (h - 5) * (8 - 3 * b))) * np.where(h == 1, 1, .4 + .9 * b)


def _reed(top, more):
    return lambda f0, h, b: np.exp(-h * f0 / (top + more * b))


def _brass(cut, soft_, loud_):
    """Under the cut-off of the bell the overtones grow, over it they fall: steeply when soft, hardly when loud."""
    def give(f0, h, b):
        o = np.log2(h * f0 / cut)
        return db(np.where(o < 0, 3. * o, -(soft_ + (loud_ - soft_) * min(b, 1.1)) * o)) * np.exp(-h * f0 / 9000)
    return give


def _bow(f0, h, b):
    return np.exp(-(h * f0) / (1500 + 4300 * b)) / h


# source, bell, attack (soft, loud), release, vibrato (turns a second, cents, seconds before it, loudness), breath (dB, from Hz, to Hz), roughness, glide between tied notes, dip there
SORT = dict(
    clarinet=dict(src=_clarinet, bell="clarinet", att=(.050, .022), rel=.030, vib=(5.3, 7, .35, .02), air=(-41, 600, 7000), rough=.022, glide=.013, dip=.28, phase="odd"),
    flute=dict(src=_flute, bell="flute", att=(.075, .038), rel=.035, vib=(5.0, 11, .18, .20), air=(-27, 900, 9000), rough=.05, glide=.014, dip=.22, phase="any"),
    piccolo=dict(src=_flute, bell="flute", att=(.045, .022), rel=.028, vib=(5.8, 10, .2, .14), air=(-29, 1800, 11000), rough=.04, glide=.012, dip=.22, phase="any"),
    oboe=dict(src=_reed(1500, 2600), bell="oboe", att=(.050, .025), rel=.030, vib=(5.4, 11, .2, .10), air=(-40, 1500, 8000), rough=.02, glide=.012, dip=.22, phase="pulse"),
    bassoon=dict(src=_reed(850, 1300), bell="bassoon", att=(.045, .018), rel=.035, vib=(5.0, 8, .25, .08), air=(-37, 300, 4000), rough=.03, glide=.014, dip=.25, phase="pulse"),
    trumpet=dict(src=_brass(1250, 25, 7), bell="trumpet", att=(.050, .022), rel=.035, vib=(5.9, 13, .25, .05), air=(-40, 1000, 8000), rough=.022, glide=.020, dip=.32, phase="pulse", blip=30),
    trombone=dict(src=_brass(720, 25, 7), bell="trombone", att=(.060, .028), rel=.045, vib=(5.3, 11, .3, .05), air=(-40, 400, 5000), rough=.028, glide=.045, dip=.25, phase="pulse", blip=32),
    horn=dict(src=_brass(520, 29, 11.5), bell="horn", att=(.075, .038), rel=.060, vib=(5.0, 4, .4, .02), air=(-40, 300, 3500), rough=.028, glide=.028, dip=.25, phase="pulse", blip=30),
    tuba=dict(src=_brass(290, 17, 7.5), bell="tuba", att=(.080, .040), rel=.060, vib=(4.8, 5, .4, .03), air=(-34, 150, 1800), rough=.05, glide=.030, dip=.3, phase="pulse", blip=35),
    violin=dict(src=_bow, box="violin", att=(.120, .034), rel=.085, vib=(6.0, 21, .10, .05), air=(-33, 1300, 9000), rough=.045, glide=.030, dip=.08, phase="saw"),
    viola=dict(src=_bow, box="viola", att=(.130, .038), rel=.095, vib=(5.7, 19, .12, .05), air=(-33, 1000, 8000), rough=.045, glide=.034, dip=.08, phase="saw"),
    cello=dict(src=_bow, box="cello", att=(.130, .042), rel=.12, vib=(5.4, 18, .14, .05), air=(-34, 700, 6000), rough=.045, glide=.040, dip=.08, phase="saw"),
    bass=dict(src=_bow, box="bass", att=(.150, .050), rel=.16, vib=(4.9, 10, .2, .04), air=(-34, 400, 4000), rough=.05, glide=.045, dip=.08, phase="saw"))
LEVELS, TURN = 5, 8192


@lru_cache(400)
def tables(name, p):
    """One turn of the wave of an instrument near the pitch p: two shades x five strengths, each equally strong."""
    s, f0 = SORT[name], float(hz(p))
    h = np.arange(1, max(2, min(90, int(15000 / f0))) + 1)
    r = chance("shade", name, p)
    x = np.arange(TURN) / TURN
    ph = dict(odd=np.where(h % 2, 0., np.pi / 2), any=r.uniform(0, TAU, len(h)), pulse=np.full(len(h), np.pi / 2), saw=np.zeros(len(h)))[s["phase"]]
    ph = ph + r.normal(0, .25, len(h)) * (h > 1)
    waves = np.sin(TAU * np.outer(h, x) + ph[:, None])
    out = np.zeros((2, LEVELS, TURN + 1), F)
    for shade in (0, 1):
        own = db(r.normal(0, 2.2, len(h)) * np.where(h == 1, .3, 1))
        for i in range(LEVELS):
            a = s["src"](f0, h, i / (LEVELS - 1.) * 1.15) * own
            y = a @ waves
            out[shade, i, :-1] = y / np.sqrt(np.sum(a ** 2) / 2)
    out[:, :, -1] = out[:, :, 0]
    return out


@lru_cache(40)
def air(name):
    """Twenty seconds of the breath or the bow hair of an instrument."""
    _, lo, hi = SORT[name]["air"]
    r = chance("air", name)
    n = 20 * RATE
    f = np.fft.rfftfreq(n, 1 / RATE)
    s = 1j * f
    H = (s / lo) / (1 + s / lo) / (1 + 1.4 * s / hi + (s / hi) ** 2)
    y = np.fft.irfft(np.fft.rfft(r.standard_normal(n)) * H, n)
    return (y / y.std()).astype(F)


ease = lambda x: (lambda u: u * u * (3 - 2 * u))(np.clip(x, 0, 1))


def breath(name, g, r, tune=0., warm=1., still=1., solo=True):
    """One breath, or one bow: tied notes. -> (second of its beginning, sound, how far the plunger is open). tune: cents beside the pitch. warm: how much vibrato."""
    s = SORT[name]
    strings = "box" in s
    first, last = g[0], g[-1]
    short = "s" in last.fl
    rel = s["rel"] * (.75 if short else 1.)
    i0 = max(0, int((first.on - .003) * CR)) * STEP
    t0 = i0 / RATE
    m = int((last.off + rel * 7 - t0) * CR) + 3
    tc = t0 + np.arange(m) / CR
    # ---- pitch
    p = np.full(m, float(first.p))
    for a, b in zip(g, g[1:]):
        far = abs(b.p - a.p)
        d = (min(.16, .35 * (a.off - a.on)) if "/" in b.fl else s["glide"] * (1 + .06 * far))
        p += (b.p - a.p) * ease((tc - (b.on - d * (.8 if "/" in b.fl else .5))) / d)
    if "/" in first.fl:                                        # out of nothing into the note
        p -= 3.2 * (1 - ease((tc - first.on) / .13))
    if "u" in first.fl:
        p -= 1.1 * (1 - ease((tc - first.on) / .09))
    p -= (s.get("blip", 12 if strings else 9) / 100) * np.exp(-np.clip(tc - first.on, 0, 9) / (.022 if strings else .013)) * r.uniform(.5, 1.4)
    vibrato = np.zeros(m)
    loud, bright = np.zeros(m), np.zeros(m)
    rate, cents, wait, _ = s["vib"]
    rate *= r.uniform(.93, 1.07)
    ks = np.array([q.k for q in g])
    for i, q in enumerate(g):
        end = g[i + 1].on if i + 1 < len(g) else q.off + rel * 7
        here = ease((tc - q.on) / .03 + (1 if i == 0 else .5)) * (1 - ease((tc - end) / .03 + .5) if i + 1 < len(g) else 1.)
        loud += q.k * here
        long = q.off - q.on
        if "v" not in q.fl and "t" not in q.fl and long > .16:
            vibrato += here * cents * warm * ease((tc - q.on - wait * min(1, long / .5)) / (.25 if strings else .35)) * (1.15 if long > 1 else 1) * r.uniform(.8, 1.2)
        if "t" in q.fl:                                        # a trill gets a little faster
            u = np.clip(tc - q.on, 0, long)
            ph = 6.6 * r.uniform(.94, 1.06) * u + 1.1 * u ** 2 / max(long, .5)
            p += (2 if "n" in q.fl else 1) * here * ease((np.sin(TAU * ph - np.pi / 2) * 2.4 + 1) / 2) * (tc >= q.on) * (tc < q.off)
        if "\\" in q.fl:
            d = min(.28, .6 * long)
            p -= (7 if not strings else 5) * np.clip((tc - (q.off - d)) / (d + rel * 2), 0, 1.2) ** 1.8
        if "b" in q.fl:                                        # it sags, as if the air went out
            p -= 1.9 * ease((tc - q.on - .25 * long) / (.75 * long)) + .35 * np.sin(TAU * 4.1 * (tc - q.on)) * ease((tc - q.on - .2 * long) / long)
    turn = np.cumsum(rate * (1 + .07 * curve(r, m, 1.6))) / CR + r.random()
    vib = np.sin(TAU * turn)
    p += (vibrato * vib + tune + still * (4. * curve(r, m, .8) + 2.2 * curve(r, m, 5) + 1.2 * curve(r, m, 28))) / 100
    # ---- strength
    k0 = first.k
    att = s["att"][0] + (s["att"][1] - s["att"][0]) * np.clip((k0 - .2) / .6, 0, 1)
    if short or ">" in first.fl or first.off - first.on < .12:
        att = min(att, s["att"][1] * (.55 if strings else .8))
    a = ease((tc - first.on) / att) ** (.8 if strings else 1.)
    if ">" in first.fl:
        a *= 1 + .35 * np.exp(-((tc - first.on - att) / .045) ** 2) + .12 * np.exp(-np.clip(tc - first.on, 0, 9) / .15)
    if short and strings:                                      # the bow leaves the string, the string rings on
        a *= np.exp(-np.clip(tc - first.on - att, 0, 9) / .085)
    for q0, q in zip(g, g[1:]):
        if abs(q.p - q0.p) > .5:                               # a tone that only grows is not begun again
            a *= 1 - s["dip"] * np.exp(-((tc - q.on) / .009) ** 2) * r.uniform(.6, 1.3)
        if ">" in q.fl:
            a *= 1 + .3 * np.exp(-np.clip(tc - q.on, 0, 9) / .07) * (tc > q.on)
    body = first.off - first.on if len(g) == 1 else last.off - first.on
    if body > .35 and not short:                               # nobody holds a tone like an organ: it opens and closes
        x = np.clip((tc - first.on) / body, 0, 1)
        a *= .86 + .17 * np.sin(np.pi * x ** r.uniform(.6, 1.1)) + .035 * curve(r, m, 2.5)
    a *= np.exp(-np.clip(tc - last.off, 0, 9) / rel)
    a *= 1 + s["vib"][3] * vibrato / cents * np.sin(TAU * turn - .7)
    for q in g:
        if "*" in q.fl:                                        # tremolo: every player at a speed of their own
            on = ease((tc - q.on) / .03 + 1) * (1 - ease((tc - q.off) / .04))
            sp = r.uniform(11.5, 14.5)
            a *= 1 - on * .55 * np.abs(np.sin(np.pi * (sp * tc + .3 * curve(r, m, 3)))) ** 3 * r.uniform(.8, 1.2)
        if "f" in q.fl:
            on = ease((tc - q.on) / .03 + 1) * (1 - ease((tc - q.off) / .04))
            a *= 1 - on * .62 * (.5 + .5 * np.sin(TAU * 24 * tc + .8 * curve(r, m, 7)))
    bright = np.clip(loud * np.minimum(1, a) ** .55 + (.10 * np.exp(-np.clip(tc - first.on - att, 0, 9) / .06) if ">" in first.fl else 0), 0, 1.15)
    lag = .010 if not strings else .006                        # the bright part comes a little later
    x = np.exp(-1 / (lag * CR))
    bright = lfilter([1 - x], [1, -x], bright)
    a = a * level(loud)
    # ---- to samples: straight lines between the milliseconds
    n = (m - 1) * STEP
    ph = np.cumsum(_up(hz(p) / RATE), dtype=np.float64)
    ph += r.random()
    ph -= np.floor(ph)
    xi = (ph * TURN).astype(np.int32)
    lv = _up(np.clip(bright / 1.15, 0, .9999) * (LEVELS - 1))
    li = lv.astype(np.int32)
    lf = lv - li
    y = np.zeros(n, F)
    W1 = TURN + 1
    shade = _up(np.clip(.5 + .6 * curve(r, m, 2.2), 0, 1)) if solo else None
    for i, q in enumerate(g):
        lo = 0 if i == 0 else max(0, int((q.on - .008 - t0) * RATE))
        hi = n if i + 1 == len(g) else min(n, int((g[i + 1].on + .008 - t0) * RATE))
        if hi <= lo:
            continue
        T = tables(name, int(round(q.p))).reshape(-1)
        j = li[lo:hi] * W1 + xi[lo:hi]
        f2 = lf[lo:hi]
        if solo:
            e = shade[lo:hi]
            v = (T[j] * (1 - f2) + T[j + W1] * f2) * (1 - e)
            j += LEVELS * W1
            v += (T[j] * (1 - f2) + T[j + W1] * f2) * e
        else:
            v = T[j]
            v += (T[j + W1] - v) * f2
        c = int(.016 * RATE)
        if i:
            u = min(c, hi - lo)
            v[:u] *= np.linspace(0, 1, c, dtype=F)[:u]
        if i + 1 < len(g):
            u = min(c, hi - lo)
            v[len(v) - u:] *= np.linspace(1, 0, c, dtype=F)[c - u:]
        y[lo:hi] += v
    # ---- breath, hair, roughness
    rough = s["rough"]
    y *= _up(a * (1 + rough * curve(r, m, 60) + rough * .7 * curve(r, m, 170)))
    z = air(name)
    at = int(r.integers(0, len(z) - n)) if len(z) > n else 0
    begin = np.exp(-np.clip(tc - first.on, 0, 9) / (.030 if strings else .016)) * (tc >= first.on - .002)
    e = db(s["air"][0]) * (1 + (5. if strings else 4.) * begin * (.5 + first.k)) * ease((tc - first.on) / .008) * np.exp(-np.clip(tc - last.off, 0, 9) / (rel * .6)) * level(.35 + .55 * loud)
    hiss = z[at:at + n] * _up(e)[:len(z)]
    if strings or s["phase"] == "pulse":                       # the hair or the lips hiss in each turn of the string, not between
        hiss *= PULS[(ph[:len(hiss)] * 256).astype(np.int32)]
    y[:len(hiss)] += hiss
    # ---- plunger
    wah = None
    if any("w" in q.fl or "W" in q.fl for q in g):
        w = np.zeros(m)
        for q in g:
            long = q.off - q.on
            u = tc - q.on
            if "W" in q.fl:
                w = np.where((u >= 0) & (u < long), .5 - .5 * np.cos(TAU * 4.6 * u), w)
            elif "w" in q.fl:
                w = np.where((u >= 0) & (u < long + .1), ease(u / min(.16, .5 * long)) * (1 - .9 * ease((u - .55 * long) / (.4 * long))), w)
        wah = _up(w)
    return i0, y, wah


STEP = RATE // CR
_ramp = (np.arange(STEP, dtype=F) / STEP)[None, :]
PULS = (.35 + .65 * np.maximum(0, np.cos(TAU * np.arange(257) / 256))).astype(F)


def _up(v):
    v = np.asarray(v, F)
    return (v[:-1, None] + (v[1:] - v[:-1])[:, None] * _ramp).reshape(-1)


def _groups(notes):
    out = []
    for q in sorted(notes, key=lambda q: q.on):
        if out and "~" in out[-1][-1].fl and q.on - out[-1][-1].off < .06:
            out[-1].append(q)
        else:
            out.append([q])
    return out


def raw(name, notes, sec, seed=0, mute=None, tune=0., warm=1., still=1., solo=True):
    """A line before it leaves the instrument: [(sound, the answer of the instrument)]."""
    s = SORT[name]
    n = size(sec)
    out, open_ = np.zeros(n, F), np.zeros(n, F)                # open_: how far the hand is off the bell, also when not a single note is left
    for i, g in enumerate(_groups(notes)):
        r = chance("breath", name, seed, i, round(g[0].on, 2))
        i0, y, wah = breath(name, g, r, tune, warm, still, solo)
        if i0 >= n:
            continue
        y = y[:n - i0]
        out[i0:i0 + len(y)] += y
        if mute == "plunger" and wah is not None:
            open_[i0:i0 + len(y)] = np.maximum(open_[i0:i0 + len(y)], wah[:len(y)])
    if "box" in s:
        ir = box(s["box"], seed)
        return [(out, np.convolve(ir, bell("sordino"))[:len(ir)] if mute == "sordino" else ir)]
    ir = bell(s["bell"], seed)
    if mute == "plunger":
        return [(out * (1 - open_), np.convolve(ir, bell("shut")) * 2.2), (out * open_, np.convolve(ir, bell("wide")))]
    return [(out, np.convolve(ir, bell(mute)) if mute else ir)]


def sing(name, notes, sec, seed=0, **how):
    """One player plays a line, without a room. mute: a name of BELL that is put into or before the bell, or "plunger": it follows the letters w and W."""
    return sum(_through(y, ir) for y, ir in raw(name, notes, sec, seed, **how))


def _through(y, ir):
    return oaconvolve(y, ir.astype(F))[:len(y)].astype(F)


# ==================================================================== what is struck and what is plucked: its modes
def modes(sec, f, t60, a, ph=0.):
    """Many dying tones at once. t60: seconds until each is 60 dB weaker."""
    n, B = size(sec), 512
    f, t60, a, ph = np.broadcast_arrays(np.atleast_1d(np.asarray(f, float)), t60, a, ph)
    ok = (f > 15) & (f < 20000)
    f, t60, a, ph = f[ok], t60[ok], a[ok], ph[ok]
    w = (2j * np.pi * f - 6.9078 / t60) / RATE
    E = np.exp(np.outer(w, np.arange(B))).astype(np.complex64)
    k = np.arange(-(-n // B))
    C = (np.exp(np.outer(k * B, w)) * (a * np.exp(1j * ph))).astype(np.complex64)
    return (C @ E).imag.reshape(-1)[:n]


def soft(y, a=.0004, b=.02):
    y = np.array(y, F)
    u, v = min(len(y), size(a)), min(len(y), size(b))
    y[:u] *= np.sin(np.linspace(0, np.pi / 2, u, dtype=F)) ** 2
    y[len(y) - v:] *= np.cos(np.linspace(0, np.pi / 2, v, dtype=F)) ** 2
    return y


def contact(f, ms):
    """What a mallet that stays on the bar for so many milliseconds can excite: a push shaped like half a sine."""
    x = 2 * np.atleast_1d(np.asarray(f, float)) * ms / 1000
    y = np.where(np.abs(x - 1) < 1e-3, np.pi / 4, np.cos(np.pi * x / 2) / np.where(np.abs(x - 1) < 1e-3, 1, 1 - x * x))
    return np.maximum(np.abs(y), .22 / (1 + x * x))


def burst(r, sec, lo, hi, fall):
    """The click or the brush of a contact."""
    n = size(sec)
    f = np.fft.rfftfreq(n * 2, 1 / RATE)
    s = 1j * f
    H = (s / lo) ** 2 / (1 + 1.4 * s / lo + (s / lo) ** 2) / (1 + 1.4 * s / hi + (s / hi) ** 2)
    y = np.fft.irfft(np.fft.rfft(r.standard_normal(n), n * 2) * H)[:n] * np.exp(-np.arange(n) / RATE / fall)
    return y / (np.abs(y).max() + 1e-9)


BARS = dict(                                                   # modes, their strength, how long they ring (t60 of the lowest at middle C), the mallet (ms soft, ms hard), its click
    xylophone=((1, 3.02, 5.65, 8.5, 11.6), (1., .20, .85, .26, .30), 1.5, .75, (.30, .16), .22),
    marimba=((1, 4.0, 10.2, 16.), (1., .14, .40, .03), 1.6, .8, (1.6, .5), .10),
    glock=((1, 2.76, 5.40, 8.93), (1., .5, .28, .14), 6.5, .55, (.22, .09), .16),
    celesta=((1, 2.76, 5.40), (1., .085, .03), 2.9, .55, (1.5, .75), .05),
    vibes=((1, 3.99, 9.9), (1., .34, .10), 6.5, .55, (1.2, .45), .06),
    toy=((1, 2.71, 5.15, 8.4), (1., .55, .42, .25), 1.5, .5, (.4, .18), .4))


@lru_cache(500)
def bar(name, p, k, number=0):
    """A bar of rosewood or steel with its mallet."""
    f0 = float(hz(p))
    ratio, amp, long, fall, (soft_, hard), click_ = BARS[name]
    r = chance(name, p, k, number)
    ratio, amp = np.array(ratio), np.array(amp)
    f = f0 * ratio * np.r_[1, 1 + r.normal(0, .003, len(ratio) - 1)]
    t60 = long * (262 / f0) ** fall / np.array([1, 3.6, 7, 11, 15])[:len(f)]
    if name in ("glock", "vibes", "celesta"):
        t60 = long * (262 / f0) ** fall / np.array([1, 2.4, 5, 8])[:len(f)]
    ms = soft_ + (hard - soft_) * k
    a = amp * contact(f, ms) / contact(f0, ms) * r.uniform(.85, 1.15, len(f))
    sec = min(5., float(t60[0]) * 1.05 + .05)
    y = modes(sec, np.r_[f, f[0] * (1 + r.uniform(.0004, .0011))], np.r_[t60, t60[0] * .8], np.r_[a, .22 * a[0]], np.r_[np.zeros(len(f)), r.uniform(0, 1)])
    t = np.arange(len(y)) / RATE
    if name in ("xylophone", "marimba"):                       # the tube under the bar speaks a little later
        y = y * (.72 + .28 * (1 - np.exp(-t / .007)))
    if name == "vibes":                                        # the fans turn
        y = y * (1 - .30 * (.5 + .5 * np.sin(TAU * 5.4 * t + r.uniform(0, 6))) * np.clip(t / .05, 0, 1))
    peak = np.abs(y).max() + 1e-9
    knock_ = burst(r, .04, *dict(xylophone=(900, 7000), marimba=(300, 2200), glock=(3000, 12000), celesta=(250, 1800), vibes=(400, 3000), toy=(1500, 9000))[name], .0035 if name == "xylophone" else .006)
    y[:len(knock_)] += click_ * (.6 + .7 * k) * peak * knock_
    if name == "xylophone":
        y[:size(.1)] += .10 * peak * modes(.1, [610, 940, 1480], .035, [1, .7, .5])[:size(.1)]                 # the frame
    if name == "celesta":
        y[:size(.09)] += .035 * peak * modes(.09, [180, 310, 520], .05, [1, .8, .6])[:size(.09)]
    return soft(y / peak * level(k), .0002, .08)


PLUCK = dict(                                                  # B (stiffness), pluck point, finger (overtones it lets through at mf), t60 of the lowest tone at its reference Hz, body
    violin=(6e-5, .16, 15, .60, 300, "violin"), viola=(6e-5, .16, 14, .85, 200, "viola"), cello=(5e-5, .17, 13, 1.5, 100, "cello"), bass=(5e-5, .19, 12, 5.0, 55, "bass"),
    harp=(4e-5, .29, 9, 2.9, 262, None), guitar=(5e-5, .14, 18, 1.1, 196, None))


@lru_cache(700)
def pluck(name, p, k, number=0, long=9.):
    """A plucked string: finger, string in two planes, body. long: seconds until a hand damps it."""
    B, at, fing, t0, ref, body = PLUCK[name]
    f0, r = float(hz(p)), chance("pluck", name, p, number)
    h = np.arange(1, min(60, int(9000 / f0)) + 1)
    f = h * f0 * np.sqrt((1 + B * h * h) / (1 + B))
    first = t0 * (ref / f0) ** .62
    t60 = np.maximum(.03, first / (1 + (.10 if name == "harp" else .30) * (h - 1) + (f / 2600) ** 1.4))
    at = at * r.uniform(.9, 1.12)
    a = np.abs(np.sin(np.pi * h * at)) / h * np.exp(-(h / (fing * (.55 + .8 * k) * (r.uniform(.9, 1.1)))) ** 1.6)
    if name == "harp":
        a = np.abs(np.sin(np.pi * h * at)) / h ** 1.25 * np.exp(-(h / (fing * (.5 + .9 * k))) ** 1.3)
    sec = min(first * 1.05 + .05, long + .25, 6.)
    n = size(sec)
    t = np.arange(n) / RATE
    y = modes(sec, np.r_[f, f * 1.0009], np.r_[t60 * .62, t60 * 1.25], np.r_[a, .34 * a], np.pi / 2)
    if name in ("bass", "guitar", "cello"):                    # pulled sharp at first
        d = .16 if name == "bass" else .10
        bent = np.interp(t + d / 12 * .06 * .055 * (1 - np.exp(-t / .055)) * k * 6, t, y)
        y = bent.astype(F)
    y = y * (1 - np.exp(-t / (.0011 if name != "bass" else .0022)))
    peak = np.abs(y).max() + 1e-9
    nail = burst(r, .05, *dict(violin=(700, 5000), viola=(600, 4500), cello=(400, 3500), bass=(250, 2600), harp=(500, 3500), guitar=(900, 6000))[name], .005)
    y[:len(nail)] += (.10 + .10 * k) * peak * nail
    if long < sec:
        y *= np.exp(-np.clip(t - long, 0, 9) / .045)
    if body:
        y = _through(y, box(body, number % 7))
    elif name == "harp":
        y = _through(y, answer(2048, .75, [(190, 5, .35), (310, 6, .3), (620, 5, .25), (1400, 4, .2)], 70, 7000))
    else:
        y = _through(y, answer(2048, .5, [(110, 9, .6), (205, 12, .8), (410, 14, .5), (900, 8, .4), (2300, 5, .4)], 80, 7000))
    return soft(y / (np.abs(y).max() + 1e-9) * level(k), .0003, .06)


def kettle(p, k, sec=1.7, number=0, slide=0.):
    """A kettle drum. slide: half tones that the pedal moves while it rings."""
    f0, r = float(hz(p)), chance("kettle", p, number)
    ratio, a = np.array([.85, 1, 1.504, 1.985, 2.44, 2.90, 3.38, 3.9]), np.array([.35, 1., .8, .48, .30, .2, .12, .08])
    t60 = np.array([.24, 1.6, 1.25, 1.0, .8, .65, .5, .4]) * (110 / f0) ** .35
    a = a * np.exp(-(ratio - 1) * (1.0 - .8 * k)) * r.uniform(.8, 1.2, 8)
    n = size(sec + .2)
    t = np.arange(n) / RATE
    y = modes(sec + .2, f0 * ratio * (1 + r.normal(0, .002, 8)), t60, a, 0)
    if slide:
        warp = np.cumsum(2 ** (slide * ease((t - .08) / max(.1, sec - .2)) / 12)) / RATE
        y = np.interp(warp, t, y, right=0)
    felt = burst(r, .12, 60, 420 + 900 * k, .020)
    y = y / (np.abs(y).max() + 1e-9)
    y[:len(felt)] += (.35 + .3 * k) * felt
    return soft(y * level(k), .0015, .15)


# ==================================================================== drums and small things
@lru_cache(300)
def drum(name, k=.6, number=0):
    """One stroke. The same name with another number is another stroke."""
    r = chance("drum", name, number)
    u = lambda a, b: float(r.uniform(a, b))
    T = lambda s: np.arange(size(s)) / RATE

    def lay(*parts):
        n = max(int(a * RATE) + len(y) for a, y in parts)
        out = np.zeros(n, F)
        for a, y in parts:
            i = int(a * RATE)
            out[i:i + len(y)] += y
        return out
    metal = lambda sec, n, lo, hi, long, up, tilt: _metal(r, sec, n, lo, hi, long, up, tilt)
    if name == "kick":                                         # a bass drum of the theatre: large, soft beater
        y = lay((0, modes(.7, np.array([58, 97, 139, 188, 240]) * u(.98, 1.02), [.55, .32, .22, .16, .12], [1, .55, .4, .25, .15])), (0, .55 * burst(r, .08, 70, 700 + 1500 * k, .012)))
    elif name == "snare":
        head = modes(.3, np.array([186, 331, 419, 528, 640]) * u(.985, 1.015), [.13, .09, .08, .06, .05], [1, .7, .5, .4, .3])
        wires = burst(r, .32, 1300, 9500, .050 + .03 * k)
        y = lay((0, .6 * head), (.0012, .85 * wires), (0, .5 * burst(r, .03, 600, 7000, .0025)))
    elif name == "rim":
        y = lay((0, modes(.12, np.array([820, 1710, 2450, 3300]) * u(.97, 1.03), [.05, .035, .03, .02], [1, .8, .6, .4])), (0, .5 * burst(r, .03, 1500, 8000, .002)))
    elif name == "tap":                                        # a brush: many wires, not all at once
        many = [(abs(r.normal(0, .0035)), u(.2, 1) * burst(r, .09, 1500, 9000, .012)) for _ in range(9)]
        y = lay(*many, (0, .35 * modes(.12, [190, 335, 430], .06, [1, .6, .4])))
    elif name == "swish":                                      # a brush that is drawn in a half circle
        d = .34 + .05 * number % 3 * .02
        t = T(d)
        n = len(t)
        f = np.fft.rfftfreq(n, 1 / RATE)
        x = np.fft.rfft(r.standard_normal(n))
        a_ = np.fft.irfft(x * np.exp(-(np.log2(np.maximum(f, 1) / 3000) / .9) ** 2), n)
        b_ = np.fft.irfft(x * np.exp(-(np.log2(np.maximum(f, 1) / 6000) / .7) ** 2), n)
        w = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 1.4
        y = (a_ / np.std(a_) * (1 - .5 * w) + b_ / np.std(b_) * .8 * w) * w * (1 + .25 * np.interp(t, np.linspace(0, d, 40), r.standard_normal(40)))
    elif name == "hat":
        y = metal(.09, 160, 2500, 15000, .05, .0005, .4) + .5 * burst(r, .09, 5000, 14000, .012)
    elif name == "hat-foot":
        y = lay((0, metal(.16, 160, 1800, 13000, .10, .004, .2)), (0, .3 * burst(r, .05, 400, 3000, .006)))
    elif name in ("crash", "splash", "choke", "ride", "gong"):
        sec, many, lo, hi, long, up, tilt = dict(crash=(3.2, 700, 260, 15500, 2.6, .020, .15), splash=(1.3, 420, 420, 16000, .95, .010, .25), choke=(.42, 700, 260, 15500, 2.6, .012, .15), ride=(1.6, 380, 300, 14000, 1.6, .003, .1), gong=(4.8, 520, 62, 6000, 5.5, .16, -.5))[name]
        y = metal(sec, many, lo, hi, long, up, tilt)
        y = y / np.abs(y).max()
        if name == "choke":
            y = y * np.exp(-np.clip(T(sec)[:len(y)] - .13, 0, 9) / .035)
        if name == "ride":
            y = .5 * y + lay((0, modes(1.2, np.array([3150, 4720, 6210, 7800]) * u(.97, 1.03), .5, [1, .7, .5, .3])), (0, np.zeros(len(y))))[:len(y)] * .3
        if name == "gong":
            y = lay((0, y), (0, .6 * modes(3., [64, 97, 131], [3., 2.4, 2.], [1, .6, .4])))
        if name != "gong":
            y[:size(.02)] += .5 * burst(r, .02, 1500, 9000, .003)
    elif name == "block":                                      # wood block
        f = u(.985, 1.015) * 880
        y = lay((0, modes(.16, [f, f * 1.51, f * 2.46, f * 3.6], [.13, .085, .05, .03], [1, .55, .35, .2])), (0, .3 * burst(r, .02, 1200, 6000, .0018)))
    elif name.startswith("temple"):                            # five temple blocks, temple1 is the lowest
        f = 330 * 2 ** ((0, 3, 5, 8, 12)[int(name[6:] or 3) - 1] / 12) * u(.99, 1.01)
        y = lay((0, modes(.2, [f, f * 2.32, f * 3.9], [.10, .04, .02], [1, .28, .12])), (0, .18 * burst(r, .02, 500, 3000, .003)))
    elif name == "triangle":
        y = modes(1.8, np.array([1610, 3790, 5280, 6420, 8110, 9760, 12100]) * u(.995, 1.005), [2.2, 2., 1.7, 1.4, 1.1, .9, .6], [.25, .8, 1., .7, .6, .5, .3], r.uniform(0, 6, 7))
    elif name == "tick":                                       # the escapement of a clock
        f = 1950 * (1 if number % 2 == 0 else .84)
        y = lay((0, modes(.08, [f, f * 1.63, f * 2.41, 640], [.022, .018, .014, .03], [1, .7, .5, .5])), (0, .5 * burst(r, .02, 2000, 9000, .0012)), (.011, .25 * burst(r, .02, 2500, 9000, .001)))
    elif name == "ratchet":
        gap = .013
        y = lay(*[(i * gap + abs(r.normal(0, .0007)), u(.7, 1) * modes(.05, np.array([1100, 1760, 2900, 4100]) * u(.98, 1.02), .025, [1, .9, .7, .5])) for i in range(max(3, int(.36 / gap)))])
    elif name == "whip":                                       # slapstick: two boards
        y = lay((0, burst(r, .14, 500, 8000, .012)), (0, .7 * modes(.12, [610, 1130, 1890, 2700], .04, [1, .8, .6, .4])), (.004, .5 * burst(r, .1, 700, 9000, .008)))
    elif name == "lid":                                        # a hub cap that serves as a cymbal
        f = np.array([318, 487, 742, 1021, 1390, 1804, 2310, 2950, 3720]) * u(.99, 1.01)
        y = lay((0, modes(.7, f, np.linspace(.5, .16, 9), r.uniform(.4, 1, 9), r.uniform(0, 6, 9))), (0, .5 * burst(r, .03, 1200, 8000, .003)), (.045, .18 * modes(.4, f * 1.004, .22, r.uniform(.3, 1, 9))))
    elif name == "pot":                                        # a tin pot
        f = np.array([410, 905, 1330, 2120, 2990]) * u(.98, 1.02)
        y = lay((0, modes(.25, f, [.11, .10, .08, .06, .05], [1, .8, .7, .5, .3])), (0, .4 * burst(r, .03, 900, 6000, .003)))
    elif name == "roll":                                       # one bounce of a snare roll
        y = lay(*[(j * .021 + abs(r.normal(0, .001)), .8 ** j * u(.8, 1) * burst(r, .12, 1100, 9000, .022)) for j in range(3)], (0, .25 * modes(.12, [186, 331], .07, [1, .6])))
    elif name == "tom":
        y = lay((0, modes(.5, np.array([118, 188, 252, 330]) * u(.98, 1.02), [.34, .2, .14, .1], [1, .6, .35, .2])), (0, .4 * burst(r, .06, 150, 2600, .008)))
    else:
        raise KeyError(f"there is no drum {name!r}")
    y = np.asarray(y, float)
    return soft(y / (np.abs(y).max() + 1e-9) * level(k), .0002, .02)


def _metal(r, sec, many, lo, hi, long, up, tilt):
    """A sheet of bronze: hundreds of tones that belong to nothing, the high ones later and shorter."""
    f = np.sort(r.uniform(lo ** .8, hi ** .8, many)) ** 1.25
    t60 = long * (900 / (f + 500)) ** .55 * r.uniform(.6, 1.4, many)
    a = r.lognormal(0, .5, many) * (f / 3000) ** tilt * np.exp(-f / 9000)
    ph = r.uniform(0, TAU, many)
    late = up * (f / 5000) ** .7
    y = modes(sec, f, t60, a, ph)
    rise = np.maximum(1e-4, late * t60 / (late + t60))
    y = y - .92 * modes(sec, f, np.minimum(t60, 6.9 * rise), a, ph) if up > .002 else y
    return y


# ==================================================================== the room
WIDE, DEEP, HIGH = (-9.5, 9.5), (-4.5, 10.), (0., 7.)          # metres: a scoring stage, the microphone at (0, 0, 2.5)
SEAT = dict(                                                   # metres to the right, metres away
    violin1=(-3.4, 3.2), violin2=(-1.7, 4.1), viola=(1.4, 4.0), cello=(3.1, 3.3), bass=(4.4, 4.6), flute=(-.8, 5.0), piccolo=(-1.4, 5.1), oboe=(.6, 5.0), clarinet=(-.5, 3.6), bassoon=(1.2, 5.4), horn=(-3.2, 6.4),
    trumpet=(1.9, 6.6), trombone=(3.4, 6.8), tuba=(4.5, 6.2), harp=(-4.4, 4.2), celesta=(-2.9, 4.4), glock=(-2.4, 6.2), xylophone=(-1.6, 5.6), marimba=(-1.9, 5.6), vibes=(-2.4, 4.6), timpani=(-.4, 7.2), kit=(.6, 6.2), small=(-1.0, 6.6), guitar=(2.2, 3.4),
    solo=(0., 2.4), left=(-2.2, 3.), right=(2.2, 3.))


@lru_cache(300)
def early(x, y, z=1.1, wet=1.):
    """The direct sound of a chair and the first echoes from the six walls, for two ears: two short answers."""
    n = size(.095)
    parts = np.zeros((4, 2, n))
    mz = 2.5
    r0 = np.sqrt(x * x + y * y + (z - mz) ** 2)

    def images(v, lo, hi):
        L = hi - lo
        return [(v, 0), (2 * lo - v, 1), (2 * hi - v, 1), (v + 2 * L, 2), (v - 2 * L, 2)]
    for ix, ox in images(x, *WIDE):
        for iy, oy in images(y, *DEEP):
            for iz, oz in images(z, *HIGH):
                o = ox + oy + oz
                if o > 3:
                    continue
                d = np.sqrt(ix * ix + iy * iy + (iz - mz) ** 2)
                t = (d - r0) / 343.
                if t > .088:
                    continue
                side = ix / d
                g = (r0 / d) * (.72 ** o) * (wet * .72 if o else 1.) * (1 if iy > -1 else .8)
                p = .74 * side if o == 0 else .95 * side
                for ch, sign in ((0, -1), (1, 1)):
                    at = (t + .00004 * (1 + sign * -side)) * RATE
                    i = int(at)
                    u = at - i
                    k = g * np.sqrt(max(0., 1 + sign * p)) / 1.0
                    if i + 1 < n:
                        parts[o, ch, i] += k * (1 - u)
                        parts[o, ch, i + 1] += k * u
    f = np.fft.rfftfreq(2 * n, 1 / RATE)
    out = 0
    for o, dark in enumerate((16000, 6500, 4200, 2800)):
        out = out + np.fft.irfft(np.fft.rfft(parts[o], 2 * n) / (1 + 1.4 * 1j * f / dark - (f / dark) ** 2), 2 * n)[:, :n]
    return out * (3.6 / r0) ** .55


@lru_cache(8)
def hall(sec=1.35):
    """What is left after the first echoes: two ears, dark at its end."""
    n = size(sec * 1.25)
    t = np.arange(n) / RATE
    f = np.fft.rfftfreq(n, 1 / RATE)
    out = np.zeros((2, n))
    bands = [(0, 180, 1.15), (180, 700, 1.08), (700, 2000, .95), (2000, 4500, .72), (4500, 9000, .48), (9000, 20000, .28)]
    for ch in (0, 1):
        r = chance("hall", ch)
        X = np.fft.rfft(r.standard_normal(n))
        for lo, hi, k in bands:
            m = 1 / (1 + (lo / np.maximum(f, 1)) ** 8) / (1 + (f / hi) ** 8) if lo else 1 / (1 + (f / hi) ** 8)
            out[ch] += np.fft.irfft(X * np.sqrt(m), n) * np.exp(-6.91 * t / (sec * k))
    out *= (1 - np.exp(-t / .022)) ** 2                        # it gathers
    low = f < 220                                              # low sounds are the same for both ears
    Z = np.fft.rfft(out)
    mid = Z.mean(0)
    Z[:, low] = .35 * Z[:, low] + .65 * mid[low]
    Z *= (f / 90) ** 2 / (1 + (f / 90) ** 2)
    out = np.fft.irfft(Z, n)
    pre = size(.016)
    out = np.concatenate([np.zeros((2, pre)), out], 1)
    return out / np.sqrt((out ** 2).sum(1).mean())


HALL = dict(violin1=1., violin2=1.05, viola=1., cello=.8, bass=.35, horn=1.35, trumpet=.85, trombone=.8, tuba=.6, timpani=.8, kit=.5, small=.8, xylophone=.7, celesta=1., glock=1., harp=.95, clarinet=.75, flute=.95, piccolo=.95, oboe=.85, bassoon=.7, vibes=.9, solo=.6)


BLOCK = 1 << 14                                                # the room is calculated in pieces of a third of a second


class Stage:
    """Where all sounds come together. Tracks keep them apart: "tune" (melody and comments) and "bed" (what may lie under a voice)."""

    def __init__(self, sec, wet=1., long=1.35):
        self.n, self.wet, self.long = size(sec), wet, long
        self.track, self.send = {}, {}
        self.blocks = -(-self.n // BLOCK)

    def _of(self, track):
        if track not in self.track:
            self.track[track] = np.zeros((2, self.blocks + 1, BLOCK), F)
            self.send[track] = np.zeros((2, self.n), F)
        return self.track[track], self.send[track]

    def line(self, y, seat, gain=0., track="bed", shift=(0., 0.), wet=1., ir=None):
        """A whole line, laid on a chair. gain in dB. ir: the answer of the instrument itself."""
        dry, send = self._of(track)
        y = np.asarray(y[:self.n], F) * F(db(gain))
        x, d = SEAT[seat]
        x, d = x + shift[0], max(1.5, d + shift[1])
        e = early(round(x, 2), round(d, 2), wet=round(wet, 2))
        if ir is not None:
            e = np.stack([oaconvolve(c, ir) for c in e])
        e = e[:, :BLOCK].astype(F)
        H = sfft.rfft(e, 2 * BLOCK, axis=1)
        z = np.zeros(self.blocks * BLOCK, F)
        z[:len(y)] = y
        z = z.reshape(self.blocks, BLOCK)
        on = np.flatnonzero(np.abs(z).max(1) > 1e-7)
        if len(on):
            Z = sfft.rfft(z[on], 2 * BLOCK, axis=1)
            for ch in (0, 1):
                w = sfft.irfft(Z * H[ch], 2 * BLOCK, axis=1)
                dry[ch, on] += w[:, :BLOCK]
                dry[ch, on + 1] += w[:, BLOCK:]
        body = y if ir is None else _through(y, ir[:4096])
        k = HALL.get(seat, .8) * wet
        p = np.clip(x / 9, -.6, .6)
        for ch in (0, 1):
            send[ch, :len(y)] += body * F(np.sqrt(1 + (2 * ch - 1) * p) * k)

    def play(self, name, notes, gain=0., track="bed", players=1, seed=0, seat=None, wet=1., spread=1., **how):
        """A player, or several who play the same: each with an instrument and a chair, some milliseconds and cents beside the others."""
        seat = seat or name
        for i in range(players):
            r = chance("player", name, seat, seed, i)
            many = players > 1
            late, off = (r.normal(0, .005) * spread, r.normal(0, 4.) * spread) if many else (0., 0.)
            mine = []
            for q in notes:
                loose = (.011 - .007 * q.k) * spread if many else .0025
                on = q.on + late + r.normal(0, loose)
                if "~" in q.fl or (mine and "~" in mine[-1].fl):
                    on = q.on + late + r.normal(0, loose * .6)
                mine.append(N(max(0, on), max(on + .03, q.off + late + r.normal(0, loose)), q.p + (r.normal(0, .045) * spread if many else r.normal(0, .015)), float(np.clip(q.k + r.normal(0, .03), .03, 1.15)), q.fl))
            for j in range(len(mine) - 1):                     # tied notes stay tied
                if "~" in mine[j].fl:
                    mine[j] = mine[j]._replace(off=mine[j + 1].on)
            shift = (r.normal(0, .55), r.normal(0, .5)) if many else (0., 0.)
            for y, ir in raw(name, mine, self.n / RATE, (seed, i, seat), solo=players < 3, tune=how.get("tune", 0.) + off, **{k: v for k, v in how.items() if k != "tune"}):
                self.line(y, seat, gain + LEVEL.get(name, 0.) - (10 * np.log10(players) if many else 0), track, shift, wet, ir)

    def bus(self):
        return np.zeros(self.n, F)

    def room(self, track, amount=.19):
        """A track with its hall -> (samples, 2)."""
        if track not in self.track:
            return np.zeros((self.n, 2), F)
        out = np.zeros((self.n, 2), F)
        ir = hall(self.long).astype(F) * F(amount * self.wet)
        for ch in (0, 1):
            out[:, ch] = self.track[track][ch].reshape(-1)[:self.n] + oaconvolve(self.send[track][ch] * F(.75) + self.send[track][1 - ch] * F(.25), ir[ch])[:self.n]
        return out


def lay(bus, y, at):
    """A single sound into a line, at a second. What lies before its beginning or behind its end is cut."""
    i = int(round(at * RATE))
    if i < 0:
        y, i = y[-i:], 0
    if i < len(bus) and len(y):
        y = y[:len(bus) - i]
        bus[i:i + len(y)] += y


# ==================================================================== loudness: so many dB until a middle note at mf has -26 dB (LUFS, its loudest moment) on its chair
MIDDLE = dict(violin=71, viola=62, cello=52, bass=38, flute=76, piccolo=88, oboe=72, clarinet=64, bassoon=50, trumpet=67, trombone=56, horn=60, tuba=41)
STRUCK = dict(xylophone=84, marimba=62, glock=91, celesta=79, vibes=67, toy=84)
PLUCKED = dict(violin=69, viola=60, cello=50, bass=36, harp=64, guitar=57)
DRUMS = "kick snare rim tap swish hat hat-foot crash splash choke ride gong block temple1 temple3 temple5 triangle tick ratchet whip lid pot roll tom".split()
LEVEL = dict(**{'violin': -29.0, 'viola': -24.7, 'cello': -22.2, 'bass': -21.7, 'flute': -32.7, 'piccolo': -32.7, 'oboe': -29.4, 'clarinet': -32.1, 'bassoon': -24.0, 'trumpet': -33.1, 'trombone': -27.7, 'horn': -31.8, 'tuba': -27.9,
                'xylophone': -22.3, 'marimba': -21.7, 'glock': -23.2, 'celesta': -27.2, 'vibes': -25.1, 'toy': -16.9, 'pluck violin': -16.5, 'pluck viola': -15.5, 'pluck cello': -16.6, 'pluck bass': -15.1, 'pluck harp': -21.2, 'pluck guitar': -12.9, 'kettle': -18.8,
                'kick': -14.1, 'snare': -10.6, 'rim': -9.6, 'tap': -11.8, 'swish': -18.2, 'hat': -4.2, 'hat-foot': -8.5, 'crash': -19.0, 'splash': -17.2, 'choke': -18.7, 'ride': -17.1, 'gong': -16.8, 'block': -13.4, 'temple1': -14.2, 'temple3': -13.1, 'temple5': -9.1,
                'triangle': -18.1, 'tick': -3.9, 'ratchet': -14.9, 'whip': -9.5, 'lid': -14.2, 'pot': -11.6, 'roll': -15.0, 'tom': -12.2})


def tune():
    """Measures LEVEL anew, after an instrument was changed: orchestra.py tune"""
    from .waves import strong
    out = {}
    LEVEL.clear()

    def one(put, sec=1.6, long=.3):
        st = Stage(sec)
        put(st)
        return round(-26 - strong(st.room("bed"), long), 1)
    for name, p in MIDDLE.items():
        out[name] = one(lambda st: st.play(name, [N(.1, 1.1, p, .57)], seat=dict(violin="violin1").get(name)))

    def struck(y, seat):
        def put(st):
            b = st.bus()
            lay(b, y, .1)
            st.line(b, seat)
        return one(put, 1.6, .1)
    for name, p in STRUCK.items():
        out[name] = struck(bar(name, p, .57), dict(toy="small").get(name, name))
    for name, p in PLUCKED.items():
        out["pluck " + name] = struck(pluck(name, p, .57), dict(violin="violin1").get(name, name))
    out["kettle"] = struck(kettle(45, .57), "timpani")
    for name in DRUMS:
        out[name] = struck(drum(name, .57), "kit")
    return out


if __name__ == "__main__":
    import sys
    from pathlib import Path
    sys.path[0] = str(Path(__file__).resolve().parents[1])
    from night import orchestra
    if sys.argv[1:] != ["tune"]:
        sys.exit(__doc__)
    print("LEVEL = dict(**{" + ", ".join(f"{k!r}: {v}" for k, v in orchestra.tune().items()) + "})")
