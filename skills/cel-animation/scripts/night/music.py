"""Music by mood and length. Few notes, plain chords, melodies of our own, two to four instruments made by code.

A piece is cut to the picture: between its beginning, every hit and its end lie whole beats, so the first beat of a bar falls exactly on each of these pictures
(the speed gives way a little). A hit is an arrival: the harmony comes home there, and the instruments change. While somebody speaks the melody holds back.

All tunes are written in C or A minor, as note:beats, and moved to the key of the mood. The last bar of a tune is always the arrival.

Twelve moods more are for a cartoon (CARTOON): a small orchestra that acts with the picture, all of them with ONE tune, the film's own (FILM/sounds/theme.json) or the kit's. They live in cartoon.py, their players in orchestra.py.

All of this is computed, and one hears it. For the film itself let real instruments play (players.py), or an orchestra: what lies as FILM/sounds/music/NAME.wav is asked for by its name, like a mood."""
import hashlib
import json
import os
import re
from pathlib import Path

import numpy as np

from .waves import F, RATE, T, TAU, band, chance, db, echo, energy, lay, line, lufs, noise, one, pan, reed, ring, size, soft, stereo, thump, through, tick

KIND = {"": (0, 4, 7), "m": (0, 3, 7), "7": (0, 4, 7, 10), "m7": (0, 3, 7, 10), "maj7": (0, 4, 7, 11), "6": (0, 4, 7, 9), "m6": (0, 3, 7, 9), "sus4": (0, 5, 7), "add9": (0, 4, 7, 14), "madd9": (0, 3, 7, 14), "dim7": (0, 3, 6, 9), "dim": (0, 3, 6), "m7b5": (0, 3, 6, 10), "aug": (0, 4, 8), "5": (0, 7)}
STEP = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)

