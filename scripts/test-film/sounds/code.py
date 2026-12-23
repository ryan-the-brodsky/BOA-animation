"""The sounds of the film, made by code: numbers from -1 to 1. A recorded file with the same name (thud.wav) is taken instead, as soon as there is one."""
import numpy as np


def _noise(n, seed):
    return np.random.default_rng(seed).normal(0, 1, n)


def _band(v, rate, low, high):
    """Only the part of a sound between two pitches, with soft edges."""
    f = np.fft.rfftfreq(len(v), 1 / rate)
    k = 1 / (1 + (low / np.maximum(f, 1)) ** 4) / (1 + (f / high) ** 4)
    v = np.fft.irfft(np.fft.rfft(v) * k, len(v))
    return v / (np.abs(v).max() or 1)


def rain(rate):
    """Rain on glass, six seconds that can be repeated: a hiss, and single drops."""
    n = 6 * rate
    v, r = .5 * _band(_noise(n, 1), rate, 900, 6500), np.random.default_rng(2)
    for at in r.integers(0, n - rate // 10, 130):
        t = np.arange(rate // 16) / rate
        v[at:at + len(t)] += r.uniform(.05, .32) * np.sin(2 * np.pi * r.uniform(1400, 3600) * t) * np.exp(-t * 130)
    return v


def fire(rate):
    """A low rumble with crackles."""
    n = 5 * rate
    v, r = .5 * _band(_noise(n, 3), rate, 60, 340), np.random.default_rng(4)
    for at in r.integers(0, n - rate // 10, 46):
        t = np.arange(rate // 40) / rate
        v[at:at + len(t)] += r.uniform(.1, .8) * r.normal(0, 1, len(t)) * np.exp(-t * r.uniform(200, 700))
    return v


def thud(rate):
    """Ten kilos of flour on oak: a deep knock that falls in pitch, the slap of the cloth, and the bowl that rattles after it."""
    t = np.arange(int(.9 * rate)) / rate
    knock = np.sin(2 * np.pi * (46 * t + 5.5 * (1 - np.exp(-t * 22)))) * np.exp(-t * 9)
    slap = _band(_noise(len(t), 5), rate, 250, 2400) * np.exp(-t * 34)
    bowl = sum(np.sin(2 * np.pi * f * t) * k for f, k in ((1240, .5), (2070, .3), (2890, .2))) * np.exp(-t * 7) * (np.sin(2 * np.pi * 17 * t) > .2) * (t > .06)
    return .9 * knock + .55 * slap + .05 * bowl


def puff(rate):
    """The cloud: air that gets out of a sack and settles."""
    t = np.arange(int(1.8 * rate)) / rate
    return _band(_noise(len(t), 6), rate, 500, 3800) * np.minimum(1, t / .05) * np.exp(-t * 2.6)
