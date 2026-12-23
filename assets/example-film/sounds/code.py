"""The sounds of the film, made by code: numbers from -1 to 1. A recorded file with the same name (bell.wav) is taken instead, as soon as there is one."""
import numpy as np


def bell(rate):
    """A small bell, far away, twice."""
    t = np.arange(int(1.6 * rate)) / rate
    one = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * d) for f, a, d in ((880, .5, 3), (1770, .3, 5), (2650, .15, 8)))
    v = np.zeros(int(2.2 * rate))
    v[:len(t)] += one
    v[int(.5 * rate):int(.5 * rate) + len(t)] += .8 * one
    return .5 * v


def wind(rate):
    """Evening air, eight seconds that can be repeated."""
    n = 8 * rate
    r = np.fft.rfft(np.random.default_rng(3).normal(0, 1, n))
    f = np.fft.rfftfreq(n, 1 / rate)
    v = np.fft.irfft(r / (1 + (f / 260) ** 2) * (f > 40), n)
    return .5 * v / np.abs(v).max() * (1 + .4 * np.sin(2 * np.pi * np.arange(n) / n))


def steps(rate):
    t = np.arange(int(.12 * rate)) / rate
    return .7 * np.sin(2 * np.pi * 95 * t) * np.exp(-t * 45) + .1 * np.random.default_rng(5).normal(0, 1, len(t)) * np.exp(-t * 60)