# mood: speed (quarters in a minute), beats in a bar, key (half tones over C), loudness beside the voices when nobody speaks (dB), swing, tunes: (chords, melody), eight bars each
MOODS = dict(
    warm=dict(speed=76, beats=4, key=5, level=-7, swing=.0, tunes=[
        ("C | Am7 | Fmaj7 | G | C/E | Fmaj7 | Dm7 G7 | C",
         "E4:1 G4:.5 A4:.5 C5:2 | B4:1 G4:1 E4:2 | F4:1 A4:.5 B4:.5 C5:1 E5:1 | D5:3 -:1 | E5:1.5 D5:.5 C5:1 G4:1 | A4:1.5 B4:.5 C5:2 | A4:1 F4:1 G4:1 B4:1 | C5:4"),
        ("Fmaj7 | C/E | Dm7 | Em7 | Fmaj7 | G/F | Dm7 G7 | C",
         "-:1 C5:1 E5:1 F5:1 | E5:2 C5:2 | -:1 A4:1 C5:1 D5:1 | B4:3 -:1 | -:1 A4:.5 C5:.5 E5:1.5 G5:.5 | F5:1 D5:1 B4:2 | C5:1 A4:1 B4:.5 D5:.5 G4:1 | C5:4")]),
    curious=dict(speed=104, beats=4, key=2, level=-8, swing=.0, tunes=[
        ("Am | Am/G | Dm6/F | E7 | Am | Dm | Bm7b5 E7 | Am",
         "A4:.5 -:.5 C5:.5 B4:.5 E5:1 -:1 | -:1 E5:.5 D5:.5 C5:.5 -:.5 G4:1 | F4:.5 -:.5 A4:.5 B4:.5 D5:1 -:1 | -:1 D5:.5 C5:.5 B4:.5 -:.5 G#4:1 | A4:.5 -:.5 C5:.5 B4:.5 E5:1 -:.5 F5:.5 | F5:.5 E5:.5 D5:.5 -:.5 A4:1 -:1 | B4:.5 -:.5 D5:.5 -:.5 G#4:.5 -:.5 B4:1 | A4:1 -:3"),
        ("Am | F6 | Am/E | E7 | Dm | Am/C | Bm7b5 E7 | Am",
         "-:.5 E4:.5 A4:.5 -:.5 B4:.5 C5:.5 -:1 | -:.5 F4:.5 C5:.5 -:.5 D5:.5 C5:.5 -:1 | -:.5 E4:.5 A4:.5 -:.5 C5:.5 E5:.5 -:1 | D5:.5 B4:.5 G#4:1 -:2 | -:.5 F4:.5 A4:.5 -:.5 D5:.5 F5:.5 -:1 | E5:.5 C5:.5 A4:1 -:2 | D5:.5 -:.5 B4:.5 -:.5 E5:.5 D5:.5 G#4:1 | A4:1 -:3")]),
    tense=dict(speed=88, beats=4, key=2, level=-9, swing=.0, tunes=[
        ("Am | Am | Fmaj7/A | Dm6/A | Am | F | E7sus4 E7 | Am",
         "-:4 | -:2 E5:2 | -:4 | F5:3 E5:1 | -:4 | -:2 C5:1 B4:1 | -:1 A4:1 G#4:2 | A4:4")]),
    sad=dict(speed=63, beats=4, key=3, level=-7, swing=.0, tunes=[
        ("Am | F | C/G | G | Am | Dm7 | Am/E E7 | Am",
         "E5:2.5 D5:.5 C5:1 | A4:3 -:1 | G4:1 C5:1 E5:2 | D5:3 -:1 | C5:2 B4:1 A4:1 | F4:2 A4:1 D5:1 | C5:2 B4:2 | A4:4"),
        ("Fmaj7 | G6 | Em7 | Am | Dm7 | Am/C | Bm7b5 E7 | Am",
         "-:1 A4:1 C5:1 E5:1 | D5:2 B4:2 | -:1 G4:1 B4:1 D5:1 | C5:3 -:1 | -:1 F4:1 A4:1 C5:1 | B4:1 A4:3 | D5:2 G#4:2 | A4:4")]),
    comic=dict(speed=120, beats=4, key=5, level=-7, swing=.10, tunes=[
        ("C | A7 | Dm7 | G7 | C | F Fm | C/G G7 | C",
         "G4:.5 -:.5 F#4:.5 G4:.5 E5:1 -:1 | C#5:.5 -:.5 C5:.5 C#5:.5 A4:1 -:1 | F5:.5 E5:.5 D5:.5 -:.5 A4:.5 -:.5 F4:1 | -:1 B4:.5 A4:.5 G4:1 -:1 | G4:.5 -:.5 F#4:.5 G4:.5 C5:.5 -:.5 E5:1 | F5:.5 -:.5 A4:.5 -:.5 G#4:.5 -:.5 F5:1 | E5:.5 D#5:.5 E5:.5 C5:.5 B4:.5 -:.5 D5:1 | C5:.5 -:3.5"),
        ("C | C#dim7 | Dm7 | G7 | Em7 | A7 | Dm7 G7 | C",
         "-:.5 E5:.5 -:.5 D5:.5 C5:.5 -:.5 G4:1 | -:.5 G4:.5 A#4:.5 -:.5 E5:1 -:1 | -:.5 F5:.5 -:.5 E5:.5 D5:.5 -:.5 A4:1 | G4:.5 A4:.5 B4:.5 -:.5 D5:1 -:1 | -:.5 G5:.5 -:.5 F#5:.5 G5:.5 -:.5 E5:1 | C#5:.5 -:.5 E5:.5 -:.5 A4:1 -:1 | F5:.5 D5:.5 A4:.5 -:.5 B4:.5 A4:.5 G4:.5 B4:.5 | C5:.5 -:3.5")]),
    chase=dict(speed=152, beats=4, key=2, level=-4, swing=.0, tunes=[
        ("Am | Am | F | G | Am | Dm | F E7 | Am",
         "A4:1.5 C5:.5 E5:2 | D5:1 C5:1 B4:1 A4:1 | C5:3 A4:1 | B4:2 D5:2 | E5:1.5 F5:.5 E5:1 C5:1 | D5:2 A4:2 | C5:2 B4:2 | A4:4"),
        ("Am | C | G | Dm | Am | F | Bm7b5 E7 | Am",
         "-:4 | E5:3 D5:1 | B4:3 G4:1 | A4:2 F4:2 | -:2 A4:1 B4:1 | C5:3 A4:1 | D5:1 C5:1 B4:1 G#4:1 | A4:4")]),
    wonder=dict(speed=72, beats=4, key=2, level=-8, swing=.0, tunes=[
        ("Cadd9 | D/C | Cadd9 | D/C | Em7 | Am7 | F Gsus4 | Cadd9",
         "G5:3 E5:1 | F#5:2 D5:2 | E5:1 G5:1 B5:2 | A5:3 -:1 | B5:1.5 A5:.5 G5:1 D5:1 | E5:2 C5:2 | F5:1 A5:1 G5:2 | G5:4"),
        ("Am7 | Fmaj7 | Cadd9 | G | Am7 | D/F# | F G | Cadd9",
         "-:1 E5:1 G5:1 A5:1 | A5:2 E5:2 | -:1 D5:1 E5:1 G5:1 | B4:3 -:1 | -:1 C5:1 E5:1 G5:1 | F#5:2 A5:2 | A5:1 F5:1 D5:2 | E5:4")]),
    titles=dict(speed=96, beats=4, key=7, level=-2, swing=.06, tunes=[
        ("C | G/B | Am7 | F | C/E | F | Dm7 G7 | C",
         "C5:1.5 D5:.5 E5:1 G5:1 | D5:2 B4:1 G4:1 | A4:1 C5:1 E5:1.5 D5:.5 | C5:3 -:1 | G5:1.5 F5:.5 E5:1 C5:1 | A4:1 C5:1 F5:2 | E5:1 D5:1 B4:1 D5:1 | C5:4"),
        ("Am7 | Em7 | F | C | Am7 | D7 | F G7 | C",
         "-:1 A4:.5 C5:.5 E5:1 A5:1 | G5:2 E5:2 | -:1 F5:.5 E5:.5 C5:1 A4:1 | G4:3 -:1 | -:1 A4:.5 C5:.5 E5:1 G5:1 | F#5:1.5 E5:.5 D5:2 | C5:1 A4:1 B4:1 D5:1 | C5:4")]),
)
# the orchestra of cartoon.py: how loud beside the voices when nobody speaks (dB); what the numbers in "hits" may be called there
CARTOON = dict(fanfare=2, stroll=-4, shabby=-6, scribble=-2, shock=2, gallop=-2, puzzle=-9, clockwork=-6, grand=1, thoughtful=-7, startup=1, iris=1)
MOODS.update({k: dict(level=v) for k, v in CARTOON.items()})
CALLS = "hush stop go hit pass flag".split()
SAME = dict(sting="shock", stab="shock", factory="clockwork", swing="stroll", happy="warm", tender="warm", love="warm", calm="warm", mystery="curious", sneaky="curious", secret="curious", question="curious", danger="tense", suspense="tense", fear="tense", dark="tense", grief="sad", farewell="sad", melancholy="sad", funny="comic",
            joke="comic", silly="comic", action="chase", run="chase", fight="chase", magic="wonder", space="wonder", snow="wonder", dream="wonder", end="titles", credits="titles", song="titles", opening="titles")
WORDS = dict(radio="from a small loudspeaker, heard in the place", alone="one instrument", thin="no drums, no pad", slow="slower", quick="quicker", second="begins with the other tune", high="higher", low="lower")


class Unknown(Exception):
    """A mood or a word that the kit does not have."""


