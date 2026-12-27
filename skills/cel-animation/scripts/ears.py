"""What a program can hear in a recording of one line, and in the mix of a film. The gates voice, words, heard and music (scripts/gates) use it. Nobody has listened when these numbers are good: they find what is broken, not what is dull.

    y = load(FILE)                    one ear, 48,000 numbers a second; with what is broken in the file (a number that is no number)
    m = measure(y, "the words")       loudness, silence before and after, syllables a second, pitch, how much of it is a voice and how much is breath, how long it rings, hum, flat peaks
    listener(about)                   the program on this computer that writes down speech, or None. wrote(...) lets it write"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from functools import lru_cache
from pathlib import Path

import numpy as np

from night.waves import HOP, RATE, energy, lufs

say_db = lambda e: -.691 + 10 * np.log10(np.asarray(e, float) + 1e-14)
SMALL = 16000                                                  # pitch is looked for at this rate


def load(file):
    from night.sound import tool
    r = subprocess.run([tool("ffmpeg"), "-nostdin", "-v", "error", "-i", str(file), "-f", "f32le", "-ac", "2", "-ar", str(RATE), "-"], capture_output=True)
    return np.frombuffer(r.stdout[:len(r.stdout) // 8 * 8], "<f4").reshape(-1, 2)


def syllables(text):
    """How many syllables an English sentence has, about. A number counts as the word for each digit; words in [brackets] are not spoken."""
    n = 0
    for w in re.findall(r"[a-z']+|\d", re.sub(r"\[[^\]]*\]", " ", text.lower()).replace("some", "sum").replace("every", "evry")):
        k = len(re.findall(r"[aeiouy]+", w))
        if w.endswith("e") and not w.endswith(("le", "ee", "ye")) and k > 1 or re.search(r"[^aeiouytd]ed$", w) and k > 1:
            k -= 1
        n += max(1, k)
    return n


@lru_cache(4)
def _band(n, lo, hi):
    f = np.fft.rfftfreq(n, 1 / RATE)
    return (f >= lo) & (f < hi)


def pitch(y):
    """For every 10 ms: (cycles a second, how sure: 0 noise ... 1 a clean voice). By the likeness of the sound to itself one cycle later; the spectrum is flattened first, so that the colour of a vowel is not taken for its pitch."""
    k = RATE // SMALL
    n = len(y) // k * k
    x = y[:n].reshape(-1, k).mean(1)
    w, hop, lo, hi = 800, SMALL // 100, SMALL // 480, SMALL // 65
    if len(x) < w + 1:
        return np.zeros(0), np.zeros(0)
    P = np.lib.stride_tricks.sliding_window_view(np.pad(x, (w // 2, w // 2)), w)[::hop]
    f0, sure = np.zeros(len(P)), np.zeros(len(P))
    win, f = np.hanning(w), np.fft.rfftfreq(2048, 1 / SMALL)
    low = np.clip((2200 - f) / 400, 0, 1) * (f > 60)
    own = np.fft.irfft(np.abs(np.fft.rfft(win, 2048)) ** 2)[:hi + 2]
    own /= own[0]
    for i in range(0, len(P), 2000):
        Q = P[i:i + 2000].astype(float)
        X = np.abs(np.fft.rfft((Q - Q.mean(1, keepdims=True)) * win, 2048, axis=1)) * low
        plain, even = (np.fft.irfft(X ** p, axis=1)[:, :hi + 2] for p in (2, .6))
        plain, even = plain / (plain[:, :1] + 1e-12) / own, even / (even[:, :1] + 1e-12)
        c = even[:, lo:hi]
        peak = (c >= even[:, lo - 1:hi - 1]) & (c >= even[:, lo + 1:hi + 1])
        good = peak & (c > .8 * c.max(1, keepdims=True))
        first = np.where(good.any(1), good.argmax(1), c.argmax(1))      # the shortest cycle that fits nearly as well as the best one
        f0[i:i + 2000], sure[i:i + 2000] = SMALL / (first + lo), np.clip(plain[np.arange(len(c)), first + lo], 0, 1)
    return f0, sure


def measure(raw, words=""):
    """Everything about one recording, or {"broken": why}."""
    raw = np.asarray(raw)
    if not len(raw):
        return {"broken": "the file is empty or cannot be read"}
    bad = int((~np.isfinite(raw)).sum())
    if bad:
        return {"broken": f"{bad} of its numbers are no numbers"}
    y = raw.mean(1) if raw.ndim == 2 else raw
    e = energy(np.stack([y, y], 1), len(y))
    loud = lufs(e)
    if loud < -60:
        return {"broken": "it is silent"}
    L, top = say_db(np.convolve(e, np.ones(3) / 3, "same")), np.abs(raw).max()
    speaks = L > loud - 22                                     # 22 dB under its own loudness a voice has ended; the breath before a word lies lower
    on = np.flatnonzero(speaks)
    a, b = on[0], on[-1] + 1
    f0, sure = pitch(y)
    n = min(len(f0), len(L))
    strong = L[:n] > loud - 12
    voiced = strong & (sure[:n] > .55)
    q = f0[:n][voiced]
    gaps = np.diff(on) - 1
    S = np.abs(np.fft.rfft(y)) ** 2
    share = lambda lo, hi: float(S[_band(len(y), lo, hi)].sum() / (S[_band(len(y), 60, 16000)].sum() + 1e-12))
    talk = max(.01, (b - a - gaps[gaps > 25].sum()) / 100)
    out = dict(seconds=len(y) / RATE, loud=loud, peak=float(20 * np.log10(top + 1e-9)), flat=flat(raw), pile=pile(raw), before=a / 100, after=max(0, len(L) - b) / 100, gap=float(gaps.max() / 100) if len(gaps) else 0., talk=talk,
               pitch=float(np.median(q)) if len(q) > 4 else 0., voiced=float(voiced.sum() / max(1, strong.sum())), air=float(10 * np.log10(share(5000, 16000) + 1e-9)), rings=rings(L, loud), hum=hum(y, L, loud), starts=float(L[0] - loud), stops=float(L[-1] - loud))
    if words:
        out["speed"] = syllables(words) / talk
    return out


def flat(y):
    """Of a thousand numbers, how many stand in a flat top: four and more in a row, all within half a percent of the highest one."""
    x = np.abs(y if y.ndim == 1 else y[:, 0])
    on = x >= .995 * x.max()
    return float((on[:-3] & on[1:-2] & on[2:-1] & on[3:]).sum() / max(1, len(x)) * 1000)


def pile(y):
    """How many numbers lie in the highest fiftieth of the way up, against those a little below. A voice thins out towards its top; one that was cut off and then packed as mp3 is no longer flat, but it piles up there."""
    x = y if y.ndim == 1 else y[:, 0]
    return float(max((q >= .98 * q.max()).sum() / max(4, ((q >= .8 * q.max()) & (q < .98 * q.max())).sum()) for q in (x, -x)))


def rings(L, loud):
    """Seconds in which the sound falls from 10 to 30 dB under the voice when a word ends: the middle one of all ends. 0 = there is no end to measure."""
    on, out = np.flatnonzero(L > loud - 10), []
    for i, j in zip(on, [*on[1:], len(L)]):
        if j - i < 12:
            continue
        q = L[i:j] - loud
        low = np.flatnonzero(q < -30)
        k = low[0] if len(low) else int(q.argmin())
        if len(low) or k >= 5:
            out.append(k / 100 * (1 if len(low) else 20 / max(1, -10 - q[k])))
    return float(np.median(out)) if out else 0.


def hum(y, L, loud):
    """How far under the voice a steady tone lies that is there also when nobody speaks, in dB; -99 = none."""
    quiet = np.flatnonzero(L < loud - 25)
    if len(quiet) < 12:
        return -99.
    P = [y[i * HOP:i * HOP + 4 * HOP] for i in quiet[::2] if (i + 4) * HOP <= len(y) and (L[i:i + 4] < loud - 25).all()]
    if len(P) < 4:
        return -99.
    S = np.median(np.abs(np.fft.rfft(np.array(P) * np.hanning(4 * HOP), 16384, axis=1)) ** 2, axis=0)
    f = np.fft.rfftfreq(16384, 1 / RATE)
    m = (f > 45) & (f < 1000)
    base = np.median(S[m])
    if S[m].max() < 100 * base:                                # 20 dB over what lies beside it: a tone and no breath of the room
        return -99.
    return float(10 * np.log10(S[m].max() / (np.hanning(4 * HOP).sum() / 2) ** 2 / 2 + 1e-14) - loud)


# -------------------------------------------------------------------- speech to text, if this computer has it

def listener(about):
    """The program that writes down speech: the one the film names in about.json ("listener": ["program", "{file}"], it prints the words), or one that is on this computer with its model. Nothing is loaded from the net, nothing is sent. -> [words of the command] or None"""
    said = about.get("listener")
    if said:
        return said if isinstance(said, list) else said.split()
    models = sorted((f for d in (os.environ.get("WHISPER_MODELS"), "~/.cache/whisper-cpp", "/opt/homebrew/share/whisper-cpp", "/usr/local/share/whisper-cpp", "/usr/share/whisper-cpp/models") if d for f in Path(d).expanduser().glob("ggml-*.bin")
                     if "silero" not in f.name and "for-tests" not in f.name), key=lambda f: f.stat().st_size)
    if models and shutil.which("whisper-cli"):
        return ["whisper-cli", "-m", str(models[-1]), "-l", "auto" if ".en" not in models[-1].name else "en", "-np", "-nt", "-otxt", "{files}"]
    kept = sorted(Path("~/.cache/whisper").expanduser().glob("*.pt"), key=lambda f: f.stat().st_size)
    if kept and shutil.which("whisper"):
        return ["whisper", "{file}", "--model", kept[-1].stem, "--output_format", "txt", "--output_dir", "{folder}", "--verbose", "False"]
    return None


def wrote(command, files):
    """{file: the words that were heard}. Every file goes in as 16,000 numbers a second with half a second of silence round it: without that the first word is easily lost."""
    from night.sound import tool
    with tempfile.TemporaryDirectory() as d:
        W = {f: Path(d) / f"{i:03d}.wav" for i, f in enumerate(files)}
        for f, w in W.items():
            subprocess.run([tool("ffmpeg"), "-nostdin", "-v", "error", "-i", str(f), "-af", "loudnorm=I=-20,adelay=500:all=1,apad=pad_dur=0.5", "-ac", "1", "-ar", "16000", str(w)], check=False)

        def call(some):
            words = [x for q in command for x in ([str(w) for w in some] if q == "{files}" else [q.replace("{file}", str(some[0])).replace("{folder}", d)])]
            r = subprocess.run(words, capture_output=True, text=True, stdin=subprocess.DEVNULL)
            if r.returncode:
                raise OSError(f"{command[0]} did not work: {(r.stderr or r.stdout).strip()[-200:]}")
            return r.stdout
        said = {}
        for some in [list(W.values())[i:i + 40] for i in range(0, len(W), 40)] if "{files}" in command else [[w] for w in W.values()]:
            text = call(some)
            for w in some:
                there = next((t for t in (w.with_suffix(".txt"), Path(f"{w}.txt")) if t.exists()), None)
                said[w] = " ".join((there.read_text(encoding="utf-8") if there else text).split())
        return {f: said[w] for f, w in W.items()}


# -------------------------------------------------------------------- the colour of a voice
def colour(y):
    """26 numbers that say how a voice sounds, whatever it says and however loud: the shape of its spectrum, and how that shape changes."""
    y = y.mean(1) if y.ndim == 2 else y
    w = 1536
    if len(y) < 4 * w:
        return None
    S = np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(np.pad(y, (w // 2, w // 2)), w)[::HOP] * np.hanning(w), axis=1)) ** 2
    f, edge = np.fft.rfftfreq(w, 1 / RATE), 700 * (10 ** (np.linspace(150.5, 2951, 27) / 2595) - 1)
    B = np.stack([S[:, (f >= a) & (f < max(b, a + 32))].mean(1) for a, b in zip(edge[:-1], edge[1:])], 1)
    e = 10 * np.log10(S.sum(1) + 1e-12)
    L = 10 * np.log10(B + 1e-12)[e > np.percentile(e, 95) - 18]
    C = (L - L.mean(1, keepdims=True)) @ np.cos(np.pi * np.outer(np.arange(26) + .5, np.arange(1, 14)) / 26)
    return np.r_[C.mean(0), C.std(0)]


# -------------------------------------------------------------------- what the film knows about a voice
def person(home, who):
    """{"sex": "m" or "f", "age": years} as far as the bible (characters/NAME/body.json) or the person file (cast/NAME.json) says it; {} for a narrator."""
    from material import read
    home, out = Path(home), {}
    folder = str(Path(__file__).resolve().parent / "stage")      # not "from stage.bodies": as soon as somebody has imported stage/stage.py, "stage" is that file and no folder
    if folder not in sys.path:
        sys.path.append(folder)
    from bodies import TYPES
    b = (read(home / "cast" / f"{who}.json") or {}).get("body") or {}
    out = {k: v for k, v in {**TYPES.get(b.get("who") or b.get("like"), {}), **b}.items() if k in ("sex", "age")}
    for f in (home / "bible" / "characters").glob("*/body.json"):
        card = f.with_name("card.md").read_text(encoding="utf-8").lower() if f.with_name("card.md").exists() else ""
        names = [f.parent.name.lower(), *(x.strip() for m in re.findall(r"^also:(.*)$", card, re.M) for x in m.split(","))]
        if who.lower() in names:
            b = read(f) or {}
    out.update({k: b[k] for k in ("sex", "age") if b.get(k)})
    return {"age": 35, **out} if out else {}


def lines(M):
    """{key of the line: (piece, what was measured, colour)} of all lines that have a recording. Measured once for each file."""
    from material import read, write
    keep, out, f = read(M.out / "ears.json") or {}, {}, M.out / "ears.json"
    new = {}
    for p in M.pieces("line"):
        if not p.about["file"]:
            continue
        k = f"3 {M._content(p.about['file'])} {syllables(p.about['says'])}"
        if k not in new:
            if k not in keep:
                y = load(p.about["file"])
                m = measure(y, p.about["says"])
                c = None if "broken" in m else colour(y)
                keep[k] = [{a: b if isinstance(b, str) else round(float(b), 4) for a, b in m.items()}, None if c is None else [round(float(x), 3) for x in c]]
            new[k] = keep[k]
        out[p.key] = p, *new[k]
    write(f, new)
    return out
