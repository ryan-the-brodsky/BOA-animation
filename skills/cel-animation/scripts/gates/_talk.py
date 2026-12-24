"""What the four questions for somebody with ears share: one line as a sound file, and lines for the exam. For an exam a buzz that mumbles will not do: the computer's own voices speak ("say" on a Mac)."""
import shutil
import subprocess
from pathlib import Path

import numpy as np

import ears
from night.waves import RATE

TEXT = ["Was that the last bus?", "I put the keys on the table, next to the lamp.", "Then I walk.", "Nobody has been here since noon.", "You can have mine, I am not hungry.", "Close the window before the rain comes in.", "He said he would be back by eight.", "This is not the street I remember.", "We should have turned left at the bridge.",
        "The door was open when I came home.", "She never told me her name.", "It will be dark in an hour.", "Give me the small one, please.", "I have not slept since Monday.", "There is a letter for you on the stairs."]
SAYS = {"m": ("Daniel", "Rishi"), "f": ("Samantha", "Karen", "Moira")}


def save(file, y):
    from night import sound
    y = np.asarray(y, "f4")
    top = np.abs(y).max() or 1
    sound.write(file, y * min(1, .89 / top))
    return str(file)


def file(folder, *what):
    """A name that says nothing: a listener who reads "ann" knows already that a woman speaks."""
    from material import sha
    return Path(folder) / f"{sha('heard', *what)[:10]}.wav"


def level(y, want=-20.):
    from night.waves import energy, lufs
    now = lufs(energy(y, len(y)))
    return y * 10 ** ((want - now) / 20) if now > -60 else y


def recorded(m, P):
    return [p for p in P if p.about["file"]]


def spoken(folder):
    """[(sex, words, sound)] for an exam."""
    tool = shutil.which("say")
    if not tool:
        from material import Wrong
        raise Wrong('an exam for the ear needs real voices. Here "say" of a Mac makes them; there is none on this computer')
    out, d = [], Path(folder)
    d.mkdir(parents=True, exist_ok=True)
    for i, text in enumerate(TEXT):
        for sex, names in SAYS.items():
            f = d / f"say-{i}-{sex}.aiff"
            subprocess.run([tool, "-v", names[i % len(names)], "-o", str(f), text], check=False, stdin=subprocess.DEVNULL)
            y = ears.load(f) if f.exists() else np.zeros((0, 2))
            if len(y) > RATE // 4:
                out.append((sex, text, level(y)))
            f.unlink(missing_ok=True)
    return out


def hall(y, sec=1.6, under=3.):
    """An empty hall. sec: until it is silent; under: dB of the hall under the voice."""
    n = int(sec * RATE)
    r = np.random.default_rng(3).standard_normal(n) * np.exp(-6.91 * np.arange(n) / n)
    r[:RATE // 80] = 0
    r /= np.sqrt((r ** 2).sum())
    x = y.mean(1)
    m = len(x) + n
    w = np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(r, m), m) * 10 ** (-under / 20)
    w[:len(x)] += x
    return np.stack([w, w], 1).astype("f4")


def whisper(y):
    """The same sentence as breath: the spectrum of the speech, and noise in the place of the voice."""
    x, w, h, r = y.mean(1), 1024, 256, np.random.default_rng(5)
    win, f, out = np.hanning(w), np.fft.rfftfreq(w, 1 / RATE), np.zeros(len(x) + w)
    for i in range(0, len(x) - w, h):
        a = np.convolve(np.abs(np.fft.rfft(x[i:i + w] * win)), np.ones(9) / 9, "same") * (1 + f / 1500)
        n = np.fft.rfft(r.standard_normal(w))
        out[i:i + w] += np.fft.irfft(a * n / (np.abs(n) + 1e-9)) * win
    out = out[:len(x)] * .5 / (np.abs(out).max() + 1e-9)
    return np.stack([out, out], 1).astype("f4")