def own(home, name):
    """A piece that somebody has played for this film: FILM/sounds/music/NAME.wav, or None. Beside it may lie NAME-under.wav, the same without its tune, for under a voice. players.py writes both, and a recording by somebody else takes the same place."""
    f = Path(home or "/nowhere") / "sounds" / "music" / f"{name}.wav"
    return f if f.is_file() else None


def misfit(home, name, sec, hits=(), frame=1 / 24):
    """Does the recording still fit its row in the storyboard? None, or a sentence. Only players.py writes down for which length and which hits it has played."""
    f = own(home, name)
    note = f and f.with_suffix(".json")
    if not note or not note.exists():
        return None
    q = json.loads(note.read_text(encoding="utf-8"))
    here = [round(float(h[0] if isinstance(h, (list, tuple)) else h), 2) for h in hits]
    if abs(q.get("sec", sec) - sec) < 1.6 * frame and (len(here) == len(q.get("hits", here)) and all(abs(a - b) < 1.1 * frame for a, b in zip(here, q.get("hits", here)))):
        return None
    return f"{name} was played for {q['sec']:.2f} s with the hits {[round(h, 2) for h in q.get('hits', ())]}, the storyboard now wants {sec:.2f} s and {here}: players.py fit FILM {name}"


def level_of(name, home=None):
    """How loud a piece is beside the voices when nobody speaks (dB). A recording is as loud as its file."""
    return 0 if own(home, name) else MOODS[mood_of(name)]["level"]


def mood_of(name, home=None):
    """The name of a mood, or of a recording of the film."""
    if own(home, name):
        return str(name)
    q = str(name).lower().replace("end titles", "titles")
    q = q if q in MOODS else SAME.get(q)
    if not q:
        raise Unknown(f"there is no music {name!r}. There are: {', '.join(MOODS)}. A piece of the film's own is a file FILM/sounds/music/{name}.wav (players.py)")
    return q


def hit_of(name, what, home=None):
    """What begins on a hit, checked: nothing (None), "hush", or another mood; for a mood of the cartoon one of CALLS. In a recording everything has been played already."""
    if own(home, name):
        return what
    mood = mood_of(name)
    if mood in CARTOON:
        if what not in (None, "", *CALLS):
            raise Unknown(f"{mood} does not know the hit {what!r}. It knows: {', '.join(CALLS)}. Another mood gets a music row of its own")
        return what
    if what in (None, "hush"):
        return what
    if mood_of(what) in CARTOON:
        raise Unknown(f"{what} is played by the orchestra of the cartoon and cannot begin in the middle of {mood}: give it a music row of its own")
    return mood_of(what)


# -------------------------------------------------------------------- notes
def pitch(name):
    m = re.fullmatch(r"([A-G])([#b]?)(\d)", name)
    return 12 * (int(m[3]) + 1) + STEP[m[1]] + dict(zip("#b", (1, -1))).get(m[2], 0)


def tune(text):
    """Bars of [(beat, pitch or None, beats)]."""
    out = []
    for bar in text.split("|"):
        at, row = 0., []
        for q in bar.split():
            n, long = q.split(":")
            row.append((at, None if n == "-" else pitch(n), float(long)))
            at += float(long)
        out.append(row)
    return out


def chord(text):
    """(bass, notes) as half tones over C."""
    name, _, under = text.partition("/")
    m = re.fullmatch(r"([A-G])([#b]?)(.*)", name)
    if m[3] == "7sus4":
        kind = (0, 5, 7, 10)
    else:
        kind = KIND[m[3]]
    root = STEP[m[1]] + dict(zip("#b", (1, -1))).get(m[2], 0)
    low = root if not under else STEP[under[0]] + (1 if under[1:] == "#" else 0)
    return low % 12, [(root + k) % 12 for k in kind]


def bars_of(text):
    """For each bar the chords: [(beat, chord)]."""
    return [[(i * 4 / len(q.split()), chord(c)) for i, c in enumerate(q.split())] for q in text.split("|")]


def voicing(notes, middle):
    """The notes of a chord near a middle pitch, close together."""
    return sorted(min((n + 12 * o for o in range(2, 9)), key=lambda p: abs(p - middle - (i - 1) * 2.5)) for i, n in enumerate(notes[:4]))


hz = lambda m: 440 * 2 ** ((m - 69) / 12)


# -------------------------------------------------------------------- instruments. Each gives a sound for (pitch, strength 0...1, seconds)
def piano(m, k, d):
    """A piano with felt between hammer and string."""
    f = hz(m)
    long = float(np.clip(9 * (262 / f) ** .55, 1.6, 14))
    d = min(d + .12, long, 7.)
    t = T(d)
    y = np.zeros(len(t))
    stiff = 2.5e-4 * (f / 262) ** 1.4
    for h in range(1, 19):
        p = h * f * np.sqrt(1 + stiff * h * h)
        if p > 8500:
            break
        a = abs(np.sin(np.pi * h / 7.3)) / h ** .9 * np.exp(-p / (900 + 2600 * k))
        q = long / (1 + .28 * (h - 1))
        n = min(len(t), size(q * .8))
        v = t[:n]
        y[:n] += a * (.62 * np.exp(-6.91 * v / (.38 * q)) + .38 * np.exp(-6.91 * v / q)) * (np.sin(TAU * p * v) + .6 * np.sin(TAU * p * 1.0007 * v + .5))
    felt = band(noise(chance("felt", m), .05), 180, 1500) * np.exp(-T(.05) / .010)
    y[:len(felt)] += .10 * np.abs(y).max() * one(felt)[:len(y)]
    y *= 1 - np.exp(-t / (.0035 - .0015 * k))
    return soft(y, .0002, .11) * k


