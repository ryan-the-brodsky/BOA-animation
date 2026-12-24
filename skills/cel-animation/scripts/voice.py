#!/usr/bin/env python3
"""voice.py: recorded lines, from the take to the film. For a person at a microphone, and for a voice made by a program.

  voice.py measure SOUND ...            how a voice speaks, in numbers: pitch, melody, pace, pauses, effort, loudness
  voice.py measure SHEET [LINE ...]     the same for every line in every take that has it, side by side, beside the ruler
  voice.py cut SHEET [LINE ...]         every line a file of its own, all with one loudness; words.json with the time of every word; pictures to look at
  voice.py reel SHEET FOLDER            one file for each scene, for the client's ears, and reel.json with the place of every line in it
  voice.py heard SHEET FOLDER           compares a transcript of each reel (scene-1.json beside scene-1.mp3) with the text, and takes its word times, which are better

SHEET is a JSON file, one for each voice, for example FILM/sounds/ann.json. Paths count from its folder:
  {"raw": "raw", "out": "voice", "like": ["easy-1", "easy-2"], "not like": ["cross-1"],
   "lines": [{"id": "s1-01", "scene": 1, "text": "So, here we are.", "take": "monday#2"},
             {"id": "s1-02", "scene": 1, "text": "In 1941.", "said": "In nineteen forty-one.", "loud": -19, "after": 1.2, "ride": {"forty-one.": -2}}]}

raw    the takes as they were recorded, never changed: NAME.mp3 (wav, m4a ...), beside it NAME.json with the word times: [[word, start, end], ...], or the answer
       of the voice program or of a transcription as it came. A take without word times holds one line only, and its name begins with the id of the line: s1-02-a.wav
take   the one that was chosen; "monday#2" if the line is said more than once in it. It is never exchanged. Without it the program proposes one, and says so
like, not like    takes that the client has judged. What sets the two groups apart in numbers becomes the ruler
said   what is really spoken, if the text writes it differently: numbers above all. The word times follow this
loud   in LUFS, -16 as usual, a whisper about 3 less. ride: some words louder or quieter, in dB. It moves only in a pause
after  the pause behind the line in the reel, 0.6 to 1.2 seconds
times  {"forty-one.": [1.72, null]}: where a word begins and ends in the finished file, if a red line in the pictures stands wrong. null: as measured

In a storyboard the line then says "file": "voice/s1-01.wav", and boardtime.py knows its words. Page: references/voices.md. Test: selftest_voice.py
Ends with 0 = done, 1 = something to look at, 2 = cannot run."""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import contextlib
import json
import os
import re
import subprocess
import sys
import wave
import zlib
from difflib import SequenceMatcher
from functools import cached_property
from pathlib import Path

import numpy as np
from scipy.ndimage import minimum_filter1d
from scipy.signal import butter, resample_poly, sosfilt, sosfiltfilt

sys.path.insert(0, str(Path(__file__).resolve().parent))
from night.waves import RATE, energy, lufs, soft

FF = os.environ.get("FFMPEG", "ffmpeg")
LEAD, TAIL, FADE = .060, .120, .005                            # quiet before the first sound and after the last one, and the soft edge, in seconds
LOUD, TOP, PRESS = -16., -1.8, 5.                              # the loudness of a line, its highest peak between two samples, and by how many dB a peak may be pressed down for it
STEP = 240                                                     # 5 ms: the grid on which loudness is read
ENDINGS = ".wav .mp3 .m4a .flac .aif .aiff .ogg .opus .aac".split()
SAME = dict(ok="okay", cmon="comeon", wanna="wantto", gonna="goingto", gotta="gotto", kinda="kindof", alright="allright")      # one way to say it, two ways to write it
NUMBERS = set("""zero oh one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty thirty forty fifty sixty
    seventy eighty ninety hundred thousand million and point percent first second third fourth fifth""".split())
SOFT_TH = set("the that this they those these them then there theres than thats theyd theyre though".split())      # a th with voice in it, no hiss


class Wrong(Exception):
    """Something is missing. The text says what."""


# -------------------------------------------------------------------- words
def plain(word):
    """A word without its signs, for comparing."""
    return re.sub(r"[^\w'-]|_", "", word.lower().replace("\u2019", "'")).strip("'-")


def bare(word):
    return re.sub(r"['-]", "", plain(word))


def spoken(line):
    return line.get("said") or line["text"]


def tokens(text):
    return [w for w in re.sub(r"(\.\.\.|\u2026)(?=\w)", r"\1 ", text).split() if plain(w)]


def syllables(word):
    w = re.sub(r"[^a-z]", "", word.lower()).replace("some", "sum").replace("every", "evry")
    n = len(re.findall(r"[aeiouy]+", w))
    return max(1, n - (n > 1 and w.endswith("e") and not w.endswith(("le", "ee")))) if w else 0


def word_list(answer):
    """[[word, start, end], ...] out of the usual forms: triples, words with a start and an end wherever they lie in the answer, or one time for every letter.
    Directions in square brackets are not spoken, so they are left out, also when a direction is several words long."""
    out = []

    def walk(v):
        if isinstance(v, list):
            if len(v) == 3 and isinstance(v[0], str) and all(isinstance(q, (int, float)) for q in v[1:]):
                out.append([v[0], float(v[1]), float(v[2])])
            else:
                for q in v:
                    walk(q)
        elif isinstance(v, dict):
            word, letters = v.get("text", v.get("word")), v.get("characters")
            if isinstance(v.get("words"), list) and v["words"]:
                walk(v["words"])
            elif isinstance(word, str) and all(isinstance(v.get(k), (int, float)) for k in ("start", "end")):
                out.append([word, float(v["start"]), float(v["end"])])
            elif isinstance(letters, list) and "character_start_times_seconds" in v:
                a, b = v["character_start_times_seconds"], v["character_end_times_seconds"]
                for m in re.finditer(r"\S+", "".join(q if len(q) == 1 else " " for q in letters)):
                    out.append([m.group(), float(a[m.start()]), float(b[m.end() - 1])])
            else:
                for q in v.values():
                    walk(q)
    walk(answer)
    clean, inside = [], False
    for w, a, b in out:
        inside = inside or w.lstrip().startswith("[")
        if not inside and plain(w):
            clean.append([w.strip(), a, b])
        inside = inside and "]" not in w
    return clean