def pizz(m, k, d):
    """A string that is plucked with the finger."""
    f = hz(m)
    r = chance("pizz", m)
    h = np.arange(1, 13)
    y = ring(1.1, h * f * (1 + 1.2e-4 * h * h), np.clip(1.25 * (220 / f) ** .45, .35, 1.6) / h ** .75, np.abs(np.sin(np.pi * h * .19)) / h ** 1.15 * np.exp(-h * f / 5200), r, .0011)
    y = y + .30 * np.abs(y).max() * one(through(tick(r, 1.1, 250, 3500, .004), [285, 460, 940], .05))      # the box of the instrument knocks
    return soft(y, .0002, .15) * k


_tables = {}


def table(name, f):
    """One turn of a wave with only the overtones that fit under 12,000 Hz."""
    key = name, round(12 * np.log2(f))
    if key not in _tables:
        x = np.arange(2048) / 2048
        h = np.arange(1, min(40, int(12000 / f)) + 1)
        a = dict(pad=lambda: h ** -1.15 * np.exp(-h * f / 1900), bow=lambda: h ** -.95 * np.exp(-h * f / 3800),
                 clarinet=lambda: np.where(h % 2, 1, .10) / h ** 1.05 * np.exp(-h * f / 3000), bass=lambda: h ** -.75 * np.exp(-h * f / 750))[name]()
        _tables[key] = np.append(y := sum(q * np.sin(TAU * n * x + .7 * n * n) for n, q in zip(h, a)), y[0]) / np.sqrt(np.sum(a ** 2) / 2) / 3
    return _tables[key]


def turn(name, f, t, sway=0., speed=5.2, begin=0.):
    """A wave table that is read with a little vibrato."""
    ph = begin + f * t - (f * sway / (TAU * speed) * np.cos(TAU * speed * t + begin * 9) if sway else 0)
    return np.interp((ph % 1) * 2048, np.arange(2049), table(name, f))


def pad(m, k, d):
    """Many strings, soft and dark."""
    f, r = hz(m), chance("pad", m)
    off = 1.6 if d == 3.2 else .7
    t = T(d + off)
    y = sum(turn("pad", f * 2 ** (c / 1200), t, .0022, u, r.random()) for c, u in ((-6, 4.6), (5, 5.3), (1, 4.9)))
    e = np.minimum(1, t / min(.5, d / 2 + .05)) ** 1.5 * np.clip((d + off - t) / off, 0, 1) ** 1.5
    return y * e * k * .5


def bow(m, k, d):
    """Short, bitten strokes of a few strings."""
    f, r = hz(m), chance("bow", m)
    d = min(d, .22)
    t = T(d + .12)
    y = sum(turn("bow", f * 2 ** (c / 1200), t, 0, 5, r.random()) for c in (-7, 4)) + .18 * band(r.standard_normal(len(t)), 1500, 6000) * np.exp(-t / .03)
    return y * np.minimum(1, t / .012) * np.exp(-t / (d * .8)) * np.clip((d + .12 - t) / .1, 0, 1) * k * .7


def clarinet(m, k, d):
    f, r = hz(m), chance("clarinet", m)
    t = T(d + .06)
    y = turn("clarinet", f, t, .0035, 5.1, r.random()) + .012 * band(r.standard_normal(len(t)), 700, 5000)
    return y * np.minimum(1, t / .035) * np.clip((d + .06 - t) / .06, 0, 1) * (1 - .15 * np.exp(-t / .12)) * k * .9


def bass(m, k, d):
    """A double bass, plucked. Its overtones over 200 Hz carry the note on a phone."""
    f, r = hz(m), chance("bass", m)
    t = T(min(d + .1, 2.4) if d < 4 else 4.5)              # the last one may ring
    h = np.arange(1, 13)
    y = ring(len(t) / RATE, h * f * (1 + 6e-5 * h * h), 2.6 / h ** .6, np.abs(np.sin(np.pi * h * .23)) / h ** .6 * np.exp(-h * f / 1100), r, .003)
    y = y + .22 * np.abs(y).max() * one(tick(r, len(t) / RATE, 300, 2200, .008))
    return soft(one(y), .0005, .1 if d < 4 else .8) * k


def celesta(m, k, d):
    f = hz(m)
    return soft(ring(2.2, f * np.array([1, 4.0, 7.1]), np.array([2.4, .8, .3]) * np.clip((523 / f) ** .4, .5, 1.3), [1, .20 + .15 * k, .06], None, .0012), .0002, .3) * k * .8


def vibes(m, k, d):
    f = hz(m)
    t = T(min(d + .5, 3.2))
    y = ring(len(t) / RATE, f * np.array([1, 3.98, 9.9]), [3.6, 1.1, .3], [1, .16, .05 * k], None, .0018)
    return soft(y * (1 + .16 * np.sin(TAU * 4.6 * t)), .0002, .25) * k * .8


def drum(what, k, number):
    r = chance("drum", what, number % 7)
    if what == "swish":
        return .30 * k * one(band(noise(r, .34), 2300, 9000) * np.hanning(size(.34)) ** 1.3)
    if what == "tap":
        return .42 * k * one(tick(r, .16, 1300, 8000, .024) + .25 * thump(.16, 260, 200, .01, .03))
    if what == "kick":
        return k * lay(thump(.3, 105, 56, .02, .08), .35 * tick(r, .12, 180, 1400, .010))
    if what == "tom":
        return k * lay(thump(.45, 150, 92, .03, .11), .4 * tick(r, .15, 200, 2400, .012), .35 * ring(.25, [205, 310], .2))
    if what == "shaker":
        return .22 * k * one(band(noise(r, .09), 4000, 11000) * np.hanning(size(.09)))
    if what == "cymbal":
        return .5 * k * one(band(noise(r, 2.4), 3000, 12000) * np.exp(-T(2.4) / .5) * np.minimum(1, T(2.4) / .004))


PLAYERS = dict(piano=piano, pizz=pizz, pad=pad, bow=bow, clarinet=clarinet, bass=bass, celesta=celesta, vibes=vibes)
PLACE = dict(piano=-.12, pizz=.28, pad=0, bow=-.3, clarinet=.18, bass=.05, celesta=.35, vibes=-.3)


# -------------------------------------------------------------------- who plays what
def arrange(mood, full, tune_no):
    """The parts of a mood. full: 0 thin, 1 usual, 2 rich. (what, instrument, strength, how high)"""
    return dict(
        warm=[[("melody", "piano", .62, 0), ("broken", "piano", .30, -12)], [("melody", "piano", .66, 0), ("broken", "piano", .32, -12), ("chords", "pad", .16, 0), ("bass", "bass", .42, 0)],
              [("melody", "piano", .7, 0), ("melody", "celesta", .16, 12), ("broken", "piano", .34, -12), ("chords", "pad", .22, 0), ("bass", "bass", .5, 0)]],
        curious=[[("melody", "pizz", .7, 0), ("bass", "bass", .4, 0), ("halves", "vibes", .16, 0)], [("melody", "pizz", .7, 0), ("bass", "bass", .5, 0), ("offbeat", "pizz", .30, 0)],
                 [("melody", "clarinet", .34, 0), ("melody", "pizz", .5, 0), ("bass", "bass", .5, 0), ("offbeat", "pizz", .32, 0), ("shaker", "", .5, 0)]],
        tense=[[("chords", "pad", .30, -12), ("melody", "piano", .42, 12)], [("chords", "pad", .30, -12), ("melody", "piano", .45, 12), ("pulse", "bass", .5, 0)],
               [("chords", "pad", .32, -12), ("melody", "piano", .5, 12), ("pulse", "bass", .55, 0), ("pulse", "bow", .20, 12), ("heartbeat", "", .55, 0)]],
        sad=[[("melody", "piano", .55, 0), ("halves", "piano", .30, -12)], [("melody", "piano", .58, 0), ("halves", "piano", .30, -12), ("chords", "pad", .20, 0)],
             [("melody", "piano", .6, 0), ("broken", "piano", .28, -12), ("chords", "pad", .28, 0), ("bass", "bass", .4, 0)]],
        comic=[[("melody", "pizz", .62, 0), ("bass", "bass", .5, 0)], [("melody", "clarinet", .42, 0), ("oompah", "pizz", .36, 0), ("bass", "bass", .55, 0), ("brushes", "", .5, 0)],
               [("melody", "clarinet", .42, 0), ("melody", "celesta", .22, 12), ("oompah", "pizz", .4, 0), ("bass", "bass", .55, 0), ("brushes", "", .65, 0)]],
        chase=[[("run", "bow", .5, 0), ("pulse", "bass", .6, 0)], [("run", "bow", .5, 0), ("pulse", "bass", .62, 0), ("toms", "", .7, 0), ("shaker", "", .8, 0)],
               [("run", "bow", .5, 0), ("pulse", "bass", .62, 0), ("melody", "pad", .55, 0), ("toms", "", .85, 0), ("shaker", "", .9, 0)]],
        wonder=[[("melody", "celesta", .48, 0), ("chords", "pad", .22, 0)], [("melody", "celesta", .5, 0), ("broken", "vibes", .30, 0), ("chords", "pad", .26, 0)],
                [("melody", "celesta", .5, 0), ("broken", "vibes", .34, 0), ("chords", "pad", .34, 0), ("bass", "bass", .4, 0)]],
        titles=[[("melody", "piano", .66, 0), ("broken", "piano", .34, -12), ("bass", "bass", .5, 0)], [("melody", "piano", .68, 0), ("broken", "piano", .34, -12), ("bass", "bass", .55, 0), ("chords", "pad", .20, 0), ("brushes", "", .6, 0)],
                [("melody", "piano", .72, 0), ("melody", "celesta", .22, 12), ("broken", "piano", .36, -12), ("bass", "bass", .58, 0), ("chords", "pad", .28, 0), ("brushes", "", .7, 0)]])[mood][min(2, max(0, full))]


def plan(bars):
    """Which bars of a tune fill so many bars before an arrival: [(tune, bar)], None is a bar in which only the accompaniment plays. After the last one comes bar 7, the arrival."""
    if bars <= 3:
        return [(0, q) for q in range(7 - bars, 7)]
    if bars < 7:
        return [(0, q) for q in range(bars - 3)] + [(0, 4), (0, 5), (0, 6)]
    more = (bars - 7) % 8
    out = [None] * (more % 4)
    verses = (bars - 7) // 8 + 1
    if more >= 4:
        out += [(0, q) for q in range(4)]
    for v in range(verses):
        which = (0, 1, 0)[v % 3] if verses > 1 else 0
        out += [(which, q) for q in range(7 if v == verses - 1 else 8)]
    return out


class Score:
    """Collects notes and paints them into one array."""

    def __init__(self, sec, number):
        self.out, self.r, self.kept, self.sec = np.zeros((size(sec), 2), F), chance("hands", number), {}, sec

    def play(self, what, m, at, d, k, loose=.007):
        """One note, a hair early or late, never two of the same strength."""
        if at < -.5 or k <= 0:
            return
        k = round(float(np.clip(k * self.r.normal(1, .07), .02, 1)) * 16) / 16 or .06
        d = max(.08, round(d * 6) / 6 if what in ("piano", "vibes", "bass") else round(d, 3))
        key = what, m, k, d
        if key not in self.kept:
            y = PLAYERS[what](m, 1. if what in ("pad", "bow", "clarinet") else k, d)
            self.kept[key] = y.astype(F) * F(k if what in ("pad", "bow", "clarinet") else 1)
        self.put(self.kept[key], at + self.r.normal(0, loose), PLACE[what] + (m - 64) * .008)

    def hit(self, what, at, k, side=.1):
        self.put(drum(what, k * self.r.normal(1, .08), int(self.r.integers(7))).astype(F), at + self.r.normal(0, .004), side)

    def put(self, y, at, side):
        i = max(0, int(at * RATE))
        if i < len(self.out):
            y = y[:len(self.out) - i]
            side = float(np.clip(side, -.8, .8))
            self.out[i:i + len(y), 0] += y * F(np.sqrt(1 - side))
            self.out[i:i + len(y), 1] += y * F(np.sqrt(1 + side))