# -------------------------------------------------------------------- one recording
def sound(file):
    """Any sound file as one row of numbers, 48,000 for each second."""
    if str(file).lower().endswith(".wav"):
        with contextlib.suppress(wave.Error, EOFError), wave.open(str(file)) as w:              # the form of the finished lines. Everything else: ffmpeg
            if (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (1, 2, RATE) and w.getnframes():
                return np.frombuffer(w.readframes(w.getnframes()), "<i2").astype("<f4") / 32768
    try:
        p = subprocess.run([FF, "-v", "error", "-i", str(file), "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-"], capture_output=True)
    except FileNotFoundError:
        raise Wrong("ffmpeg was not found. Install it, or put its place into the variable FFMPEG") from None
    if p.returncode or not p.stdout:
        raise Wrong(f"{file} cannot be read as a sound. {p.stderr.decode(errors='ignore').strip()[:200]}")
    return np.frombuffer(p.stdout, "<f4")


def level(y, n=4 * STEP, step=STEP, sos=None):
    """The loudness of y in dB, every step samples, over n samples (some whole steps). sos: a filter to go through first. In pieces, so that half an hour of recording has room."""
    many, sums, state = step * 20000, [], None if sos is None else np.zeros((len(sos), 2))
    for i in range(0, len(y), many):
        z = np.asarray(y[i:i + many], float)
        if sos is not None:
            z, state = sosfilt(sos, z, zi=state)
        sums.append((np.pad(z, (0, -len(z) % step)).reshape(-1, step) ** 2).sum(1))
    c = np.r_[0, np.cumsum(np.concatenate(sums))]
    k = np.arange(max(1, -(-(len(y) - n) // step)))
    return 10 * np.log10(np.maximum(c[np.minimum(k + n // step, len(c) - 1)] - c[k], 0) / n + 1e-12)


def alike(a, b, _known={}):
    """How alike two words are written, 0 to 1."""
    if (a, b) not in _known:
        _known[a, b] = SequenceMatcher(None, a, b, autojunk=False).ratio()
    return _known[a, b]


def compare(text, heard):
    """The words of the text beside the words that were heard: the cheapest way through both. Several words may stand against one: "forty one", "forty-one"; "nineteen forty-one", "1941".
    heard: [[word, start, end]]. -> [[word, start or None, end or None]], what is different, in words"""
    mine, theirs = tokens(text), [q for q in heard if plain(q[0])]
    a, b = [SAME.get(bare(w), bare(w)) for w in mine], [SAME.get(bare(q[0]), bare(q[0])) for q in theirs]
    if a == b:
        return [[w, *q[1:]] for w, q in zip(mine, theirs)], []
    raw = [plain(w) for w in mine], [plain(q[0]) for q in theirs]
    steps, best = [(1, 1), (1, 0), (0, 1)] + [q for n in (2, 3, 4, 5) for q in ((n, 1), (1, n))], {(0, 0): (0., 0, 0)}

    def cost(i, u, j, v):
        if not u or not v:
            return .6
        same = alike("".join(a[i:i + u]), "".join(b[j:j + v]))
        if u + v == 2 or same == 1:
            return 1 - same
        one, many = (raw[1][j], raw[0][i:i + u]) if v == 1 else (raw[0][i], raw[1][j:j + v])
        return .1 if any(map(str.isdigit, one)) and all(q in NUMBERS for w in many for q in re.split(r"[^a-z]", w.lower()) if q) and not set(many) <= {"and", "oh"} else 9.
    for i in range(len(a) + 1):
        for j in range(len(b) + 1):
            if i or j:
                best[i, j] = min((best[i - u, j - v][0] + cost(i - u, u, j - v, v), u, v) for u, v in steps if u <= i and v <= j)
    way, i, j = [], len(a), len(b)
    while i or j:
        _, u, v = best[i, j]
        i, j = i - u, j - v
        way.insert(0, (i, i + u, j, j + v))
    out, told = [[w, None, None] for w in mine], []
    for i, k, j, l in way:
        want, got = " ".join(mine[i:k]), " ".join(q[0] for q in theirs[j:l])
        if k > i and l > j:                                    # several words against one share its time by their letters
            share = np.r_[0, np.cumsum([len(w) for w in a[i:k]])] / max(1, sum(len(w) for w in a[i:k]))
            when = theirs[j][1] + share * (theirs[l - 1][2] - theirs[j][1])
            for q in range(i, k):
                out[q][1:] = float(when[q - i]), float(when[q - i + 1])
            if "".join(a[i:k]) != "".join(b[j:l]):
                told.append(["heard as", want, got])
        elif told and told[-1][0] == ("missing" if k > i else "more") and told[-1][3:] == [i, j]:
            told[-1][1:] = [(told[-1][1] + " " + want).strip(), (told[-1][2] + " " + got).strip(), k, l]
        else:
            told.append(["missing" if k > i else "more", want, got, k, l])
    say = {"heard as": '"{}" was heard as "{}"', "missing": '"{}" was not heard', "more": '"{1}" was heard, but is not in the text'}
    return out, [say[q[0]].format(*q[1:3]) for q in told]


class Take:
    def __init__(self, file):
        self.file, self.name = Path(file), Path(file).stem
        self.x = sound(file)
        told = self.file.with_suffix(".json")
        self.words = word_list(json.loads(told.read_text(encoding="utf-8"))) if told.exists() else []
        self.timed = bool(self.words)
        self.e, self.h = level(self.x), level(self.x, sos=butter(4, 2500, "high", fs=RATE, output="sos"))      # all of it, and only what is high
        self.t = (np.arange(len(self.e)) * STEP + 2 * STEP) / RATE

    def at(self, second):
        return int(np.clip(np.searchsorted(self.t, second), 0, len(self.t) - 1))

    def find(self, text):
        """Every place where a line stands in this take: the numbers of its first and its last word."""
        want, have = [plain(w) for w in tokens(text)], [plain(w[0]) for w in self.words]
        return [(i, i + len(want) - 1) for i in range(len(have) - len(want) + 1) if have[i:i + len(want)] == want] if want else []

    def near(self, text, least=.75):
        """Places that read almost like the line: the transcript has heard a word wrong, or the speaker has changed one."""
        want, have, found = "".join(map(bare, tokens(text))), [bare(w[0]) for w in self.words], []
        n = len(tokens(text))
        more, m = max(1, n // 4), SequenceMatcher(None, "", want, autojunk=False)
        for i in range(len(have)):
            for j in range(max(i, i + n - 1 - more), min(len(have), i + n + more)):
                m.set_seq1("".join(have[i:j + 1]))
                if m.real_quick_ratio() >= least and m.quick_ratio() >= least and m.ratio() >= least:
                    found.append((m.ratio(), i, j))
        out = []
        for _, i, j in sorted(found, reverse=True):
            if all(j < a or i > b for a, b in out):
                out.append((i, j))
        return sorted(out)

    @cached_property
    def pitch(self):
        """(seconds, Hz): a hundred times a second, 0 where there is no voice."""
        return pitch(self.x)

    def voiced(self, a, b):
        """How much of the stretch from second a to b has a voice in it, 0 to 1."""
        t, f = self.pitch
        m = (t >= a) & (t <= b)
        return float((f[m] > 0).mean()) if m.any() else 0.

    @cached_property
    def on(self):
        """Where there is any sound: over the noise of the room, and not much weaker than the voice."""
        real = self.e > -100                                   # digital silence is no room
        if not real.any():
            return real
        floor, high, top = np.percentile(self.e[real], 4), np.percentile(self.h[real], 4), np.percentile(self.e[real], 97)
        return (self.e > max(floor + 10, top - 50)) | (self.h > max(high + 10, top - 54))

    @cached_property
    def pieces(self):
        """Stretches of sound as (first, last, loudest dB). Quiet for 30 ms parts two of them."""
        out = []
        for q in np.flatnonzero(self.on):
            if out and q - out[-1][1] <= 6:
                out[-1][1] = q
            else:
                out.append([q, q])
        return [(a, b, float(self.e[a:b + 1].max())) for a, b in out if b > a]

    def breath(self, piece, top):
        """Long, weak, and only air."""
        a, b, loud = piece
        return (b - a) * STEP / RATE > .11 and loud < top - 19 and self.voiced(self.t[a], self.t[b]) < .35 and np.median(self.h[a:b + 1] - self.e[a:b + 1]) < 1.5

    def guess(self, text):
        """No word times: the words are spread over the sound by their letters, pauses left out. Good enough for one line that was recorded alone."""
        if not self.pieces:
            raise Wrong(f"the take {self.name} is silent")
        top = max(p[2] for p in self.pieces)
        on = [(self.t[a], self.t[b]) for a, b, loud in self.pieces if loud > top - 34 and not self.breath((a, b, loud), top)]
        w, room = tokens(text), sum(b - a for a, b in on)
        share = np.r_[0, np.cumsum([len(plain(q)) + 1. for q in w])]

        def when(s):
            for a, b in on:
                if s <= b - a:
                    return float(a + s)
                s -= b - a
            return float(on[-1][1])
        return [[q, when(room * share[i] / share[-1]), when(room * share[i + 1] / share[-1])] for i, q in enumerate(w)]

    def edges(self, i, j):
        """Where the words i to j really begin and end. The word times only say where to look, the sound decides.
        -> first second, last second, end of the sound before, beginning of the sound after"""
        w, P, t, at = self.words, self.pieces, self.t, self.at
        if not P:
            raise Wrong(f"the take {self.name} is silent")
        a0, b0 = w[i][1], w[j][1]
        top = self.e[at(a0):at(max(w[j][2], a0 + .2)) + 1].max()
        before, behind = at(w[i - 1][1] + .10) if i else 0, at(w[j + 1][1]) if j + 1 < len(w) else len(t)
        n = next((q for q, p in enumerate(P) if p[1] >= at(a0 + .03)), len(P) - 1)
        while P[n][2] < top - 30 and n + 1 < len(P) and P[n + 1][0] < at(a0 + .22) and self.breath(P[n], top):      # it breathes in first
            n += 1
        while n and P[n - 1][1] > before and t[P[n][0]] - t[P[n - 1][1]] < .09 and not self.breath(P[n - 1], top):   # an s or a k that stands a little apart
            n -= 1
        first = P[n][0]
        if i and first < before:                               # no quiet between the words before and this line: the deepest hole
            first = before + int(np.argmin(self.e[before:at(a0 + .06) + 1])) + 1
        m = max(n, next((q for q, p in enumerate(P) if p[1] >= at(b0 + .06)), len(P) - 1))
        while m + 1 < len(P) and P[m + 1][0] < behind - 6 and t[P[m + 1][0]] - t[P[m][1]] < .13:                     # a t that opens late belongs to the word
            m += 1
        last = P[m][1]
        if j + 1 < len(w) and last > behind:                   # grown together with the next line
            last = at(b0 + .12) + int(np.argmin(self.e[at(b0 + .12):behind + 1])) - 1
        return t[first] - .008, t[last] + .012, t[P[n - 1][1]] if n else 0., t[P[m + 1][0]] if m + 1 < len(P) else len(self.x) / RATE


# -------------------------------------------------------------------- how it is said
def pitch(x, lo=65., hi=520.):
    """The pitch of a voice, a hundred times a second: likeness of the wave with itself one turn later, and the smoothest way through all candidates, so that it does not jump by an octave."""
    sr, n, h, many, turn = 12000, 480, 120, 12, 2048
    y = np.pad(sosfiltfilt(butter(2, 60, "high", fs=sr, output="sos"), resample_poly(x, 1, RATE // sr)), (n, n))
    k = np.arange(0, len(y) - 2 * n, h)
    if len(k) < 3:
        return np.zeros(1), np.zeros(1)
    lag = np.arange(int(sr / hi), int(sr / lo) + 1)
    f, like, loud = np.zeros((len(k), many)), np.full((len(k), many), -1.), np.zeros(len(k))
    for u in range(0, len(k), 2000):                           # twenty seconds at a time
        w = y[k[u:u + 2000, None] + np.arange(2 * n)]
        r = np.fft.irfft(np.fft.rfft(w, turn) * np.conj(np.fft.rfft(w[:, :n], turn)), turn)[:, :n + 1]
        c = np.concatenate([np.zeros((len(w), 1)), np.cumsum(w ** 2, 1)], 1)
        q = r[:, lag] / np.sqrt(c[:, n:n + 1] * (c[:, lag + n] - c[:, lag]) + 1e-9)
        loud[u:u + 2000] = 10 * np.log10(c[:, n] / n + 1e-12)
        top = (q[:, 1:-1] > q[:, :-2]) & (q[:, 1:-1] >= q[:, 2:])
        for i in range(len(q)):
            j = np.flatnonzero(top[i]) + 1
            j = j[np.argsort(-q[i, j])][:many]
            off = (q[i, j - 1] - q[i, j + 1]) / (2 * (q[i, j - 1] - 2 * q[i, j] + q[i, j + 1]) - 1e-9)
            f[u + i, :len(j)], like[u + i, :len(j)] = sr / (lag[j] + off), q[i, j]
    cost = np.c_[1 - like + .02 * np.log2(hi / np.clip(f, lo, hi)), np.where(loud < loud.max() - 42, -1., .52)]      # the last way: no voice here
    cost[:, :many][f == 0] = 9.
    back, high = np.zeros(cost.shape, int), np.log2(np.maximum(f, 1.))
    for i in range(1, len(k)):
        step = np.full((many + 1, many + 1), .14)
        step[many, many] = 0
        step[:many, :many] = .35 * np.abs(high[i - 1][:, None] - high[i])
        all_ = cost[i - 1][:, None] + step
        back[i] = all_.argmin(0)
        cost[i] += all_.min(0)
    out, j = np.zeros(len(k)), int(cost[-1].argmin())
    for i in range(len(k) - 1, -1, -1):
        out[i], j = f[i, j] if j < many else 0., back[i, j]
    return k / sr, out


def loudness(y):
    """In LUFS. A little quiet is laid round it, so that a short word counts whole."""
    y = np.r_[np.zeros(int(.4 * RATE)), y, np.zeros(int(.4 * RATE))]
    return lufs(energy(y[:, None], len(y)))


def peak(y):
    """The highest point of the wave, also between two samples, in dB."""
    return float(20 * np.log10(np.abs(resample_poly(y, 4, 1)).max() + 1e-9)) if len(y) else -99.


def measure(T, a, b, text=None):
    """How the stretch from second a to b is said, in numbers."""
    t, f = T.pitch
    m = (t >= a) & (t <= b)
    f, t = f[m].copy(), t[m]
    if len(f):                                                 # a few weak turns in the end of a t or an s are no melody: it has to be loud and to hold for 40 ms
        loud = np.interp(t, T.t, T.e)
        f[loud < loud.max() - 30] = 0
        ends = np.flatnonzero(np.diff(np.r_[False, f > 0, False].astype(int)))
        for i, j in zip(ends[::2], ends[1::2]):
            if j - i < 4:
                f[i:j] = 0
    v = f[f > 0]
    x = T.x[int(a * RATE):int(b * RATE)]
    if len(v) < 5:
        v = np.zeros(1)                                        # a whisper: no pitch
    half = 12 * np.log2(v / np.median(v)) if v[0] else v
    on = np.flatnonzero((T.t >= a) & (T.t <= b) & T.on)
    pauses = [round(float(q), 2) for q in np.diff(T.t[on]) if q > .1]
    n, at = 480, [int(q * RATE) for q in t[f > 0]]
    if at and v[0]:                                            # how pressed it sounds: what is above 1000 Hz against what is below, where it is loud
        z = max(0, int((a - .2) * RATE))
        lo, hi = (np.array([np.mean(y[i - z:i - z + n] ** 2) for i in at]) + 1e-12 for y in
                  (sosfilt(butter(4, q, "band", fs=RATE, output="sos"), T.x[z:int((b + .1) * RATE)].astype(float)) for q in ([60, 1000], [1000, 5000])))
        loud = lo + hi > np.percentile(lo + hi, 40)
        effort = float(10 * np.log10(hi[loud].sum() / lo[loud].sum()))
    else:
        effort = 0.
    beats = sum(map(syllables, tokens(text))) if text else 0
    run = np.abs(np.diff(12 * np.log2(np.maximum(f, 1))))[(f[1:] > 0) & (f[:-1] > 0)]
    return dict(sec=b - a, pitch=float(np.median(v)), melody=float(np.subtract(*np.percentile(half, [90, 10]))), end=float(np.median(half[-12:])) if len(half) > 24 else 0., jumps=int((run > 3).sum()),
                pace=beats / max(.1, b - a - sum(pauses)), pause=max(pauses, default=0.), effort=effort, loud=loudness(x), clipped=int((np.abs(x) > .985).sum()))


UNITS = dict(pitch=("pitch", "{:.0f} Hz", 3.), effort=("effort", "{:.0f} dB", 3.), pace=("pace", "{:.1f} syllables a second", .8))      # what may become the ruler, and which step in it one hears (pitch: half tones)


class Ruler:
    """What sets the takes that the client liked apart from those they did not like. It holds for one voice."""

    def __init__(self, like, unlike):
        self.like, self.unlike, self.by = like, unlike, []
        for k, (_, _, unit) in UNITS.items():
            a, b = [self.scale(k, q) for q in like if q[k]], [self.scale(k, q) for q in unlike if q[k]]
            if a and b and (max(b) < min(a) - unit or min(b) > max(a) + unit):                                      # the groups do not touch
                self.by.append((k, float(np.mean(a)), float(np.mean(b))))

    @staticmethod
    def scale(k, q):
        return 12 * np.log2(max(q[k], 1)) if k == "pitch" else q[k]

    def __call__(self, q):
        """0: like the takes they liked. 1: like the others. None: nothing to compare."""
        s = [(self.scale(k, q) - a) / (b - a) for k, a, b in self.by if q[k]]
        return float(np.mean(s)) if s else None

    def say(self):
        if not self.by:
            return "no ruler yet: name takes that the client judged under \"like\" and \"not like\"" if not (self.like and self.unlike) else "no ruler: in pitch, effort and pace the two groups lie over each other"
        show = lambda k, group: " to ".join(dict.fromkeys(UNITS[k][1].format(f(q[k] for q in group if q[k])) for f in (min, max)))
        return "the ruler: " + "; ".join(f"{UNITS[k][0]} {show(k, self.like)} was liked, {show(k, self.unlike)} was not" for k, _, _ in self.by)


def flags(q):
    """What an ear should look for. Clicks are not among it: an opening p, t or k and a creaking voice stand out more than a real click does (tried on 26 takes), so only an ear can tell."""
    return [w for w, yes in (("flat", q["melody"] < 5 and q["pitch"]), ("hurried", q["pace"] > 6.5), (f"{q['jumps']} jumps", q["jumps"] > 2), ("clipped", q["clipped"] > 3)) if yes]


def worse(q, ruler):
    """For the proposal only: the smaller, the better. Without a ruler only what is flat, hurried, jumping or clipped counts."""
    r = ruler(q)
    return 3 * abs(r or 0) + bool(q["pitch"] and q["melody"] < 5) + (q["pace"] > 6.5) + .15 * q["jumps"] + (q["clipped"] > 3)


# -------------------------------------------------------------------- when each word is said
def hisses(y):
    """[(start, end)] of every s, f, sh, ch: much high noise and hardly any voice. A breath is weaker and stays out."""
    hi, lo = (level(sosfiltfilt(butter(4, q, kind, fs=RATE, output="sos"), y), 480, 96) for q, kind in ((3500, "high"), ([80, 1000], "band")))
    t = (np.arange(len(hi)) * 96 + 240) / RATE
    room = np.percentile(hi[hi > -100], 3) if (hi > -100).any() else -100
    on, out, i = (hi > lo + 3) & (hi > max(np.percentile(hi, 99) - 26, min(room + 8, np.percentile(hi, 99) - 14))), [], 0
    while i < len(on):
        if on[i]:
            j = i
            while j + 1 < len(on) and on[j + 1:j + 7].any():
                j += 1
            z = np.flatnonzero(hi[i:j + 1] > hi[i:j + 1].max() - 13)
            if t[j] - t[i] >= .03:
                out.append((float(t[i + z[0]]), float(t[i + z[-1]])))
            i = j
        i += 1
    return out


def timed(words, old=None):
    """Words that nobody heard get a time too: their old one, moved like the nearest word that was heard; or else an equal share of the room between their neighbours."""
    sure = [i for i, w in enumerate(words) if w[1] is not None]
    for i, w in enumerate(words):
        if i in sure or not sure:
            continue
        if old:
            k = min(sure, key=lambda j: abs(j - i))
            w[1:] = [v + words[k][1] - old[k][1] for v in old[i][1:]]
        else:
            u, v = max((j for j in sure if j < i), default=None), min((j for j in sure if j > i), default=None)
            a, b = words[u][2] if u is not None else words[v][1] - .15 * v, words[v][1] if v is not None else words[u][2] + .15 * (len(words) - 1 - u)
            u, v = -1 if u is None else u, len(words) if v is None else v
            w[1:] = a + (b - a) * (i - u - 1) / (v - u - 1), a + (b - a) * (i - u) / (v - u - 1)
    return words


def on_the_wave(y, words):
    """Word times that fit the sound. A transcript is good inside a sentence, but late after a pause (it waits for the vowel) and late when a word begins with a hiss; a voice program is often late at the end.
    So: after a pause a word begins where the sound begins, before a pause it ends where the sound ends, and an s belongs to its word. y: the finished cut."""
    n, h = 480, 96
    e = np.maximum(level(y, n, h), level(np.diff(y, prepend=0.), n, h) + 12)                                         # the second one weighs a hiss
    t, end = (np.arange(len(e)) * h + n / 2) / RATE, len(y) / RATE - TAIL
    at = lambda s: int(np.clip(np.searchsorted(t, s), 0, len(t) - 1))
    loud, room = np.percentile(e, 95), np.percentile(e[e > -88], 3) if (e > -88).any() else -88
    holes, start = [], None
    for i, low in enumerate(np.r_[e < max(loud - 34, min(room + 8, loud - 20)), False]):                             # quiet, or only the noise of the room
        if low and start is None:
            start = i
        elif not low and start is not None:
            if t[i - 1] - t[start] >= .028:
                holes.append((t[start], t[i - 1]))
            start = None
    out = []
    for q, (w, a, b) in enumerate(words):
        if q == 0:
            i, top = at(LEAD - .01), e[at(max(0, a)):at(b) + 1].max() if at(b) > at(a) else e[at(a)]
            while i < at(a) and e[i] < top - 28:
                i += 1
            a = max(LEAD, t[i] - .01)
        else:
            soon, before = out[-1][1] + .05, words[q - 1][2]   # a short hole that lies inside the word before is the closed mouth of its d or t, no pause
            a = max(soon, next((z for u, z in reversed(holes) if soon < z and a - .17 <= z <= a + .06 and (before < z + .01 or z - u > .09)), a))
        out.append([w, a, b])
    for q, (w, a, b) in enumerate(out):
        then = out[q + 1][1] if q + 1 < len(out) else end
        hole = next((z for z, _ in holes if max(a + .05, b - .10) < z < then - .02), None)
        out[q][2] = max(a + .04, min(then, hole if hole is not None else then))
    air = hisses(y)
    for q in range(1, len(out)):
        w, (last, a0, b0) = bare(out[q][0]), out[q - 1]
        if not (re.match(r"s|f|ch|c[eiy]", w) or w.startswith("th") and w not in SOFT_TH):
            continue
        s = out[q][1]
        run = [r for r in air if r[0] < s - .02 and s - .07 <= r[1] <= s + .22 and s - r[0] < .30]
        if not run:
            continue
        a, b = run[-1]
        if re.search(r"(s|x|z|ce|se|sh|ch|f|ge|st)$", plain(last)) and b0 > a + .02:                                 # "is so": they share it
            a = (a + min(b, s)) / 2
        if a > s - .02:
            continue
        out[q][1], out[q - 1][2] = a, min(b0, a)
        if a - a0 < .08:                                       # the little word in front was pushed away: it lies before the hiss
            out[q - 1][1] = max(out[q - 2][1] + .08 if q > 1 else LEAD, a - max(.10, .05 * len(plain(last))))
            if q > 1:
                out[q - 2][2] = min(out[q - 2][2], out[q - 1][1])
    return [[w, round(float(a), 3), round(float(max(b, a + .01)), 3)] for w, a, b in out]


def by_hand(words, line):
    """The times that a person has set in the sheet win."""
    for part, (a, b) in (line.get("times") or {}).items():
        k = next((k for k, w in enumerate(words) if plain(w[0]) == plain(part)), None)
        if k is None:
            raise Wrong(f"{line['id']}: \"times\" names a word that is not in the line: {part}")
        words[k][1:] = [round(float(a), 3) if a is not None else words[k][1], round(float(b), 3) if b is not None else words[k][2]]
        if not 0 <= words[k][1] < words[k][2]:
            raise Wrong(f"{line['id']}: \"times\" lets {part} end at {words[k][2]} s, but it begins at {words[k][1]} s")
        if k:
            words[k - 1][2] = min(words[k - 1][2], words[k][1])
        if k + 1 < len(words):
            words[k + 1][1] = max(words[k + 1][1], words[k][2])
    return words


# -------------------------------------------------------------------- one loudness
def peaks(y):
    """The highest point of every millisecond, also between two samples."""
    w = RATE // 1000
    n = -(-len(y) // w)
    high = np.abs(resample_poly(y, 4, 1))[:n * w * 4]
    return np.pad(high, (0, n * w * 4 - len(high))).reshape(n, -1).max(1)


def press(y, high, up, back):
    """y louder by `up` dB, its peaks held under TOP. The strength goes down 4 ms before a peak comes and is back after it in `back` seconds.
    (The one of the film, night/sound.py, is slower: it holds a whole mix.) -> sound, dB taken"""
    w, gain = RATE // 1000, 10 ** (up / 20)
    need = 20 * np.log10(np.minimum(1, 10 ** (TOP / 20) / np.maximum(high * gain, 1e-9)))
    if need.min() > -1e-6:
        return y * gain, 0.
    need, back, v = minimum_filter1d(need, 9), np.exp(-.001 / back), 0.
    for i in range(len(need)):
        need[i] = v = min(need[i], v * back)
    round_ = np.hanning(7)[1:-1]
    g = np.interp(np.arange(len(y)), (np.arange(len(need)) + .5) * w, np.convolve(np.pad(need, 2, mode="edge"), round_ / round_.sum(), "valid"))
    return y * gain * 10 ** (g / 20), float(-g.min())


def bring(y, want, most=PRESS):
    """To the wanted loudness, with no peak pressed down by more than `most` dB. One hard peak must not hold down the vowel after it: then a quicker way back is tried. -> sound, dB taken"""
    best, high, now = None, peaks(y), loudness(y)
    for back in (.06, .03, .015):
        up = want - now
        for _ in range(9):
            z, less = press(y, high, up, back)
            if less > most:
                up -= max(.1, less - most)
                continue
            off = want - loudness(z)
            if best is None or abs(off) < abs(best[2]) - .05:
                best = z, less, off
            if abs(off) < .1 or less > most - .1 and off > 0:
                break
            up += off
        if best and abs(best[2]) < .3:
            break
    return best[0], best[1]


def cut_out(line, place, words=None):
    """One line out of its take. words: better word times, in seconds inside the finished file. -> sound, words, what is to be said about it"""
    said, (_, T, *span) = [], place
    a, b, before, after = T.edges(*span)
    i, j, lead, tail, edge = int(round(a * RATE)), int(round(b * RATE)), int(LEAD * RATE), int(TAIL * RATE), int(FADE * RATE)
    room = [int(np.clip(r, 0, most)) for r, most in ((int((a - before) * RATE) - edge, min(lead, i)), (int((after - b) * RATE) - edge, min(tail, len(T.x) - j)))]
    if min(a - before if span[0] else 9, after - b if span[1] + 1 < len(T.words) else 9) < .015:
        said.append("there is no pause between it and its neighbour in the take: listen to the edge")
    x = np.zeros(lead + j - i + tail)
    x[lead - room[0]:lead + j - i + room[1]] = soft(T.x[i - room[0]:j + room[1]], FADE, FADE)
    in_take = T.words[span[0]:span[1] + 1]
    if span not in map(list, Sheet.spans(T, line)):
        said.append("the take does not have it word for word: " + "; ".join(compare(spoken(line), in_take)[1]))
    given = words or timed(compare(spoken(line), [[w, max(LEAD, p - a + LEAD), min(len(x) / RATE - TAIL, q - a + LEAD)] for w, p, q in in_take])[0])
    words = on_the_wave(x, given)
    for part, dB in (line.get("ride") or {}).items():
        want, have = [plain(w) for w in tokens(part)], [plain(w[0]) for w in words]
        k = next((k for k in range(len(have)) if have[k:k + len(want)] == want), None)
        if k is None:
            raise Wrong(f"{line['id']}: \"ride\" names words that are not in the line: {part}")
        z = k + len(want) - 1
        gaps = [(words[q][2], words[q + 1][1]) for q in (k - 1, z) if 0 <= q < len(words) - 1]
        if any(v - u < .04 for u, v in gaps):
            said.append(f"no pause beside \"{part}\", so its loudness changes inside the sound")
        t, up = np.arange(len(x)) / RATE, np.ones(len(x))
        up = np.clip((t - sum(gaps[0]) / 2) / .02 + .5, 0, 1) if k else up
        up = np.minimum(up, np.clip((sum(gaps[-1]) / 2 - t) / .02 + .5, 0, 1)) if z + 1 < len(words) else up
        x = x * 10 ** (dB * up / 20)
    y, less = bring(x, line.get("loud", LOUD), line.get("press", PRESS))
    words = by_hand(on_the_wave(y, given), line)               # once more, on the finished sound
    short = line.get("loud", LOUD) - loudness(y)
    if short > 1:
        said.append(f"{short:.1f} dB quieter than wanted, because one peak is very high. If it is too soft beside the others: \"press\": {np.ceil(less + short + .5):.0f}")
    if not T.timed:
        said.append("no word times beside the take: they are only guessed from the letters")
    return y, words, said


# -------------------------------------------------------------------- the sheet
class Sheet:
    def __init__(self, file, only=()):
        self.file = Path(file)
        if not self.file.is_file():
            raise Wrong(f"there is no {file}")
        try:
            d = json.loads(self.file.read_text(encoding="utf-8"))
        except ValueError as e:
            raise Wrong(f"{file} is no JSON: {e}") from None
        if not isinstance(d, dict) or not d.get("lines"):
            raise Wrong(f"{file} has no \"lines\". The form stands at the top of voice.py")
        home, self.d = self.file.resolve().parent, d
        self.raw, self.out, self.all = home / d.get("raw", "voice/raw"), home / d.get("out", "voice"), d["lines"]
        ids = [q.get("id") for q in self.all]
        if None in ids or len(set(ids)) < len(ids) or any("text" not in q for q in self.all):
            raise Wrong("every line needs a text and an id of its own")
        if set(only) - set(ids):
            raise Wrong(f"there is no line {', '.join(sorted(set(only) - set(ids)))}")
        self.lines, self.files, self.loaded, self.measured = [q for q in self.all if not only or q["id"] in only], {}, {}, {}
        for f in sorted(self.raw.glob("*")) if self.raw.is_dir() else ():
            if f.suffix.lower() in ENDINGS:
                self.files[f.stem] = f
        if not self.files:
            raise Wrong(f"there is no take in {self.raw}")
        if self.raw.resolve() == self.out.resolve():
            raise Wrong('"raw" and "out" are the same folder. The takes must stay as they are: give the finished lines another one')

    def save(self, file, rows):
        """This sheet's lines in their order. What another sheet has written into the same file stays."""
        ids = [q["id"] for q in self.all]
        rows = {**{k: v for k, v in rows.items() if k not in ids}, **{k: rows[k] for k in ids if k in rows}}
        file.write_text("{\n" + ",\n".join(f" {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}" for k, v in rows.items()) + "\n}\n", encoding="utf-8")

    def take(self, name):
        if name not in self.files:
            raise Wrong(f"there is no take {name} in {self.raw}")
        if name not in self.loaded:
            self.loaded[name] = Take(self.files[name])
        return self.loaded[name]

    @staticmethod
    def spans(T, line):
        return T.find(spoken(line)) or T.find(line["text"])

    def places(self, T, line, almost=False):
        """[(name, take, first word, last word)] for every time the line is said in the take: "monday", "monday#2".
        Not where it is only a piece of a longer line of the sheet: "So, yeah" in "So, yeah, here we are"."""
        if not T.timed and re.match(re.escape(line["id"]) + r"(?![\w])", T.name):
            T.words = T.guess(spoken(line))
        n = len(tokens(spoken(line)))
        taken = [q for o in self.all if o is not line and (almost or len(tokens(spoken(o))) > n) for q in self.spans(T, o)]
        found = [(i, j) for i, j in (T.near(spoken(line)) if almost else self.spans(T, line)) if not any(i <= b and a <= j if almost else a <= i and j <= b for a, b in taken)]
        return [(T.name + (f"#{k}" if k > 1 else ""), T, i, j) for k, (i, j) in enumerate(found, 1)]

    def everywhere(self, line):
        """The line in every take. Only if nobody says it word for word, also where it is almost the same."""
        return [q for T in map(self.take, self.files) for q in self.places(T, line)] or [q for T in map(self.take, self.files) for q in self.places(T, line, True)]

    def numbers(self, place, line):
        k = place[0], line["id"]
        if k not in self.measured:
            self.measured[k] = measure(place[1], *place[1].edges(*place[2:])[:2], spoken(line))
        return self.measured[k]

    @cached_property
    def ruler(self):
        def judged(name):
            """The words that the client judged: the lines of the sheet that lie in this take, without the run-up. A take without word times counts whole."""
            T = self.take(name)
            if not T.pieces:
                raise Wrong(f"the take {name} is silent")
            spans = [q for line in self.all for q in self.spans(T, line)] if T.timed else []
            if not spans:
                return measure(T, T.t[T.pieces[0][0]], T.t[T.pieces[-1][1]])
            i, j = min(q[0] for q in spans), max(q[1] for q in spans)
            return measure(T, *T.edges(i, j)[:2], " ".join(w[0] for w in T.words[i:j + 1]))
        return Ruler([judged(q) for q in self.d.get("like", ())], [judged(q) for q in self.d.get("not like", ())])

    def choose(self, line):
        """(place, was it decided?)"""
        name = line.get("take")
        if name:
            T = self.take(name if name in self.files else re.sub(r"#\d+$", "", name))
            place = next((q for q in self.places(T, line) + self.places(T, line, True) if q[0] == name), None)
            if place is None:
                others = ", ".join(q[0] for q in self.everywhere(line))
                raise Wrong(f"{line['id']}: its words are not in the take {name}" + (f", but in {others}" if others else ""))
            return place, True
        found = self.everywhere(line)
        if not found:
            raise Wrong(f"{line['id']}: no take has these words: {spoken(line)}")
        return min(found, key=lambda q: worse(self.numbers(q, line), self.ruler)), False

    def chosen(self, line):
        return line.get("take") or self.choose(line)[0][0]


def show(q, ruler=None):
    r = ruler(q) if ruler else None
    return f"{q['sec']:6.2f} s  " + (f"{q['pitch']:4.0f} Hz" if q["pitch"] else "whisper") + f"  melody {q['melody']:4.1f}  end {q['end']:+5.1f}  " + (f"{q['pace']:4.1f} syll/s  " if q["pace"] else "") + \
        f"pause {q['pause']:4.2f}  effort {q['effort']:+4.0f}  {q['loud']:6.1f} LUFS" + (f"  ruler {r:4.1f}" if r is not None else "") + "".join(f"  {w}" for w in flags(q))


def write(file, y):
    with wave.open(str(file), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((np.clip(y, -1, 1) * 32767).round().astype("<i2").tobytes())


def read(file):
    return json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}


def pictures(folder, rows):
    """Eight lines on a sheet: pitch upward, dark is loud, a red line where a word begins, an orange mark where it ends."""
    import cv2
    from night.soundtest import spectrum
    wide, tall, files = 1560, 130, []
    for n in range(0, len(rows), 8):
        strips = []
        for name, y, words in rows[n:n + 8]:
            im = np.full((tall + 22, wide, 3), 255, "u1")
            im[:tall] = spectrum(y, wide, tall, 70, 11000)[:, :, None]
            for w, a, b in words:
                p, q = (min(wide - 2, int(s * RATE / len(y) * wide)) for s in (a, b))
                cv2.line(im, (p, 0), (p, tall + 4), (0, 0, 220), 1)
                cv2.line(im, (q, tall - 14), (q, tall), (0, 140, 240), 2)
                cv2.putText(im, w.encode("ascii", "replace").decode(), (p + 3, tall + 15), cv2.FONT_HERSHEY_SIMPLEX, .42, (0, 0, 190), 1, cv2.LINE_AA)
            cv2.putText(im, f"{name}  {len(y) / RATE:.2f} s", (5, 13), cv2.FONT_HERSHEY_SIMPLEX, .42, (0, 110, 0), 1, cv2.LINE_AA)
            strips.append(im)
        files.append(folder / f"look-{n // 8 + 1}.png")
        cv2.imwrite(str(files[-1]), np.vstack(strips))
    return files


# -------------------------------------------------------------------- the commands
UNHEARD = "This cannot tell: whether a line is funny, warm or true, whether it sounds like the person, and whether something clicks. Somebody has to listen. "


def answer(look):
    return f"LOOK: {len(look)} thing{'s' if len(look) > 1 else ''} to look at.\n" + "".join(f"  {q}\n" for q in look) if look else "OK: "


def do_measure(args):
    if not args:
        raise Wrong("say what to measure: sounds, or a sheet")
    if Path(args[0]).suffix.lower() != ".json":
        for f in args:
            T = Take(f)
            if not T.pieces:
                print(f"{T.name:16s} silent")
                continue
            print(f"{T.name:16s}", show(measure(T, T.t[T.pieces[0][0]], T.t[T.pieces[-1][1]], " ".join(w[0] for w in T.words))))
        print("OK: " + UNHEARD)
        return 0
    s = Sheet(args[0], args[1:])
    print(s.ruler.say())
    todo = 0
    for line in s.lines:
        place, decided = s.choose(line)
        todo += not decided
        print(f"{line['id']}  \"{line['text']}\"")
        for q in s.everywhere(line):
            print(("  > " if decided else "  ? ") if q[0] == place[0] else "    ", f"{q[0]:14s}", show(s.numbers(q, line), s.ruler))
    print((f"LOOK: {todo} of {len(s.lines)} lines have no \"take\" yet. The ? marks a proposal." if todo else "OK: every line has its take (>).") +
          "\n" + UNHEARD + "A low number is not yet a good reading. A take that the client has approved stays, whatever stands here.")
    return 1 if todo else 0


def do_cut(args):
    if not args:
        raise Wrong("which sheet?")
    s = Sheet(args[0], args[1:])
    s.out.mkdir(parents=True, exist_ok=True)
    words, better, rows, look, proposed = read(s.out / "words.json"), read(s.out / "heard.json"), [], [], []
    for line in s.lines:
        place, decided = s.choose(line)
        known = better.get(line["id"], {})
        same = known.get("take") == place[0] and [plain(q[0]) for q in known["words"]] == [plain(q) for q in tokens(spoken(line))]
        y, w, said = cut_out(line, place, known["words"] if same else None)
        write(s.out / f"{line['id']}.wav", y)
        words[line["id"]] = w
        rows.append((line["id"], y, w))
        look += [f"{line['id']}: {q}" for q in said]
        proposed += [] if decided else [line["id"]]
        print(f"{line['id']}  {place[0]:14s} {len(y) / RATE:5.2f} s = {int(np.ceil(len(y) / RATE * 24)):4d} pictures  {loudness(y):6.1f} LUFS  peak {peak(y):5.1f}  {line['text'][:60]}")
    s.save(s.out / "words.json", words)
    sheets = pictures(s.out, rows)
    if proposed:
        look.append(f"no take was chosen for {', '.join(proposed)}: these are proposals (measure SHEET shows why)")
    print(answer(look) + f"{len(rows)} lines in {s.out}, and the time of every word in words.json.")
    print(f"Open {', '.join(q.name for q in sheets)}: is a word cut off at its beginning or end, does a red line stand where each word begins?")
    print(UNHEARD + "A breath that is loud can look like a word.")
    return 1 if look else 0


def do_reel(args):
    if len(args) != 2:
        raise Wrong("a sheet, and a folder for the files")
    s, folder = Sheet(args[0]), Path(args[1])
    folder.mkdir(parents=True, exist_ok=True)
    told, before = {}, read(folder / "reel.json")
    for scene in dict.fromkeys(str(q.get("scene", 1)) for q in s.all):
        parts, at, places = [np.zeros(RATE // 4)], .25, []
        lines = [q for q in s.all if str(q.get("scene", 1)) == scene]
        for line in lines:
            f = s.out / f"{line['id']}.wav"
            if not f.exists():
                raise Wrong(f"{f} is not there yet. First: voice.py cut {args[0]}")
            y = sound(f)
            pause = np.zeros(int((float(np.clip(line.get("after", .75), .6, 1.2)) - LEAD - TAIL) * RATE))
            places.append(dict(id=line["id"], at=round(at, 3), to=round(at + len(y) / RATE, 3), take=s.chosen(line), text=line["text"]))
            parts += [y, pause]
            at += (len(y) + len(pause)) / RATE
        y, name = np.concatenate(parts), f"scene-{scene}"
        mark, old = zlib.crc32((y * 32767).round().astype("<i2").tobytes()), before.get(name, {})
        if old.get("mark") == mark and (folder / old["file"]).exists():
            file = old["file"]                                 # the same sound: the file stays, and so its transcript stays good
        else:
            file = f"{name}.wav"
            write(folder / file, y)
            if not subprocess.run([FF, "-v", "error", "-y", "-i", str(folder / file), "-ar", "44100", "-c:a", "libmp3lame", "-b:a", "96k", str(folder / f"{name}.mp3")], capture_output=True).returncode:
                (folder / file).unlink()
                file = f"{name}.mp3"
        told[name] = dict(file=file, seconds=round(len(y) / RATE, 2), mark=mark, lines=places)
        print(f"{file}  {len(y) / RATE:6.2f} s, {len(lines)} lines")
    (folder / "reel.json").write_text(json.dumps(told, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"OK: {len(told)} files for {len(s.all)} lines, the place of each line in reel.json.\nThis cannot tell: whether it is good. It is there so that somebody listens.")
    return 0


def do_heard(args):
    if len(args) != 2:
        raise Wrong("a sheet, and the folder with the reels and their transcripts")
    s, folder = Sheet(args[0]), Path(args[1])
    told = read(folder / "reel.json")
    if not told:
        raise Wrong(f"there is no reel.json in {folder}. First: voice.py reel {args[0]} {folder}")
    known, words, look, n, lines = read(s.out / "heard.json"), read(s.out / "words.json"), [], 0, {q["id"]: q for q in s.all}
    for name, reel in told.items():
        f, played = folder / f"{name}.json", folder / reel["file"]
        if not f.exists() or played.exists() and f.stat().st_mtime < played.stat().st_mtime - 2:
            look.append(f"{reel['file']} has " + ("no transcript" if not f.exists() else "changed since its transcript was made, so the times are wrong: it needs a new") + f" {f.name}")
            continue
        heard = word_list(json.loads(f.read_text(encoding="utf-8")))
        for q in reel["lines"]:
            if q["id"] not in lines:
                continue
            line, y = lines[q["id"]], sound(s.out / f"{q['id']}.wav")
            if s.chosen(line) != q["take"] or abs(len(y) / RATE - q["to"] + q["at"]) > .01:
                look.append(f"{q['id']} was cut again after the reel was made. Make the reel again, and the transcript of its scene")
                continue
            here = [[w, a - q["at"], b - q["at"]] for w, a, b in heard if q["at"] - .15 <= (a + b) / 2 <= q["to"] + .15]
            got, other = compare(spoken(line), here)
            n += 1
            look += [f"{q['id']}: {v}" for v in other]
            old = words.get(q["id"]) or []
            if len(old) == len(got) and any(w[1] is not None for w in got):
                got = [[w, *(round(float(np.clip(v, LEAD, len(y) / RATE - TAIL)), 3) for v in (a, b))] for w, a, b in timed(got, old)]
                known[q["id"]], words[q["id"]] = dict(take=q["take"], words=got), by_hand(on_the_wave(y, got), line)
    s.save(s.out / "heard.json", known)
    s.save(s.out / "words.json", words)
    print(answer(look) + f"{n} lines compared, their word times are in words.json now.")
    print("This cannot tell: whether the voice or the transcript is wrong. A transcript writes what it expects: names, slang and words that run together are often misheard. Listen to the places it names.")
    return 1 if look else 0


def main(args):
    todo = dict(measure=do_measure, cut=do_cut, reel=do_reel, heard=do_heard)
    if not args or args[0] not in todo:
        print(__doc__)
        return 2 if args and args[0] not in ("help", "-h", "--help") else 0
    try:
        return todo[args[0]](args[1:])
    except Wrong as e:
        print(f"CANNOT RUN: {e}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