def said_of(how, leave="ring"):
    """The words of a "how", checked."""
    said = re.findall(r"[a-z]+", str(how).lower())
    for w in said:
        if w not in WORDS and w not in ("the", "a", "and", "piano", "tune", "from", "next", "room", "far"):
            raise Unknown(f"the music does not know the word {w!r}. It knows: {', '.join(WORDS)}")
    if leave not in ("ring", "fade", "stop"):
        raise Unknown(f"music leaves with ring, fade or stop, not with {leave!r}")
    return said


def compose(name, sec, hits=(), leave="ring", how="", speech=(), number=0, home=None):
    """A piece of music: a sound in two columns, -20 LUFS. It may ring on after its end.

    sec: its length. hits: seconds of an arrival, or (second, what): what is a mood that begins there, or "hush": silence from there to the next hit or the end.
    leave: "ring": the last chord falls on the end and dies away; "fade": quiet at the end; "stop": it breaks off on the end. speech: [(from, to)] in seconds.
    home: the folder of the film, for its own tune and for its own recordings."""
    if own(home, name):
        return _recorded(home, name, sec, leave, said_of(how, leave), speech)
    mood, said = mood_of(name), said_of(how, leave)
    marks = sorted((float(h[0]), h[1]) if isinstance(h, (list, tuple)) else (float(h), None) for h in hits)
    marks = [(a, hit_of(mood, w)) for a, w in marks if .3 < a < sec - .1]
    tail = 5. if leave == "ring" else .05
    if mood in CARTOON:
        return _cartoon(mood, sec, marks, leave, said, speech, number, home)
    s = Score(sec + tail, (name, number))
    edges = [(0., mood)] + marks + [(sec, None)]
    now, full, last_tune = mood, 0 if len(marks) or sec > 24 else 1, 1 if "second" in said else 0
    if "alone" in said or "thin" in said:
        full = 0
    for i in range(len(edges) - 1):
        (a, w), b = edges[i], edges[i + 1][0]
        if w == "hush":
            _silence(s, a, b)
            continue
        now = w or now
        final = i == len(edges) - 2
        arrives = (leave == "ring" if final else edges[i + 1][1] in (None, now))
        _section(s, MOODS[now], now, a, b, 0 if "alone" in said else min(full, 1) if "thin" in said else full, last_tune + i, speech, said, arrives, slow_end=final and leave == "ring", accent=i > 0)
        if arrives and final:
            _last_chord(s, MOODS[now], now, b, said, full)
        full = min(2, full + 1)
    return _leave(s.out, mood, said, sec, leave, tail)


def _radio(y):
    """Out of a small loudspeaker."""
    y = np.repeat(band(np.tanh(1.6 * y.mean(1) / (np.abs(y).max() + 1e-9)), 380, 3000, 2)[:, None], 2, 1)
    return echo(y, .5, .35, 2200)[:len(y)]


def _recorded(home, name, sec, leave, said, speech):
    """What somebody has played, as loud as the file is. Under a voice the players of the tune hold their breath, if there is a version without them."""
    from . import sound
    y, low = sound.own(home, f"music/{name}.wav"), sound.own(home, f"music/{name}-under.wav") if own(home, f"{name}-under") else None
    t = np.arange(len(y)) / RATE
    if low is not None and len(speech):
        up = np.ones(len(y))
        for a, b in speech:
            up = np.minimum(up, 1 - np.clip((t - a + .35) / .35, 0, 1) * np.clip((b + .5 - t) / .5, 0, 1))
        low = np.pad(low[:len(y)], ((0, max(0, len(y) - len(low))), (0, 0)))
        y = y * up[:, None] + low * (1 - up[:, None])
    if leave == "fade":
        y = y * np.clip((sec - t) / min(3., sec / 3), 0, 1)[:, None] ** 1.5
    elif leave == "stop":
        y = y * np.clip((sec + .24 - t) / .12, 0, 1)[:, None]
    return (_radio(y) if "radio" in said else y).astype(F)


def _cartoon(mood, sec, marks, leave, said, speech, number, home):
    """A piece for the orchestra of cartoon.py. It ends with a blow ON the end: "ring": the hall answers; "stop": it is short and dry; "fade": it was quiet long before."""
    from . import cartoon
    m, thin = cartoon.MOODS[mood], "thin" in said or "alone" in said
    beat = m["beat"] * (1.16 if "slow" in said else .87 if "quick" in said else 1)
    y = _kept(home, cartoon, (mood, sec, marks, speech, beat, number), "under" if thin else "full")
    n, t = size(sec), np.arange(len(y)) / RATE
    y = y * db(-lufs(energy(y[:n], n)) - 20 if thin else -m["level"])      # -20 LUFS where nobody speaks
    if leave == "fade":
        y = y * np.clip((sec - t) / min(3., sec / 3), 0, 1)[:, None] ** 1.5
    elif leave == "stop":
        y = y * np.clip((sec + .24 - t) / .12, 0, 1)[:, None]
    y = _radio(y) if "radio" in said else y
    return (y * min(1., .9 / np.abs(y).max())).astype(F)


def _kept(home, cartoon, order, which):
    """An orchestra takes its time (half a second for each second of music), and the film machine asks for the same piece at every print: what was played once lies in FILM/out/music. At most 60 pieces."""
    place = Path(home or "/nowhere") / "out"
    if not place.is_dir():
        return cartoon.compose(order[0], order[1], order[2], order[3], home, order[4], order[5])[which]
    code = "".join(Path(cartoon.__file__).with_name(f).read_text(encoding="utf-8") for f in ("cartoon.py", "orchestra.py"))
    key = hashlib.sha1(repr((order, which, cartoon.theme_of(home), code)).encode()).hexdigest()[:20]
    file = place / "music" / f"{key}.npy"
    if file.exists():
        os.utime(file)
        return np.load(file).astype(F) / 32767
    y = cartoon.compose(order[0], order[1], order[2], order[3], home, order[4], order[5])[which]
    file.parent.mkdir(exist_ok=True)
    half = file.with_suffix(f".{os.getpid()}.half")            # two prints at once: the file is there when it is whole
    with open(half, "wb") as f:
        np.save(f, np.round(np.clip(y, -1, 1) * 32767).astype("<i2"))
    os.replace(half, file)
    for old in sorted(file.parent.glob("*.npy"), key=lambda f: f.stat().st_mtime)[:-60]:
        old.unlink(missing_ok=True)
    return y


def _leave(y, mood, said, sec, leave, tail):
    """The room, how the piece ends, and its loudness."""
    if "radio" in said:
        y = _radio(y)
    else:
        y = echo(y, dict(tense=2.4, wonder=2.6, sad=2., chase=1.1, comic=.9).get(mood, 1.6), dict(wonder=.34, tense=.32, sad=.28, chase=.14, comic=.12).get(mood, .2), 3800)[:len(y)]
    y = band(y, 38, 0) if len(y) < 60 * RATE else y
    n = size(sec)
    t = np.arange(len(y)) / RATE
    if leave == "fade":
        k = min(3., sec / 3)
        y = y * np.clip((sec - t) / k, 0, 1)[:, None] ** 1.5
    elif leave == "stop":
        y = y * np.clip((sec + .03 - t) / .03, 0, 1)[:, None]
    else:
        y = y * np.clip((sec + tail - t) / 1.5, 0, 1)[:, None]
    y = y * db(-lufs(energy(y[:n], n)) - 20)                       # -20 LUFS here; the mix knows how loud it may be
    top = np.abs(y).max()
    return (y * min(1., .9 / top)).astype(F)


def _silence(s, a, b):
    """Everything that rings is damped on the picture."""
    i, j, k = size(a), size(b), size(.05)
    s.out[i:i + k] *= np.linspace(1, 0, k, dtype=F)[:len(s.out[i:i + k]), None]
    s.out[i + k:] = 0


def _clock(a, b, natural, bar, slow_end):
    """Whole beats between two pictures: seconds of every beat, and how many beats the first bar has."""
    want = (b - a) * natural / 60
    best = min(range(max(1, int(want * .85)), int(np.ceil(want * 1.18)) + 1), key=lambda n: abs(np.log(n / want)) + (0 if n % bar == 0 else .10 if n % 2 == 0 else .3))
    w = np.ones(best)
    if slow_end and best >= 8:                                 # the last bar takes a breath before it arrives
        w[-4:] = 1.02, 1.05, 1.09, 1.16
    at = a + np.r_[0, np.cumsum(w)] / w.sum() * (b - a)
    return at, best % bar


def _section(s, m, name, a, b, full, tune_no, speech, said, arrives, slow_end, accent):
    bar = m["beats"]
    at, odd = _clock(a, b, m["speed"] * (.86 if "slow" in said else 1.15 if "quick" in said else 1), bar, slow_end)
    clock = lambda beat: float(np.interp(beat, np.arange(len(at)), at) + max(0, beat - len(at) + 1) * (at[-1] - at[-2]))
    beats = len(at) - 1
    bars = (beats - odd) // bar
    key = m["key"] + (12 if "high" in said else -12 if "low" in said else 0)
    tunes = [(bars_of(c), tune(t)) for c, t in m["tunes"]]
    way = plan(bars) if bars else []
    parts = arrange(name, full, tune_no)
    home = tunes[0][0][7]
    if odd:                                                    # a short bar first: only the accompaniment, on the chord to come
        _bar(s, m, name, clock, 0, odd, home, [], parts, key, speech, 0, .8)
    for i, q in enumerate(way):
        t = tunes[(q[0] + tune_no) % len(tunes)] if q else None
        chords = t[0][q[1]] if q else home
        notes = t[1][q[1]] if q else []
        grow = .86 + .14 * np.sin(np.pi * (i + 1) / (len(way) + 1)) + (.06 if arrives and i >= len(way) - 2 else 0)
        _bar(s, m, name, clock, odd + i * bar, bar, chords, notes, parts, key, speech, i, grow)
    if accent:                                                 # the picture of the hit
        low, c = home[0][1]
        s.play("bass", 36 + (low + key) % 12, a, 1.6, .55, 0)
        for p in voicing([(x + key) % 12 for x in c], 64):
            s.play("piano" if name not in ("curious", "comic", "chase") else "pizz", p, a, 1.8, .38, 0)
        if name in ("chase", "titles"):
            s.hit("cymbal", a, .4, -.2)
        if name in ("wonder", "warm", "comic"):
            s.play("celesta", 84 + (c[0] + key) % 12, a, 1.5, .32, 0)


def _bar(s, m, name, clock, first, beats, chords, notes, parts, key, speech, number, k):
    """One bar of every part."""
    talk = lambda sec: any(p - .15 <= sec <= q + .1 for p, q in speech)
    swing = lambda x: x + (m["swing"] if x % 1 == .5 else 0)
    r = s.r
    under = lambda x: next((c for q, c in reversed(chords) if q <= x), chords[0][1])
    for what, who, loud, up in parts:
        loud = loud * k
        if what == "melody":
            for x, p, d in notes:
                if p is not None and x < beats:
                    sec = clock(first + swing(x))
                    long = clock(first + min(x + d, beats)) - sec
                    lean = 1.06 if x == 0 else .97 if x % 1 else 1.
                    s.play(who, p + key + up, sec, long * (.92 if who in ("clarinet", "pad") else 1.3 if who == "piano" else 1), loud * lean * (.45 if talk(sec) else 1))
        elif what in ("chords", "halves"):
            for i, (x, (low, c)) in enumerate(chords):
                if x < beats:
                    sec, end = clock(first + x), clock(first + min(beats, chords[i + 1][0] if i + 1 < len(chords) else beats))
                    v = voicing([(q + key) % 12 for q in c], 62 + up)
                    if what == "chords":
                        for p in v:
                            s.play(who, p, sec, end - sec, loud, 0)
                    else:
                        s.play(who, 36 + (low + key) % 12 + 12, sec, end - sec + .3, loud * 1.1)
                        for p in v:
                            s.play(who, p, clock(first + x + (1 if beats > 2 and len(chords) == 1 else .5)), 1.6, loud * .8)
        elif what == "broken":                                 # the chord one note after the other, eighths
            for x in np.arange(0, beats, .5):
                low, c = under(x)
                v = voicing([(q + key) % 12 for q in c], 62 + up)
                p = [36 + (low + key) % 12 + 12, v[1 % len(v)], v[2 % len(v)], v[-1], v[1 % len(v)] + 12, v[-1], v[2 % len(v)], v[1 % len(v)]][int(x * 2) % 8] + (0 if who == "piano" else 12)
                if not (number % 2 and x == beats - .5) and not (talk(clock(first + x)) and x % 1):
                    s.play(who, p, clock(first + swing(x)), 1.1, loud * (1.1 if x % 2 == 0 else .82))
        elif what == "bass":
            for x in (0, 2) if beats > 2 else (0,):
                low, c = under(x)
                p = (low if x == 0 or len(chords) > 1 else c[2 % len(c)]) + key
                s.play(who, (36 if who == "bass" else 36 + up) + p % 12, clock(first + x), .95 * (clock(first + min(x + 2, beats)) - clock(first + x)), loud * (1 if x == 0 else .85))
        elif what == "pulse":
            for x in np.arange(0, beats, .5):
                low, c = under(x)
                s.play(who, 36 + up + (low + key) % 12, clock(first + x), .22, loud * (1.15 if x % 2 == 0 else .7), .003)
        elif what == "offbeat" or what == "oompah":
            for x in np.arange(1 if what == "oompah" else .5, beats, 2 if what == "oompah" else 1):
                if what == "oompah" or x % 2 == 1.5:
                    for p in voicing([(q + key) % 12 for q in under(x)[1]], 62):
                        s.play(who, p, clock(first + swing(x)), .3, loud)
        elif what == "run":                                    # eighths of the strings: root, fifth, octave, third
            for x in np.arange(0, beats, .5):
                low, c = under(x)
                p = 48 + (c[0] + key) % 12 + [0, 0, 12, 0, c[1] - c[0] if c[1] > c[0] else c[1] - c[0] + 12, 0, 7, 0][int(x * 2) % 8]
                s.play(who, p, clock(first + x), .16, loud * (1.2 if x % 1 == 0 else .8), .003)
        elif what == "brushes":
            for x in range(beats):
                s.hit("swish" if x % 2 == 0 else "tap", clock(first + x), loud * (1 if x % 2 else .8), .2)
                if x % 2 == 0 and r.random() < .5:
                    s.hit("tap", clock(first + x + .5 + m["swing"]), loud * .35, .2)
        elif what == "shaker":
            for x in np.arange(0, beats, .5):
                s.hit("shaker", clock(first + x), loud * (.6 if x % 1 == 0 else 1), .35)
        elif what == "toms":
            for x in (0, 1.5, 2, 3) + ((3.5,) if number % 4 == 3 else ()):
                if x < beats:
                    s.hit("kick" if x in (0, 2) else "tom", clock(first + x), loud * (1 if x in (0, 2) else .6), -.15)
        elif what == "heartbeat":
            for x in (0, .5):
                s.hit("kick", clock(first + x), loud * (1 if x == 0 else .7), 0)


def _last_chord(s, m, name, at, said, full):
    """The end lies on its picture."""
    key = m["key"] + (12 if "high" in said else -12 if "low" in said else 0)
    low, c = bars_of(m["tunes"][0][0])[7][0][1]
    short = name in ("comic", "curious", "chase")
    who = dict(comic="pizz", curious="pizz", chase="bow", wonder="vibes").get(name, "piano")
    for i, p in enumerate(voicing([(q + key) % 12 for q in c], 62)):
        s.play(who, p, at + (0 if short else i * .014), .4 if short else 4.5, .42, 0)
    s.play("bass" if name not in ("sad",) else "piano", 36 + (low + key) % 12, at, 2.2 if short else 4.5, .5, 0)
    s.play({"comic": "clarinet", "curious": "pizz", "chase": "bow", "wonder": "celesta"}.get(name, "piano"), 72 + key % 12 + (0 if name in ("warm", "comic", "titles", "wonder") else 9 if key % 12 <= 2 else -3), at, .25 if short else 4., .45, 0)
    if name in ("warm", "wonder", "titles", "tense", "sad") and "alone" not in said:
        for p in voicing([(q + key) % 12 for q in c], 62):
            s.play("pad", p, at, 3.2, .13, 0)
    if name in ("chase", "comic"):
        s.hit("kick", at, .8, 0)
        s.hit("cymbal", at, .35 if name == "comic" else .7, -.2)
    if name in ("warm", "titles", "wonder"):
        s.play("celesta", 84 + (c[2] + key) % 12, at + .06, 2, .3, 0)
