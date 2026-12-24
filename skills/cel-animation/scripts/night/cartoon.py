"""Music that acts: twelve moods for a cartoon, in the manner of theatre cartoons around 1950, played by the orchestra of orchestra.py.

All of them play ONE theme, so a film has a face for the ear. A film brings its own in sounds/theme.json (see `theme_of`); without it the kit's own is taken.
A mood is not a loop: it is written for its length. Between its beginning, every hit and its end lie whole beats, bars are left out or added where a musician would do it,
and what must meet the picture (a stab, a stamp, the dead stop) lies on its second.

    fanfare     the opening card: run, theme, three blows          hits: where the theme comes in
    stroll      somebody walks and talks: swing, clarinet, brushes  hits: an accent, "stop", "go"
    shabby      the theme played by a tuba and one clarinet, out of tune
    scribble    frantic work, then a proud ta-da that goes wrong    hits: the ta-da, the second at which it begins to sag
    shock       it breathes in, then a stab                         hits: the stab
    gallop      faster and faster, stops dead at the end            hits: every blow
    puzzle      quiet, curious: clarinet, celesta, a ticking pulse
    clockwork   pass, pass, pass, STOP, and the flag goes up        hits: every "pass", the "stop", the "flag" (or no flag)
    grand       a door opens: the whole orchestra, then one department after the other     hits: the door is open
    thoughtful  warm strings, a horn, a harp, for what matters
    startup     one player begins, everybody joins                  hits: the whole orchestra is there
    iris        the last three notes                                hits: none, the third note lies on the end

`last` keeps what the last piece was made of: its beats, bars and what happens when, for whoever times a movement to it."""
import itertools
import json
import re
from collections import namedtuple
from pathlib import Path

import numpy as np
from scipy import fft as sfft

from . import orchestra as O
from .orchestra import N, RATE, Stage, bar, chance, db, drum, kettle, lay, pluck, size
from .waves import energy, lufs

STEP = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
KIND = {"": (0, 4, 7), "6": (0, 4, 7, 9), "69": (0, 4, 7, 9, 14), "m": (0, 3, 7), "m6": (0, 3, 7, 9), "7": (0, 4, 7, 10), "9": (0, 4, 7, 10, 14), "13": (0, 4, 10, 14, 21), "7b9": (0, 4, 7, 10, 13), "7#11": (0, 4, 10, 14, 18), "7b5": (0, 4, 6, 10), "7#5": (0, 4, 8, 10),
        "m7": (0, 3, 7, 10), "m9": (0, 3, 7, 10, 14), "maj7": (0, 4, 7, 11), "maj9": (0, 4, 7, 11, 14), "maj7#11": (0, 4, 7, 11, 18), "dim7": (0, 3, 6, 9), "m7b5": (0, 3, 6, 10), "aug": (0, 4, 8), "7sus4": (0, 5, 7, 10), "9sus4": (0, 5, 7, 10, 14), "add9": (0, 4, 7, 14), "madd9": (0, 3, 7, 14)}
SOFT = dict(ppp=.10, pp=.20, p=.33, mp=.45, mf=.57, f=.72, ff=.87, fff=1.)

# eight bars and a middle part, written in C: (chords, what is sung, the upbeat that leads INTO this bar). The first four notes, upbeat and all, are the hook that every piece plays with
THEME = dict(
    tune=[("C6", "A4:1.5> G4:.5.", "E4:.5 G4:.5"), ("Am7", "C5:1.5> A4:.5.", "E4:.5 G4:.5"), ("Dm7", "D5:1.5> A4:.5.", "A4:.5 C5:.5"), ("G7 G13", "B4:1 D5:.5~ B4:.5 G4:1", "E5:.5 D5:.5~ C5:.5"),
          ("C/E C7", "C5:1.5> G4:.5.", "E4:.5 G4:.5"), ("F6 F#dim7", "F5:1.5> D5:.5.", "A4:.5 C5:.5"), ("C/G A7 Dm7 G7", "E5:1 C#5:1_> D5:1_> B4:1_>", "G5:.5 F5:.5~ E5:.5"), ("C6", "C5:1>", "")],
    middle=[("E7", "-:.5 B4:.5 D5:.5~ B4:.5 G#4:1.5> E4:.5", ""), ("E7/B", "G#4:1 B4:3", ""), ("A7", "-:.5 C#5:.5 E5:.5~ C#5:.5 A4:1.5> G4:.5", ""), ("A7/E", "C#5:1 E5:3", ""),
            ("D9", "-:.5 F#5:.5 E5:.5~ D5:.5 C5:1.5> A4:.5", ""), ("D9", "F#4:1 A4:1 C5:2", ""), ("G7", "-:.5 D5:.5 F5:.5~ D5:.5 B4:1.5> G4:.5", ""), ("G13", "A4:1 B4:1 D5:1", "")])

# mood: beat in pictures (24 a second), how many beats it usually has, how much the last bar slows down, key (half tones over C), swing (.5 straight, .67 triplets), loudness beside the voices when nobody speaks (dB)
MOODS = dict(
    fanfare=dict(beat=10, beats=14, broad=.10, key=-2, swing=.58, level=2), stroll=dict(beat=12, beats=52, broad=0., key=-2, swing=.64, level=-4), shabby=dict(beat=16, beats=32, broad=.10, key=-2, swing=.60, level=-6),
    scribble=dict(beat=8, beats=18, broad=0., key=-2, swing=.5, level=-2), shock=dict(beat=10, beats=8.4, broad=0., key=0, swing=.5, level=2), gallop=dict(beat=14, beats=25.143, broad=0., key=-2, swing=.5, level=-2),
    puzzle=dict(beat=16, beats=48, broad=0., key=0, swing=.5, level=-9), clockwork=dict(beat=12, beats=36, broad=0., key=0, swing=.5, level=-6), grand=dict(beat=12, beats=84, broad=.12, key=-2, swing=.58, level=1),
    thoughtful=dict(beat=20, beats=36, broad=.18, key=1, swing=.5, level=-7), startup=dict(beat=10, beats=44, broad=.08, key=0, swing=.58, level=1), iris=dict(beat=12, beats=3, broad=0., key=0, swing=.5, level=1))
last = {}


def theme_of(home=None):
    """The theme of a film: sounds/theme.json with "tune" (eight bars) and "middle" (eight bars), written in C. Each bar is [chords, what is sung, the upbeat that leads INTO it]:

        {"tune": [["C6", "E5:1.5> C5:.5.", "G4:.5 A4:.5"], ["Dm7 G7", "F5:1.5> D5:.5.", "A4:.5 B4:.5"], ...], "middle": [...]}

    Four beats a bar, two chords share it. A note is a letter, an octave and its beats (see `read`), "-:1" is a rest. The upbeat takes the last beats of the bar before. The first four notes are the hook:
    let them be the words that everybody shall remember. The eighth bar only comes home, the seventh says the hook once more, slowly. The chords that are known: KIND."""
    p = Path(home) / "sounds" / "theme.json" if home else None
    return {**THEME, **json.loads(p.read_text(encoding="utf-8"))} if p and p.exists() else THEME


# ==================================================================== notes, chords, time
def pitch(name):
    m = re.fullmatch(r"([A-G])([#b]?)(-?\d)", name)
    if not m:
        raise ValueError(f"{name!r} is no note. A note is written C4, F#5, Bb3")
    return 12 * (int(m[3]) + 1) + STEP[m[1]] + {"#": 1, "b": -1, "": 0}[m[2]]


def read(text, k=.57):
    """'mf G4:.5 A4:.5~ < E5:1.5> f [C4,E4]:1. -:2'  ->  [(beat, beats, pitches, strength, letters)], beats of the whole.
    After the beats: . short  _ held  > accent  ~ tied to the next, and the letters of orchestra.N. < between notes: louder until the next strength, > alone: softer."""
    out, at, ramp = [], 0., None
    for q in text.replace("|", " ").split():
        if q in SOFT:
            if ramp is not None:
                a, k0 = ramp
                for i in range(a, len(out)):
                    b, d, p, _, fl = out[i]
                    x = (b - out[a][0]) / max(.01, at - out[a][0])
                    out[i] = b, d, p, k0 + (SOFT[q] - k0) * x, fl
                ramp = None
            k = SOFT[q]
            continue
        if q in "<>":
            ramp = len(out), k
            continue
        m = re.fullmatch(r"(-|\[[^\]]+\]|[A-G][#b]?-?\d):(\d*\.?\d+(?:/\d+)?)(\S*)", q)
        if not m:
            raise ValueError(f"cannot read the note {q!r}")
        d = float(m[2].split("/")[0]) / float(m[2].split("/")[1]) if "/" in m[2] else float(m[2])
        if m[1] != "-":
            out.append((at, d, [pitch(x) for x in m[1].strip("[]").split(",")], k, m[3].replace(".", "s")))
        at += d
    return out, round(at, 6)


def chord(text):
    """'C#dim7/E' -> (bass, root, pitch classes)."""
    name, _, under = text.partition("/")
    m = re.fullmatch(r"([A-G][#b]?)(.*)", name)
    if not m or m[2] not in KIND:
        raise ValueError(f"cannot read the chord {text!r}. Kinds: {' '.join(KIND)}")
    root = pitch(m[1] + "0") % 12
    return pitch(under + "0") % 12 if under else root, root, [(root + x) % 12 for x in KIND[m[2]]]


def chords_of(text, beats=4.):
    q = text.split()
    return [(i * beats / len(q), chord(c)) for i, c in enumerate(q)]


def spread(c, lo, hi, n, before=None):
    """n notes of a chord between lo and hi, near those that sounded before: nobody jumps who can stay."""
    _, root, pcs = c
    want = [x for x in pcs[1:2] + pcs[3:4] + pcs[4:5] + pcs[2:3] + pcs[:1]]
    can = [p for p in range(lo, hi + 1) if p % 12 in pcs]
    best, cost = None, 1e9
    mid = (lo + hi) / 2
    for v in itertools.combinations(can, min(n, len(can))):
        have = {p % 12 for p in v}
        x = 6. * (want[0] not in have) + (4. * (want[1] not in have) if len(pcs) > 3 and n > 1 else 0) + 2.5 * (len(v) - len(have))
        x += sum(5. for a, b in zip(v, v[1:]) if b - a < 2) + sum(.8 for a, b in zip(v, v[1:]) if b - a > 9) + (3. if len(v) > 1 and v[0] < 52 and v[1] - v[0] < 5 else 0)
        x += sum(abs(a - b) for a, b in zip(v, before)) * .5 if before and len(before) == len(v) else abs(sum(v) / len(v) - mid) * .6
        if x < cost:
            best, cost = v, x
    return list(best)


def below(top, c, n):
    """The other voices of a block chord under a melody note: a section that speaks as one."""
    out, p = [], top - 3
    while len(out) < n and p > 30:
        if p % 12 in c[2] and (not out or out[-1] - p >= 2):
            out.append(p)
        p -= 1
    return out


class Clock:
    """Beats to seconds, through points that are fixed."""

    def __init__(self, points):
        self.b, self.s = np.array([p[0] for p in points], float), np.array([p[1] for p in points], float)

    def __call__(self, beat):
        if beat > self.b[-1]:
            return float(self.s[-1] + (beat - self.b[-1]) * (self.s[-1] - self.s[-2]) / (self.b[-1] - self.b[-2]))
        if beat < self.b[0]:
            return float(self.s[0] + (beat - self.b[0]) * (self.s[1] - self.s[0]) / (self.b[1] - self.b[0]))
        return float(np.interp(beat, self.b, self.s))

    def beat(self, sec):
        if sec > self.s[-1]:
            return float(self.b[-1] + (sec - self.s[-1]) * (self.b[-1] - self.b[-2]) / (self.s[-1] - self.s[-2]))
        return float(np.interp(sec, self.s, self.b))


def time_of(sec, marks, natural, whole=4, light=(), off=.5):
    """Whole beats between fixed seconds: how many? The speed gives way a little, a bar may get two beats more or less, and neighbours keep nearly the same speed.
    natural(t): how long a beat wants to be at second t. light: marks where the band only leans in; they may fall between two beats, where the second eighth lies (off).
    -> (clock, the beat of every mark, the last beat)"""
    edges = [0., *marks, sec]
    grid = np.linspace(0, sec, int(sec * 200) + 2)
    c = np.r_[0, np.cumsum(np.diff(grid) / [natural(t) for t in (grid[1:] + grid[:-1]) / 2])]
    at = np.interp(edges, grid, c)
    ways = {(0, 0, 0): (0., [(0, 0)], None)}                   # whole beats so far, and an eighth?, the last strong mark -> cost, the way, how far the speed gives way
    for a, b, t in zip(at, at[1:], edges[1:]):
        soft_, want, new = t in light, max(b - a, .2), {}
        for (k, h, strong), (cost, way, x0) in ways.items():
            here = k + off * h
            rows = [(k1, h1, k1 + off * h1 - here) for k1 in range(k, k + int(want * 1.3) + 3) for h1 in ((0, 1) if soft_ else (0,)) if k1 + off * h1 - here > .2]
            near_ = [q for q in rows if .75 <= q[2] / want <= 1.3] or sorted(rows, key=lambda q: abs(np.log(q[2] / want)))[:2]
            for k1, h1, n in near_:
                x, m = float(np.log(n / want)), (k1 - strong) % whole
                place = (.6 if h1 else 0 if m == 0 else .3) if soft_ else 0 if m == 0 else 1.3 if m % 2 == 0 else 3.
                q = cost + (x / .05) ** 2 + place + (0 if x0 is None else ((x - x0) / .035) ** 2)
                key = (k1, h1, strong if soft_ else k1)
                if key not in new or q < new[key][0]:
                    new[key] = (q, way + [(k1, h1)], x)
        ways = new
    way = min(ways.values(), key=lambda q: q[0])[1]
    points = [(0, 0.)]
    for (k0, h0), (k1, h1), a, b in zip(way, way[1:], at, at[1:]):
        x0, x1 = k0 + off * h0, k1 + off * h1
        points += [(j, float(np.interp(a + (b - a) * (j - x0) / (x1 - x0), c, grid))) for j in [*range(k0 + 1, k1 + (1 if h1 else 0)), x1]]
    return Clock(points), [k + .5 * h if h else k for k, h in way[1:-1]], way[-1][0]


# ==================================================================== which bar lies where
Cell = namedtuple("Cell", "at beats kind i turn")
SOME = {0: [], 1: [6], 2: [5, 6], 3: [4, 5, 6], 4: [0, 1, 5, 6], 5: [0, 1, 2, 5, 6], 6: [0, 1, 2, 4, 5, 6], 7: [0, 1, 2, 3, 4, 5, 6]}


def plan(beats, intro=0, a=0):
    """Bars for so many beats, with the last blow behind them: the eight bars, then the middle or its end, then home. intro: bars before the tune. A rest that makes no bar goes in front."""
    m, r = divmod(int(beats), 4)
    intro = min(intro, max(0, m - 3))
    m -= intro
    intro, m = (intro + 1, 7) if m == 8 else (intro, m)
    row = []
    while m >= 24:
        row += [("tune", i) for i in range(8)] + [("middle", i) for i in range(8)]
        m -= 16
    if m == 8:
        row, m = row + [("middle", 7)], 7
    if m <= 7:
        row += [("tune", i) for i in SOME[m]]
    elif m <= 11:
        row += [("tune", i) for i in [*range(8), *SOME[m - 8]]]
    elif m <= 19:
        row += [("tune", i) for i in range(8)] + [("middle", i) for i in range(19 - m, 8)] + [("tune", i) for i in SOME[3]]
    else:
        row += [("tune", i) for i in range(8)] + [("middle", i) for i in range(8)] + [("tune", i) for i in SOME[m - 16]]
    return _cells(a, r, intro, row)


def flow(beats, intro=0, a=0):
    """Bars that lead nowhere: somebody will stop them."""
    m, r = divmod(int(beats), 4)
    intro = min(intro, m)
    ring = [("tune", i) for i in range(8)] + [("middle", i) for i in range(8)]
    return _cells(a, r, intro, [ring[i % 16] for i in range(m - intro)])


def _cells(a, r, intro, row):
    out, turn, before = [], 1, -1
    if r:
        out.append(Cell(a, r, "vamp", 9, 0))
        a += r
    for i in range(intro):
        out.append(Cell(a, 4, "vamp", intro - 1 - i, 0))
        a += 4
    for kind, i in row:
        if kind == "tune" and i <= before:
            turn += 1
        before = i if kind == "tune" else 99
        out.append(Cell(a, 4, kind, i, turn))
        a += 4
    return out


class Form:
    """The bars of a piece: its chords, its tune, and the places where the tune breathes."""

    def __init__(self, th, cells, home="C6", lead=True, pace=1., dress={}):
        """lead: the first bar brings its upbeat. pace: .5 plays the tune twice as fast. dress: chords that take the place of others."""
        self.cells, self.th, self.lead, self.pace = cells, th, lead, pace
        self.a, self.b = cells[0].at, cells[-1].at + cells[-1].beats
        self.harm = []
        for c in cells:
            text = (home if c.i else home + " G7") if c.kind == "vamp" else th[c.kind][c.i][0]
            q = chords_of(" ".join(dress.get(x, x) for x in text.split()), c.beats)
            self.harm += [(c.at + b, (q[i + 1][0] if i + 1 < len(q) else c.beats) - b, x) for i, (b, x) in enumerate(q)]
        self.harm.append((self.b, 4, chord(home)))
        self.turns = max([c.turn for c in cells])

    def at(self, beat):
        return next(x for b, _, x in reversed(self.harm) if b <= beat + 1e-6 or b == self.harm[0][0])

    def cell(self, beat):
        return next((c for c in reversed(self.cells) if c.at <= beat + 1e-6), self.cells[0])

    def pos(self, beat):
        return beat - self.cell(beat).at

    def tune(self):
        """[(cell, notes)]: every bar with the upbeat that leads into it."""
        out = []
        for j, c in enumerate(self.cells):
            if c.kind == "vamp":
                continue
            _, text, up = self.th[c.kind][c.i]
            rows = [(c.at + b * self.pace, d * self.pace, p, k, fl) for b, d, p, k, fl in read(text)[0]]
            lead, long = read(up)
            if lead and (j or self.lead):
                first = c.at - long * self.pace
                if out:
                    c0, old = out[-1]
                    out[-1] = c0, [(b, min(d, first - b), p, k, fl) for b, d, p, k, fl in old if b < first - 1e-6]
                rows = [(first + b * self.pace, d * self.pace, p, k, fl) for b, d, p, k, fl in lead if first + b * self.pace > -.01] + rows
            out.append((c, rows))
        return out

    def rests(self, least=.9):
        notes = sorted((b, d) for _, rows in self.tune() for b, d, *_ in rows)
        out = []
        for (b, d), (b2, _) in zip(notes, notes[1:] + [(self.b, 0)]):
            if b2 - (b + d) >= least * self.pace - 1e-6:
                out.append((b + d, b2 - b - d, self.at(b + d)))
        return out


# ==================================================================== who sits where: (kind, instrument, players, dB, track, more)
BOOK = dict(
    violins=("line", "violin", 7, 1.5, "tune", dict(seat="violin1")), violins2=("line", "violin", 6, 0, "tune", dict(seat="violin2")), highs=("line", "violin", 6, -3, "bed", dict(seat="violin1")), seconds=("line", "violin", 5, -4, "bed", dict(seat="violin2")),
    violas=("line", "viola", 4, -4, "bed", {}), cellos=("line", "cello", 4, -2, "bed", {}), basses=("line", "bass", 2, -6, "bed", {}), solo_cello=("line", "cello", 1, -3.5, "tune", dict(warm=.85)), solo_violin=("line", "violin", 1, 0, "tune", dict(seat="violin1")),
    flute=("line", "flute", 1, -1, "tune", {}), piccolo=("line", "piccolo", 1, -4, "tune", {}), oboe=("line", "oboe", 1, -1, "tune", {}), clarinet=("line", "clarinet", 1, 1, "tune", {}), clarinet2=("line", "clarinet", 1, -4, "bed", dict(seat="oboe")), bassoon=("line", "bassoon", 1, 1, "tune", {}),
    trumpet=("line", "trumpet", 1, -.5, "tune", {}), trumpet2=("line", "trumpet", 1, -3, "tune", dict(seed=2)), trumpet3=("line", "trumpet", 1, -3, "tune", dict(seed=3)), cup=("line", "trumpet", 1, 1, "tune", dict(mute="cup", seed=4)), straight=("line", "trumpet", 1, 1, "tune", dict(mute="straight", seed=5)),
    plunger=("line", "trumpet", 1, 2, "tune", dict(mute="plunger", seed=6)), harmon=("line", "trumpet", 1, 0, "tune", dict(mute="harmon", seed=7)),
    mute1=("line", "trumpet", 1, 1, "tune", dict(mute="straight", seed=5)), mute2=("line", "trumpet", 1, -1, "tune", dict(mute="cup", seed=4)),
    trem1=("line", "violin", 6, -3, "bed", dict(seat="violin1")), trem2=("line", "violin", 5, -4, "bed", dict(seat="violin2")), trem3=("line", "viola", 4, -4, "bed", {}),
    horn=("line", "horn", 1, 0, "bed", {}), horn2=("line", "horn", 1, -1, "bed", dict(seed=2)), solo_horn=("line", "horn", 1, 2, "tune", dict(seed=3)),
    trombone=("line", "trombone", 1, -3, "brass", {}), trombone2=("line", "trombone", 1, -4, "brass", dict(seed=2)), trombone3=("line", "trombone", 1, -3.5, "brass", dict(seed=3)), slide=("line", "trombone", 1, 1, "tune", dict(seed=4)),
    tuba=("line", "tuba", 1, -2, "brass", {}), solo_tuba=("line", "tuba", 1, 0, "tune", dict(seed=2)),
    xylophone=("bar", "xylophone", 1, -2, "tune", {}), glock=("bar", "glock", 1, -8, "tune", {}), celesta=("bar", "celesta", 1, -3, "tune", {}), vibes=("bar", "vibes", 1, -6, "bed", {}), marimba=("bar", "marimba", 1, -4, "bed", {}), toy=("bar", "toy", 1, -8, "bed", dict(seat="left")),
    harp=("pluck", "harp", 1, -3, "bed", {}), pizz=("pluck", "violin", 4, -3, "tune", dict(seat="violin1")), pizz2=("pluck", "violin", 4, -6, "bed", dict(seat="violin2")), pizz3=("pluck", "viola", 3, -6, "bed", dict(seat="viola")), pizz4=("pluck", "cello", 3, -5, "bed", dict(seat="cello")),
    walking=("pluck", "bass", 1, -4, "bed", dict(seat="bass")), guitar=("pluck", "guitar", 1, -8, "bed", {}), timpani=("kettle", "timpani", 1, -4, "bed", {}),
    kit=("drum", "kit", 1, 0, "bed", {}), small=("drum", "small", 1, 0, "tune", {}), pulse=("drum", "small", 1, 0, "bed", {}))
CHOIR = dict(trumpets=("trumpet", "trumpet2", "trumpet3"), trombones=("trombone", "trombone2", "trombone3"), horns=("horn", "horn2"), strings=("highs", "seconds", "violas", "cellos"), brass=("trumpet2", "trumpet3", "trombone", "trombone2"),
             mutes=("mute1", "mute2"), chicks=("pizz2", "pizz3", "pizz4"), winds=("flute", "clarinet2"), hold=("highs", "seconds", "violas"))
KIT = {"kick": -9, "snare": -9, "rim": -13, "tap": -7, "swish": -9, "hat": -19, "hat-foot": -19, "crash": -5, "splash": -7, "choke": -4, "ride": -15, "gong": -6, "block": -8, "temple1": -8, "temple2": -8, "temple3": -8, "temple4": -8, "temple5": -9, "triangle": -13, "tick": -13, "ratchet": -9,
       "whip": -5, "lid": -9, "pot": -13, "roll": -13, "tom": -9}


COMPASS = dict(mute1=(52, 84), mute2=(52, 84), trem1=(55, 96), trem2=(55, 90), trem3=(48, 88), violins=(55, 103), violins2=(55, 96), highs=(55, 96), seconds=(55, 90), violas=(48, 88), cellos=(36, 76), basses=(24, 55), solo_cello=(36, 76), solo_violin=(55, 100), flute=(60, 99), piccolo=(74, 108), oboe=(58, 91), clarinet=(50, 94), clarinet2=(50, 91), bassoon=(34, 72),
               trumpet=(52, 84), trumpet2=(52, 84), trumpet3=(52, 84), cup=(52, 84), straight=(52, 84), plunger=(52, 82), harmon=(52, 84), horn=(41, 77), horn2=(41, 77), solo_horn=(41, 77), trombone=(40, 72), trombone2=(38, 70), trombone3=(34, 70), slide=(40, 72), tuba=(26, 58), solo_tuba=(24, 62),
               xylophone=(65, 108), glock=(79, 108), celesta=(60, 108), vibes=(53, 89), marimba=(45, 96), toy=(60, 96), harp=(24, 103), pizz=(55, 98), pizz2=(55, 90), pizz3=(48, 80), pizz4=(36, 72), walking=(28, 62), guitar=(40, 80), timpani=(36, 57))


class Score:
    """The parts of a piece. Everything is written in beats; the clock knows the seconds."""

    def __init__(self, sec, clock, key=0, swing=.5, seed=0):
        self.sec, self.clock, self.key, self.swing = sec, clock, key, swing
        self.parts, self.how, self.events, self.r, self.muted = {}, {}, [], chance("hands", seed), []

    def at(self, beat, swing=None):
        w = self.swing if swing is None else swing
        i = np.floor(beat + 1e-6)
        x = beat - i
        x = x * 2 * w if x < .5 else w + (x - .5) * 2 * (1 - w)
        return self.clock(i + max(0., x))

    def write(self, who, at, text, up=0, k=0., key=True, swing=None, late=0., more=""):
        """Notes for a player, a section or a choir (a chord is shared among its players, the highest note first)."""
        rows, long = read(text) if isinstance(text, str) else (text, 0)
        up += self.key if key else 0
        for b, d, ps, s, fl in rows:
            t0 = self.at(at + b, swing) + late
            tied = "~" in fl
            gap = 1. if tied or "_" in fl else .5 if "s" in fl else .92
            t1 = self.at(at + b + d, swing) + late
            t1 = t0 + max(.045, (t1 - t0) * gap)
            s = min(1.1, s + k + (.08 if ">" in fl else 0))
            fl = fl.replace("_", "") + more
            if who in CHOIR:
                line = CHOIR[who]
                ps = sorted(ps, reverse=True)
                for i, one in enumerate(line):
                    if len(ps) > 1 or i == 0:
                        self.add(one, N(t0, t1, ps[min(i, len(ps) - 1)] + up, s, fl))
            else:
                for p in ps:
                    self.add(who, N(t0, t1, p + up, s, fl))
        return long

    def add(self, who, note):
        if who in COMPASS:                                     # what an instrument does not have it plays an octave higher or lower
            (lo, hi), p = COMPASS[who], note.p
            p += 12 * int(np.ceil(max(0, lo - p) / 12)) - 12 * int(np.ceil(max(0, p - hi) / 12))
            note = note._replace(p=p, fl=note.fl + "*" if who.startswith("trem") and "*" not in note.fl else note.fl)
        self.parts.setdefault(who, []).append(note)

    def beat(self, name, at, k=.57, who="kit", swing=None):
        """A drum. name may be a list: strokes on several beats."""
        for b in at if isinstance(at, (list, tuple, np.ndarray)) else [at]:
            self.add(who, N(self.at(b, swing), 0, name, k))

    def roll(self, a, b, k0, k1, name="roll", rate=15., who="kit", p=None):
        """A roll from beat a to beat b, louder or softer. With p: on the timpani."""
        t0, t1 = self.at(a), self.at(b)
        t = t0
        while t < t1 - .02:
            k = k0 + (k1 - k0) * (t - t0) / (t1 - t0)
            if p is None:
                self.add(who, N(t, 0, name, float(np.clip(k + self.r.normal(0, .03), .05, 1))))
            else:
                self.add("timpani", N(t, t1 + .8, p + self.key, float(np.clip(k + self.r.normal(0, .04), .05, 1))))
            t += (1 / rate) * float(np.clip(self.r.normal(1, .06), .8, 1.2))

    def swell(self, a, b, k=.6):
        """A cymbal that is played backwards by soft sticks: it grows into beat b."""
        self.add("kit", N(max(0., self.at(a)), self.at(b), "swell", k))

    def say(self, text, at=None, sec=None):
        self.events.append((round(self.at(at) if sec is None else sec, 3), text))

    def cut(self, a, b):
        """Nobody plays between two seconds: strings are held, cymbals choked."""
        self.muted.append((a, b))
        for who, row in self.parts.items():
            self.parts[who] = [q._replace(off=min(q.off, a - .01), fl=q.fl.replace("~", "")) if q.on < a else q for q in row if not (a - .02 <= q.on < b - .02)]

    # ---------------------------------------------------------------- the stage
    def play(self, tail=2.5, wet=1., long=1.35, only=None):
        st = Stage(self.sec + tail, wet, long)
        for who, row in self.parts.items():
            if only and who not in only:
                continue
            if who not in BOOK:
                raise ValueError(f"nobody here plays {who!r}: among these players there is only a real one, see players.py")
            kind, name, players, gain, track, more = BOOK[who]
            mine = self.how.get(who, {})
            gain, track = gain + mine.get("gain", 0.), mine.get("track", track)
            more = {**more, **{k: v for k, v in mine.items() if k not in ("gain", "track")}}
            row = sorted(row, key=lambda q: q.on)
            if kind == "line":
                solo = []
                for q in row:                                  # one player plays one note at a time
                    if solo and q.on < solo[-1].off - .001:
                        solo[-1] = solo[-1]._replace(off=max(solo[-1].on + .03, q.on))
                    solo.append(q)
                st.play(name, solo, gain, track, players, **more)
                continue
            seat, r = more.get("seat", name), chance("hands", who)
            if kind == "drum":
                buses = {}
                for i, q in enumerate(row):
                    bus = buses.setdefault("all", st.bus())
                    g = db(KIT.get(q.p, -5) + O.LEVEL.get(q.p if q.p in O.LEVEL else "temple3" if str(q.p).startswith("temple") else "crash", -12))
                    if q.p == "swell":
                        y = O._metal(chance("swell"), q.off - q.on + .6, 380, 400, 12000, 3., .0, .1)
                        t = np.arange(len(y)) / RATE
                        y = y / np.abs(y).max() * np.clip(t / (q.off - q.on), 0, 1) ** 2.6 * np.exp(-np.clip(t - (q.off - q.on), 0, 9) / .10) * db(36 * (q.k - .57))
                        lay(bus, (y * db(-10 + O.LEVEL["crash"])).astype("f4"), q.on)
                        continue
                    y = drum(q.p, round(float(np.clip(q.k + r.normal(0, .025), .05, 1.1)) * 25) / 25, int(r.integers(5)) if q.p != "tick" else i % 2)
                    lay(bus, y * np.float32(g), q.on + r.normal(0, .0022) + (.004 if q.p in ("tap", "snare") else 0))
                for bus in buses.values():
                    st.line(bus, seat, gain, track)
                continue
            groups = [(i, st.bus()) for i in range(players)]
            for q in row:
                k = float(np.clip(q.k + r.normal(0, .025), .05, 1.1))
                for i, bus in groups:
                    t = q.on + (r.normal(0, .0075) if players > 1 else r.normal(0, .003))
                    if kind == "bar":
                        y = bar(name, int(q.p), round(k * 20) / 20, int(r.integers(3)))
                        if "t" in q.fl or "*" in q.fl:         # a tremolo with two mallets
                            u = 0.
                            while u < q.off - q.on:
                                lay(bus, bar(name, int(q.p) if int(u * 13) % 2 == 0 or "*" in q.fl else int(q.p) + 2, round(k * (.85 + .15 * r.random()) * 20) / 20, int(r.integers(3))), t + u)
                                u += 1 / 13.
                            continue
                    elif kind == "pluck":
                        long_ = {"bass": q.off - q.on + .05, "guitar": q.off - q.on, "harp": 9.}.get(name, 9.)
                        y = pluck(name, int(q.p), round(k * 20) / 20, i * 3 + int(r.integers(2)), round(min(long_, 4.) * 10) / 10 if long_ < 9 else 9.)
                    else:
                        y = kettle(int(q.p), round(k * 20) / 20, 1.7, int(r.integers(4)), -7 if "\\" in q.fl else 0)
                    lay(bus, y, t)
            level = O.LEVEL.get("kettle" if kind == "kettle" else "pluck " + name if kind == "pluck" else name, -20)
            for i, bus in groups:
                sh = (r.normal(0, .5), r.normal(0, .4)) if players > 1 else (0., 0.)
                st.line(bus, seat, gain + level - 10 * np.log10(players), track, sh)
        return st


# ==================================================================== what an orchestra does all the time
def near(pc, to, lo, hi):
    """The note of a name (0 to 11) that lies next to another one."""
    can = [p for p in range(lo, hi + 1) if p % 12 == pc % 12]
    return min(can or [lo + (pc - lo) % 12], key=lambda p: (abs(p - to), p))


def tones(c, lo, hi):
    return [p for p in range(lo, hi + 1) if p % 12 in c[2]]


def scale(c):
    """The notes one can run through while a chord sounds: the white keys, bent where the chord bends them."""
    white = (0, 2, 4, 5, 7, 9, 11)
    return set(c[2]) | {w for w in white if not any((w - x) % 12 in (1, 11) and x not in white for x in c[2])}


def run(s, who, c, a, b, to, per=4, k=(.4, .7), more="", down=False):
    """A run that arrives at the note `to` on beat b (that note itself is not played)."""
    n, on = max(1, int(round((b - a) * per))), sorted(scale(c))
    row, p = [], to
    for _ in range(n):
        p += 1 if down else -1
        while p % 12 not in on:
            p += 1 if down else -1
        row.append(p)
    row = row[::-1]
    s.write(who, 0, [(a + i / per, 1 / per, [p], k[0] + (k[1] - k[0]) * i / n, more or ("~" if n > 1 and i < n - 1 else "")) for i, p in enumerate(row)], swing=.5)


def walk(s, f, a, b, who="walking", lo=30, hi=50, k=.57, four=True):
    """A bass that walks: the chord's own note where a chord begins, a step beside the next one just before it, notes of the chord between."""
    p, i, rows, step = 38, 0, [], 1 if four else 2
    for beat in range(int(a), int(b), step):
        c, nxt = f.at(beat), f.at(beat + step)
        new = beat == a or c is not f.at(beat - step) or f.pos(beat) == 0
        if new:
            p1 = near(c[0], p, lo, hi)
        elif nxt is not c and four:
            goal = near(nxt[0], p, lo, hi)
            p1 = goal + (1 if p > goal else -1) if abs(p - goal) != 1 else near(c[2][2 % len(c[2])], p, lo, hi)
        else:
            can = [x for x in (near(q, p + d, lo, hi) for q in c[2][:4] for d in (-5, 5)) if x != p]
            p1 = min(can, key=lambda x: abs(abs(x - p) - 4) + .3 * abs(x - 40) + (2 if x % 12 == c[2][1] and f.pos(beat) == 2 else 0))
        p, i = p1, i + 1
        rows.append((beat, step * .98, [p], k + (.05 if f.pos(beat) in (0, 2) else 0), ""))
    s.write(who, 0, rows)


def oompah(s, f, a, b, low=("tuba", "basses"), high=("horn", "horn2", "trombone"), k=.55, lo=52, hi=67, per=1., late=0., drop=0):
    """Bass on one and three, a short chord on two and four. per: beats from the bass to the chord."""
    before, beat, i, p0 = None, float(a), 0, 38
    while beat < b - 1e-6:
        c = f.at(beat)
        if i % 2 == 0:
            root = i % 4 == 0 or c is not f.at(beat - 2 * per) or f.pos(beat) == 0
            p = near(c[0] if root else c[2][2 % len(c[2])], p0 if root else p0 - 2, 29, 45)
            p0 = p if root else p0
            for j, who in enumerate(low):
                s.write(who, 0, [(beat, per * .8, [p - (12 if j and p - 12 >= 26 and who == "basses" else 0) - drop], k + (.05 if root else 0), "s" if per < .8 else "")], late=late)
        elif high:
            before = spread(c, lo, hi, len(high), before)
            for who, p in zip(high, before[::-1]):
                s.write(who, 0, [(beat, per * .5, [p], k - .08, "s")])
        beat, i = beat + per, i + 1


def pad(s, f, a, b, who, lo, hi, n=4, k=.4, more="_"):
    """Long chords. Nobody jumps who can stay."""
    before, rows = None, []
    for at, long, c in f.harm:
        x, y = max(a, at), min(b, at + long)
        if y - x > .1:
            before = spread(c, lo, hi, n, before)
            rows.append((x, y - x, before, k, more))
    s.write(who, 0, rows)


def chop(s, f, a, b, who, lo, hi, n=3, k=.4, at=(1, 3), long=.3, more="s"):
    """Short chords on some beats of every bar."""
    before = None
    for beat in range(int(a), int(b)):
        for x in at:
            if int(x) == f.pos(beat):
                t = beat + x - int(x)
                before = spread(f.at(t), lo, hi, n, before)
                s.write(who, 0, [(t, long, before, k, more)])


def brushes(s, f, a, b, k=.5):
    """Two brushes on a snare drum, a foot on the hats."""
    for beat in range(int(a), int(b)):
        p = f.pos(beat) % 4
        s.beat("swish", beat + .02, k - .08 if p in (0, 2) else k - .14)
        s.beat("tap", beat, k if p in (1, 3) else k - .16)
        if p in (1, 3):
            s.beat("tap", beat + .5, k - .20)
            s.beat("hat-foot", beat, k - .05)
        if p == 0:
            s.beat("kick", beat, k - .25)


def march(s, f, a, b, k=.6, crash=True):
    """The drummer of a big band in a two step."""
    for beat in range(int(a), int(b)):
        p, c = f.pos(beat) % 4, f.cell(beat)
        s.beat("kick" if p in (0, 2) else "snare", beat, k if p else k + .05)
        s.beat("hat", [beat, beat + .5], k - .15)
        if p == 3 and c.i in (3, 7, 0) and c.kind != "vamp":
            s.beat("snare", [beat + .5, beat + .75], k - .12, swing=.5)
        if crash and p == 0 and (beat == a or c.i in (0, 4) and c.kind != "vamp"):
            s.beat("crash", beat, k + .05)


def block(s, f, rows, who, up=0, k=0.):
    """A tune in block chords: the first player has the tune, the others stand under it."""
    for b, d, p, k0, fl in rows:
        low = below(p[0], f.at(b), len(who) - 1)
        for name, q in zip(who, [p[0], *low]):
            s.write(name, 0, [(b, d, [q], k0 + k - (0 if name == who[0] else .05), fl)], up=up)


def grow(s, who, a, b, ps, k0, k1, more="", parts=8):
    """One long tone that gets louder (or softer)."""
    a = max(0., a)
    d = (b - a) / parts
    s.write(who, 0, [(a + i * d, d, ps, k0 + (k1 - k0) * (i / (parts - 1)) ** 1.3, more + ("~" if i + 1 < parts else "_")) for i in range(parts)], swing=.5)


def comment(s, gap, how, k=.5):
    """What the others say while the tune breathes."""
    b, d, c = gap
    high, mid, low = tones(c, 76, 90), tones(c, 62, 76), tones(c, 43, 57)
    if how == "pizz":
        s.write("pizz", 0, [(b, .3, [high[1], high[0] - 12], k, "s"), (b + .5, .3, [high[0], mid[-2]], k - .06, "s")])
    elif how == "xylophone":
        run(s, "xylophone", c, b, b + .75, high[2], 4, (k - .1, k))
        s.write("xylophone", 0, [(b + .75, .25, [high[2]], k + .05, "s")])
    elif how == "winds":
        for who, x in ("flute", high[2]), ("clarinet", mid[-1]):
            run(s, who, c, b, b + .75, x, 4, (k - .1, k + .05))
            s.write(who, 0, [(b + .75, .3, [x], k + .1, "s>")])
    elif how == "wah":
        s.write("plunger", 0, [(b, min(.9, d * .9), [mid[-3]], k, "wu")])
    elif how == "wahs":
        s.write("plunger", 0, [(b, .45, [mid[-3]], k, "w"), (b + .5, .45, [mid[-4]], k - .04, "w")])
    elif how == "bassoon":
        s.write("bassoon", 0, [(b, .3, [low[-1]], k, "s"), (b + .5, .3, [low[-3]], k, "s")])
    elif how == "celesta":
        s.write("celesta", 0, [(b, .5, [high[1], high[3]], k - .05, ""), (b + .5, .5, [high[2]], k - .1, "")])
    elif how == "glock":
        s.write("glock", 0, [(b, .5, [high[-1]], k, ""), (b + .5, .5, [high[-2]], k - .05, "")])
    elif how == "horns":
        s.write("horns", 0, [(b, .4, [mid[-2], mid[-4]], k, "s>"), (b + .5, .5, [mid[-1], mid[-3]], k, ">")])


def blow(s, beat, k=.95, long=1.5, c="C6", top=72, crash="crash", quiet=()):
    """Everybody, once."""
    c = chord(c)
    v = lambda lo, hi, n: spread(c, lo, hi, n)
    top = near(c[1], top, 60, 90)
    parts = dict(violins=[top + 12], violins2=[top + 12 - (12 - 7 if (c[1] + 7) % 12 in c[2] else 12)], trumpet=[top], trumpet2=below(top, c, 1), trumpet3=below(top, c, 2)[1:], horn=v(55, 67, 2)[1:], horn2=v(55, 67, 2)[:1], trombone=v(52, 62, 1), trombone2=v(47, 57, 1), trombone3=[near(c[1], 48, 40, 52)],
                 violas=v(55, 67, 2), cellos=[near(c[1], 48, 38, 55)], tuba=[near(c[0], 34, 27, 40)], basses=[near(c[0], 34, 28, 40)], flute=[top + 12], clarinet=below(top + 3, c, 1))
    for who, ps in parts.items():
        if who not in quiet:
            s.write(who, 0, [(beat, long, ps, k, ">")])
    s.write("timpani", 0, [(beat, 1, [near(c[1], 40, 38, 52)], k, "")])
    s.write("glock", 0, [(beat, 1, [top + 12, top + 19], k - .2, "")])
    s.beat("kick", beat, k)
    s.beat("snare", beat, k - .1)
    if crash:
        s.beat(crash, beat, k)


# ==================================================================== twelve pieces
class Order:
    """What somebody wants: a mood, its length, and what must meet the picture."""

    def __init__(self, mood, sec, hits, speech, home, beat, number):
        self.mood, self.m, self.speech, self.th, self.number = mood, MOODS[mood], speech, theme_of(home), number
        self.beat = (beat or self.m["beat"]) / 24
        self.sec = float(sec) if sec else self.usual()
        self.hits = [(float(a), KNOWS.get(w or "", w)) for a, w in sorted(((h, None) if not isinstance(h, (list, tuple)) else (h[0], h[1] if len(h) > 1 else None)) for h in hits) if 0 < a <= self.sec + .01] if hits else []

    def usual(self):
        """The length with which every beat lies on a whole picture (but for the last bar, if it slows down)."""
        x = np.linspace(0, 8, 4001)
        slow = 1 + self.m["broad"] * np.clip(x / 4, 0, None) ** 1.2
        behind = np.interp(4, np.r_[0, np.cumsum(np.diff(x) / ((slow[1:] + slow[:-1]) / 2))], x) if self.m["broad"] else 4.
        return round((self.m["beats"] - 4 + behind) * self.beat, 3)

    def score(self, marks, natural=None, whole=4, light=False):
        """A clock through the marks, and an empty score. The last bar takes a breath before it arrives. light: the hits are only accents, they may fall on the second eighth."""
        base, broad = natural or (lambda t: self.beat), self.m["broad"]
        wide = self.usual() - (self.m["beats"] - 4) * self.beat if broad else 1.
        marks = [x for x in marks if .15 < x < self.sec - .15]
        slow = lambda t: base(t) * (1 + broad * max(0., (t - self.sec + wide) / (4 * self.beat)) ** 1.2)
        free = {t for (t, w), before in zip(self.hits, [None, *self.hits]) if w != "hush" and (before is None or before[1] != "hush")} if light else ()
        clock, at, end = time_of(self.sec, marks, slow, whole, free, self.m["swing"])
        s = Score(self.sec, clock, self.m["key"], self.m["swing"], (self.mood, self.number))
        s.marks, s.end = dict(zip(marks, at)), end
        return s


KNOWS = {"": "", "hit": "", "accent": "", "stop": "hush", "hush": "hush", "go": "", "in": ""}


def parts_of(s, q):
    """The stretches between two silences: [(first beat, last beat, does it end by being stopped?)]."""
    out, a = [], 0
    for t, w in q.hits:
        if t not in s.marks:
            continue
        b = s.marks[t]
        if a is None:
            a = b
        elif w == "hush":
            out.append((a, b, True))
            a = None
    if a is not None:
        out.append((a, s.end, False))
    return out


def accents(s, q, f, a, b, k=.6):
    """A hit inside a stretch: the band leans on it."""
    for t, w in q.hits:
        beat = s.marks.get(t)
        if w != "hush" and beat is not None and a < beat < b:
            c = f.at(beat)
            for who, p in zip(("trombone", "trombone2", "horn"), spread(c, 52, 67, 3)[::-1]):
                s.write(who, 0, [(beat, .5, [p], k, "s>")])
            s.write("pizz4", 0, [(beat, .5, [near(c[0], 43, 36, 50)], k, "")])
            s.write("xylophone", 0, [(beat, .5, tones(c, 74, 88)[-2:], k - .05, "")])
            s.beat("kick", beat, k)
            s.beat("splash", beat, k - .1)


def stopped(s, f, beat):
    """The band is stopped: one short chord on the beat, then nothing."""
    c = f.at(beat)
    s.write("pizz", 0, [(beat, .3, tones(c, 67, 80)[-2:], .6, "s")])
    s.write("pizz4", 0, [(beat, .3, [near(c[0], 43, 36, 50)], .66, "s")])
    s.write("walking", 0, [(beat, .2, [near(c[0], 38, 30, 46)], .66, "")])
    s.beat("block", beat, .55, who="small")
    s.beat("choke", beat, .45)


def _stroll(q):
    s = q.score([t for t, _ in q.hits], light=True)
    n = 0
    for a, b, open_ in parts_of(s, q):
        intro = (2 if b - a >= 40 else 1 if b - a >= 24 else 0) if a == 0 else 0
        f = Form(q.th, flow(b - a, intro, a) if open_ else plan(b - a, intro, a), "C69")
        half = a + 4 * intro + 16
        walk(s, f, a, min(half, b), four=False)
        walk(s, f, min(half, b), b, k=.55)
        brushes(s, f, a, b, .48)
        chop(s, f, a, b, "guitar", 52, 66, 3, .40, (0, 1, 2, 3), .55, "")
        chop(s, f, a, b, "vibes", 57, 72, 3, .36, (1.5,) if n % 2 == 0 else (0, 2.5), .8, "")
        for c, rows in f.tune():
            low = c.kind == "tune" and (c.i < 4 or c.turn % 2 == 0)
            if c.kind == "middle":
                s.write("celesta" if c.i % 4 < 2 else "flute", 0, rows, up=12 if c.i % 4 < 2 else 0, k=-.08)
            elif low:
                s.write("clarinet", 0, rows, up=-12, k=-.02)
            else:
                s.write("cup", 0, rows, k=-.04)
                s.write("clarinet", 0, [(b0, d, [below(p[0], f.at(b0), 2)[-1]], k0, fl) for b0, d, p, k0, fl in rows], up=-12 if rows[0][2][0] > 84 else 0, k=-.14)
        for i, gap in enumerate(f.rests()):
            comment(s, gap, ("pizz", "wah", "celesta", "bassoon", "xylophone", "pizz")[(i + n) % 6], .42)
        accents(s, q, f, a, b, .52)
        if open_:
            stopped(s, f, b)
            s.say("stops", b)
        else:
            s.write("walking", 0, [(b, 1.5, [36], .6, "")])
            s.write("pizz", 0, [(b, .3, [72, 76], .55, "s")])
            s.write("vibes", 0, [(b, 2, [64, 69, 74], .45, "")])
            s.write("celesta", 0, [(b, 1, [84, 91], .4, "")])
            s.write("clarinet", 0, [(b, 1.2, [60], .5, "")])
            s.beat("tap", b, .4)
        n += 1
    return s


def _shabby(q):
    s = q.score([t for t, _ in q.hits], light=True)
    s.how.update(clarinet=dict(tune=-34, still=2.6), solo_tuba=dict(tune=12, still=2.2), tuba=dict(tune=9, still=2., track="bed"))
    for a, b, open_ in parts_of(s, q):
        f = Form(q.th, flow(b - a, 1 if b - a > 34 else 0, a) if open_ else plan(b - a, 1 if b - a > 34 else 0, a), "C6")
        sings = [c.kind == "tune" and c.i >= 4 for c in f.cells]
        for c, low in zip(f.cells, sings):
            if not low:                                        # oom, and the poor man's cymbal
                oompah(s, f, c.at, c.at + c.beats, ("tuba",), (), .50, late=.030)
            else:
                oompah(s, f, c.at, c.at + c.beats, ("pizz4",), (), .40)
            chop(s, f, c.at, c.at + c.beats, "toy", 60, 74, 2, .36, (1, 3), .3)
            s.beat("lid", [c.at + x for x in (1, 3) if x < c.beats], .30)
            s.beat("tap", [c.at + x for x in range(c.beats)], .22)
        s.beat("lid", b - 1, .42)
        for c, rows in f.tune():
            if c.kind == "tune" and c.i >= 4:
                s.write("solo_tuba", 0, rows, up=-36 if min(p[0] for _, _, p, _, _ in rows) >= 64 else -24, k=0, late=.02)
                if c.i == 6 and c.at + 4 == f.b and not open_:
                    s.write("clarinet", 0, rows, k=-.06)
            else:
                rows = [(b0, d, p, k0, fl + ("u" if d >= 1 else "")) for b0, d, p, k0, fl in rows]
                s.write("clarinet", 0, rows, k=-.03)
                if c.i == 3:                                   # the reed squeaks
                    s.write("clarinet", 0, [(c.at - .12, .10, [rows[-1][2][0] + 24], .34, "")])
        for i, gap in enumerate(g for g in f.rests() if f.cell(g[0]).i >= 4):
            b0, d, c = gap
            s.write("clarinet", 0, [(b0 + .1, .3, tones(c, 72, 84)[-1:], .42, "s"), (b0 + .6, .3, tones(c, 72, 84)[-2:-1], .36, "su")])
        for t, w in q.hits:
            beat = s.marks.get(t)
            if w != "hush" and beat is not None and a < beat < b:      # something falls: a lid, and the tuba is startled
                s.beat("lid", beat, .62)
                s.beat("pot", beat, .40, who="small")
                s.write("tuba", 0, [(beat, .3, [near(f.at(beat)[0], 40, 34, 48)], .66, "s>")])
                s.write("toy", 0, [(beat, .3, tones(f.at(beat), 72, 88)[-2:], .5, "s")])
        if open_:
            s.write("tuba", 0, [(b, .4, [36], .6, "s")])
            s.beat("lid", b, .45)
        else:                                                  # the last note is wrong, and then nearly right
            s.write("clarinet", 0, [(b, .8, [73], .50, "~"), (b + .8, 1.4, [72], .42, "/b")])
            s.write("solo_tuba", 0, [(b + .12, 1.5, [36], .58, "\\")])
            s.write("toy", 0, [(b, .5, [72, 75], .45, "")])
            s.beat("pot", b + 2.5, .35, who="pulse")
            s.say("the clarinet lands on a wrong note", b)
    return s


def _scribble(q):
    """Hits: the DA of the ta-da; when it begins to sag."""
    b8 = q.beat
    da = q.hits[0][0] if q.hits else min(q.sec * .62, max(b8 * 4, q.sec - 2.33))
    stop = da - 2 * b8 if da > 5 * b8 else da * .7
    sag = q.hits[1][0] if len(q.hits) > 1 else da + min(1., .45 * (q.sec - da))
    beats = max(2, int(round(stop / b8)))
    s = Score(q.sec, Clock([(0, 0.), (beats, stop), (beats + 1, stop + b8), (beats + 2, da)] + [(beats + 2 + i, da + i * b8) for i in range(1, 40)]), q.m["key"], .5, (q.mood, q.number))
    s.marks, s.end = {da: beats + 2}, s.clock.beat(q.sec)
    hook = [p[0] for _, _, p, _, _ in read(q.th["tune"][0][2])[0] + read(q.th["tune"][0][1])[0]][:4]
    for i in range(beats):                                     # the hook, four times as fast, one key higher on every beat
        up, k = i % 12, .48 + .30 * i / beats
        turn = hook if i % 2 == 0 else [hook[3], hook[2], hook[1] + 3, hook[0] + 5]
        sixteen = [(i + j / 4, .25, [p], k + (.08 if j == 0 else 0), "s") for j, p in enumerate(turn)]
        s.write("violins", 0, sixteen, up=up + (12 if i >= beats * .55 else 0))
        s.write("violins2", 0, sixteen, up=up)
        s.write("xylophone", 0, sixteen, up=up + 12, k=-.04)
        if i % 4 == 3:
            s.write("flute", 0, [(i + j / 6, 1 / 6, [79 + up + j], k, "~" if j < 5 else "") for j in range(6)])
        else:
            s.write("clarinet", 0, [(i + j / 4, .25, [hook[(j * 3) % 4] - (0 if j % 2 else 12)], k - .04, "s") for j in range(4)], up=up)
        root = 36 + up
        s.write("pizz4", 0, [(i, .3, [root + 12], k + .06, "s")])
        s.write("walking", 0, [(i, .3, [root], k + .04, ""), (i + .5, .3, [root + 7], k - .05, "")])
        s.write("bassoon", 0, [(i, .3, [root + 12], k, "s"), (i + .5, .3, [root + 18], k - .05, "s")])
        s.write("horns", 0, [(i + .5, .25, [root + 22, root + 28], k - .06, "s")])
        s.beat("temple%d" % (1 + 2 * (i % 2)), i, k, who="small")
        s.beat("temple5", i + .5, k - .08, who="small")
        s.beat("snare", [i + j / 4 for j in range(4)], .22 + .3 * i / beats)
        if i % 4 == 0:
            s.beat("splash", i, k - .1)
    s.beat("block", beats, .8, who="small")
    s.write("pizz", 0, [(beats, .2, [79], .75, "s")])
    s.write("walking", 0, [(beats, .2, [43], .7, "")])
    s.cut(stop + .10, da - .36 * b8)
    d = beats + 2
    brass = dict(trumpet=79, trumpet2=76, trumpet3=72, trombone=67, trombone2=64, trombone3=60, horn=64, horn2=60, tuba=36)
    held, end = s.clock.beat(sag), s.clock.beat(q.sec) - 1.1
    for who, p in brass.items():
        s.write(who, 0, [(d - .34, .22, [p - (5 if who != "tuba" else 0)], .74, "s>")])
        z = max(.5, end - held + s.r.uniform(-.3, .25))
        s.write(who, 0, [(d, max(.3, held - d), [p], .84, ">~"), (held, z * .3, [p], .81, "~"), (held + z * .3, z * .3, [p], .74, "b~"), (held + z * .6, z * .4, [p], .58, "b")])
    s.write("violins", 0, [(d, max(.3, held - d), [84], .8, ">~"), (held, .7, [84], .75, "~"), (held + .7, .9, [84], .58, "b")])
    s.write("timpani", 0, [(d - .34, .2, [43], .6, ""), (d, 1, [36 + 12], .9, "")])
    s.beat("snare", d - .34, .6)
    s.beat("snare", d, .8)
    s.beat("crash", d, .85)
    s.write("glock", 0, [(d, 1, [84, 88], .6, "")])
    z = s.clock.beat(q.sec)
    s.write("solo_tuba", 0, [(z, .5, [29], .60, "\\s")])
    s.write("walking", 0, [(z, .3, [31], .6, "")])
    s.beat("pot", z, .55, who="small")
    s.say("it breaks off", beats)
    s.say("ta-DA", d)
    s.say("it begins to sag", sec=sag)
    s.say("plop", z)
    s.end = z
    return s


def _shock(q):
    """Hits: the stab."""
    at = q.hits[0][0] if q.hits else min(.5, q.sec * .3)
    s = Score(q.sec, Clock([(0, at - q.beat * 4), (4, at), (60, at + 56 * q.beat)] if at < 1.1 else [(0, 0.), (4, at), (60, at + 56 * q.beat)]), 0, .5, (q.mood, q.number))
    s.marks, s.end = {at: 4}, s.clock.beat(q.sec)
    sec = lambda t: s.clock.beat(t)
    inhale = min(.5, at * .9)
    if at >= 1.1:                                              # first there is hope
        lead = [p[0] for _, _, p, _, _ in read(q.th["tune"][0][2])[0] + read(q.th["tune"][0][1])[0]][:3]
        a, b = 0., at - inhale - .05
        step = (b - a) / 5
        s.write("solo_violin", 0, [(sec(a + .02), sec(a + step) - sec(a), [lead[0] + 12], .42, "~"), (sec(a + step), sec(a + 2 * step) - sec(a + step), [lead[1] + 12], .46, "~"), (sec(a + 2 * step), sec(a + 4 * step) - sec(a + 2 * step), [lead[2] + 12], .52, "~"),
                                    (sec(a + 4 * step), sec(b) - sec(a + 4 * step), [lead[2] + 11], .44, "/")])
        s.write("strings", 0, [(sec(a + 2 * step), sec(a + 4 * step) - sec(a + 2 * step), [71, 67, 60, 48], .30, "~"), (sec(a + 4 * step), sec(b) - sec(a + 4 * step), [70, 66, 60, 47], .30, "")])
        s.write("celesta", 0, [(sec(a + 2 * step), 1, [84, 91], .4, "")])
    s.swell(sec(at - inhale), 4, .66)
    for who, p, q0 in ("highs", 76, 88), ("seconds", 70, 85), ("violas", 64, 80), ("cellos", 52, 66):
        s.write(who, 0, [(sec(at - inhale), sec(at - .03) - sec(at - inhale), [p], .45, "*~"), (sec(at - .03), .1, [q0], .6, "/*")], key=False)
    s.roll(sec(at - inhale), 4, .2, .7, p=38)
    stab = dict(trumpet=83, trumpet2=78, trumpet3=77, straight=84, trombone=66, trombone2=59, trombone3=54, horn=71, horn2=65, tuba=30, violins=96, violins2=95, violas=83, cellos=53, basses=30, flute=95, piccolo=96, clarinet=89, oboe=83)
    for who, p in stab.items():
        s.write(who, 0, [(4, .55, [p], .98, ">s" if who in ("violins", "violins2", "violas", "cellos") else ">")], key=False)
    s.write("xylophone", 0, [(4, .3, [96, 89], .95, "")], key=False)
    s.write("timpani", 0, [(4, 1, [42], 1., "")], key=False)
    s.write("harp", 0, [(4, 1, [30, 36, 42], .9, "")], key=False)
    s.beat("whip", 4, .85)
    s.beat("kick", 4, .95)
    s.beat("choke", 4, .9)
    s.beat("gong", 4, .62)
    z = s.end
    shake = min(z - .6, sec(at + 2.2))                         # what is left: a cluster that shivers and creeps away
    if shake - 4 > 1.:
        for who, p, q0 in ("highs", 89, 82), ("seconds", 88, 81), ("violas", 78, 73), ("cellos", 66, 59):
            s.write(who, 0, [(4.7, shake - 4.7, [p], .50, "*~"), (shake, .8, [q0], .16, "/*")], key=False)
        s.write("harmon", 0, [(5.4, max(.6, shake - 5.6), [77], .46, "bv")], key=False)
        s.write("bassoon", 0, [(shake - .2, .4, [42], .5, "s"), (shake + .6, .4, [41], .46, "s"), (z - .02, .4, [36], .5, "s")], key=False)
    s.write("walking", 0, [(z, .4, [30], .55, "")], key=False)
    s.write("pizz4", 0, [(z, .4, [42], .5, "s")], key=False)
    s.say("breathes in", sec(at - inhale))
    s.say("the stab", 4)
    s.say("the last plop", z)
    return s


def _gallop(q):
    """Four steps, each faster and half a tone higher. It stops dead at its end."""
    speeds = np.array([14, 12, 10, 8]) / 14 * q.beat
    share = np.r_[0, np.cumsum(speeds) / speeds.sum()] * q.sec
    natural = lambda t: float(speeds[min(3, int(np.searchsorted(share, t, "right")) - 1)])
    s = q.score([t for t, _ in q.hits], natural, whole=2, light=True)
    edge = [0] + [int(round(s.clock.beat(x) / 2)) * 2 for x in share[1:4]] + [s.end]
    for j, (a, b) in enumerate(zip(edge, edge[1:])):
        n = (b - a) // 2
        if n < 1:
            continue
        s.key = q.m["key"] + j
        last = j == 3
        row = ([0] + SOME[3] if n == 4 else SOME[min(n, 7)]) if last else [(i + (4 if j % 2 else 0)) % 8 for i in range(n)]
        row = [i % 8 for i in range(max(0, n - len(row)))] + list(row)
        cells = [Cell(a + 2 * i, 2, "tune", x, 1) for i, x in enumerate(row)]
        f = Form(q.th, cells, "C6", lead=j > 0, pace=.5)
        k = .50 + .10 * j
        for beat in np.arange(a, b, 1.):                       # bass on the beat, chord behind it
            c = f.at(beat)
            p = near(c[0] if beat % 2 == 0 else c[2][2 % len(c[2])], 38, 30, 45)
            for who in ("walking", "pizz4") + (("tuba",) if j else ()) + (("trombone3",) if j == 3 else ()):
                s.write(who, 0, [(beat, .4, [p + (12 if who in ("pizz4", "trombone3") else 0)], k + .04, "s")], swing=.5)
            v = spread(f.at(beat + .5), 57, 72, 3)
            s.write("pizz2", 0, [(beat + .5, .25, v, k - .04, "s")])
            if j:
                for who, p in zip(("horn", "horn2", "trombone"), v[::-1]):
                    s.write(who, 0, [(beat + .5, .22, [p], k - .10, "s")])
            s.beat("temple1", beat, k, who="pulse")
            s.beat("temple3", [beat + .5, beat + .75], k - .10, who="pulse")
            s.beat("tap" if j < 1 else "snare", [beat + .5, beat + .75], k - .18)
            s.beat("kick", beat, k - .10)
            if j > 1:
                s.beat("hat", [beat, beat + .25, beat + .5, beat + .75], k - .2)
        for c, rows in f.tune():
            short = [(b0, d, p, k0, fl if d < .6 else fl + "s") for b0, d, p, k0, fl in rows]
            s.write("xylophone", 0, short, up=12, k=k - .60)
            s.write("clarinet", 0, short, k=k - .60)
            if j >= 1:
                s.write("violins", 0, short, up=12, k=k - .58)
                s.write("flute", 0, short, up=12, k=k - .60)
            if j >= 2:
                block(s, f, short, ("trumpet", "trumpet2", "trumpet3"), k=k - .62)
            if j >= 3:
                s.write("piccolo", 0, short, up=24, k=k - .62)
                s.write("violins2", 0, short, k=k - .56)
        for g in f.rests(.9):
            b0, d, c = g
            who = ("bassoon", "clarinet2", "straight", "piccolo")[j]
            hi = tones(c, *((48, 60), (64, 76), (67, 79), (84, 96))[j])
            s.write(who, 0, [(b0, .22, hi[-1:], k, "s"), (b0 + .25, .22, hi[-2:-1], k, "s")])
        if j:
            s.beat("splash" if j < 3 else "crash", a, k)
        if j < 3 and b - a >= 4:                               # one bar before the next key everybody pushes
            s.beat("snare", [b - .5 + i / 8 for i in range(4)], k, swing=.5)
        s.say(f"step {j + 1}", a)
    s.key = q.m["key"] + 3
    c = chord("G7")
    if s.end - edge[3] >= 4:                                   # up, up, and then nothing
        for who, to in ("violins", 91), ("flute", 91), ("xylophone", 91), ("piccolo", 103):
            s.parts[who] = [n for n in s.parts.get(who, []) if n.on < s.at(s.end - 1) - .01]
            run(s, who, c, s.end - 1, s.end, to, 8 if who != "xylophone" else 4, (.7, .95), "s" if who == "xylophone" else "")
        s.roll(s.end - 1, s.end, .5, .9)
    for t, w in q.hits:
        b = s.marks.get(t)
        if b is None or b >= s.end:
            continue
        s.key = q.m["key"] + int(np.searchsorted(edge, b, "right")) - 1
        k = .72 + .06 * (np.searchsorted(edge, b, "right") - 1)
        s.beat("whip", b, k)
        s.beat("choke", b, k - .1)
        s.write("timpani", 0, [(b, 1, [48], k, "")])
        for who, p in ("trombone", 64), ("trombone2", 58), ("straight", 76), ("trumpet3", 70):
            s.write(who, 0, [(b, .3, [p], k, "s>")])
        s.say("blow", b)
    s.say("stops dead", s.end)
    s.cut(q.sec, q.sec + 9)
    s.dead = True
    return s


def questions(th):
    """The hook as a question, its end goes up: (chord, clarinet, what the celesta answers one octave higher, upbeat)."""
    names = "C C# D D# E F F# G G# A A# B".split()
    h = [p[0] for _, _, p, _, _ in read(th["tune"][0][2])[0] + read(th["tune"][0][1])[0]][:4]
    at = min(range(h[2] - 6, h[2] + 7), key=lambda p: (abs(p - 76) if p % 12 in (4, 11) else 99))      # the question is asked on E or B
    say = lambda p: names[p % 12] + str(p // 12 - 1)
    up = lambda d: f"{say(h[0] + d)}:.5 {say(h[1] + d)}:.5"
    ask = lambda p, long: f"{say(p)}:1.5 {say(p + 2)}:{long}"
    ans = lambda p, top: f"-:1.5 {say(p + 12)}:.5 {say(p + 14)}:.5 {say(top)}:1.5"
    d, lower = at - h[2], at - (3 if at % 12 == 4 else 2)
    return [("Cmaj7#11", ask(at, 1.7), ans(at, at + 19), up(d)), ("Am9", "-:4", "-:2 G5:.5 A5:.5 E6:1", ""), ("A7#11", ask(lower, 1.7), ans(lower, lower + 18), up(lower - h[2])), ("Dm9", "-:4", "-:2 A5:.5 B5:.5 F6:1", ""),
            ("Dm9", "F5:1.5 E5:.5 C5:1.6", "-:3 E6:.5 G6:.5", "A4:.5 B4:.5"), ("Fm6", "D5:1.5 C5:.5 Ab4:1.6", "-:3 C6:.5 F6:.5", ""), ("Em7", "-:.5 B4:.5 E5:.5 G5:.5 F#5:1.8", "", ""), ("A7#5", "-:4", "-:1 F6:.5 C#6:.5 A5:.5 F5:.5 G5:1", ""),
            ("Dm9", "-:1 A4:.5 C5:.5 E5:2", "", ""), ("G9sus4", "D5:3", "-:2.5 A5:.5 C6:.5 D6:.5", ""), ("Cmaj7#11", "E5:3.4", "-:1 B5:.5 D6:.5 F#6:2", "G4:.5 A4:.5"), ("G9sus4", "-:4", "-:2 D6:.5 A5:.5 G5:1", "")]


def _puzzle(q):
    s = q.score([t for t, _ in q.hits], light=True)
    s.how.update({w: dict(mute="sordino") for w in ("highs", "seconds", "violas", "cellos")})
    ask = questions(q.th)
    for a, b, open_ in parts_of(s, q):
        bars = (b - a) // 4
        a += (b - a) % 4
        th = dict(tune=[(c, m, up) for c, m, _, up in ask], middle=[])
        f = Form(th, [Cell(a + 4 * i, 4, "tune", i % 12, 1 + i // 12) for i in range(max(1, bars))], "Cmaj9", lead=False)
        for beat in range(a, b):                               # the pulse: a clock, and a finger on a string
            s.beat("tick", [beat, beat + .5], .40, who="pulse", swing=.5)
        pad(s, f, a, b, "strings", 52, 74, 4, .26)
        for i, c in enumerate(f.cells):
            root = near(f.at(c.at)[0], 38, 30, 45)
            s.write("walking", 0, [(c.at, 1.6, [root], .42, ""), (c.at + 2.5, .5, [root + 7 if root < 38 else root - 5], .32, "")])
            s.write("harp", 0, [(c.at + x, 1, [p], .30, "") for x, p in zip((0, .5, 1), tones(f.at(c.at), 55, 74)[1::2])])
            if i % 4 == 3:
                s.write("vibes", 0, [(c.at, 3, spread(f.at(c.at), 62, 78, 3), .30, "")])
        for c, rows in f.tune():
            deep = c.turn == 1 and c.i in (4, 5)
            s.write("bassoon" if deep else "clarinet", 0, rows, up=-24 if deep else -12 if c.i in (8, 9) else 0, k=-.21 if deep else -.10)
            if ask[c.i][2]:
                s.write("celesta", c.at, ask[c.i][2], k=-.14)
        for t, w in q.hits:
            beat = s.marks.get(t)
            if w != "hush" and beat is not None and a <= beat < b:   # something is found: one bright spot
                hi = tones(f.at(beat), 76, 96)
                s.write("celesta", 0, [(beat, 1, hi[-3:], .55, "")])
                s.write("glock", 0, [(beat, 1, hi[-2:-1], .45, "")])
                s.beat("triangle", beat, .5, who="small")
                s.write("pizz", 0, [(beat, .4, hi[:2], .5, "s")])
        if open_:
            s.beat("tick", b, .5, who="pulse")
            s.say("stops", b)
        else:
            s.write("strings", 0, [(b, 3, [74, 67, 64, 52], .24, "")])
            s.write("celesta", 0, [(b, 2, [83, 90], .36, "")])
            s.write("walking", 0, [(b, 2, [36], .42, "")])
    return s


def _clockwork(q):
    """Hits: every pass; the last but one is the STOP, the last one the flag. Or say it: [2, "pass"], [8, "stop"], [14, "flag"]. With nothing after the "stop" no flag goes up: the clock ticks on."""
    hits = list(q.hits) or [(q.sec * x / 18, "") for x in (2, 4, 6, 8, 14)]
    flag = next((t for t, w in hits if w == "flag"), None if hits[-1][1] == "hush" else hits[-1][0])
    rest = [(t, w) for t, w in hits if flag is None or t < flag]
    stop = next((t for t, w in rest if w == "hush"), rest[-1][0] if rest else flag * .55)
    passes = [t for t, _ in rest if t < stop]
    s = q.score([*passes, stop, *([] if flag is None else [flag])], whole=2)
    m = s.marks
    beats = [0] + [m[t] for t in passes if t in m] + [m[stop]]
    chords = ("C6", "Dm7", "Em7", "F6", "C6", "Dm7", "Em7", "F6")
    four = [p[0] for _, _, p, _, _ in read(q.th["tune"][0][2])[0] + read(q.th["tune"][0][1])[0]][:4]
    hook = [(j / 2, .5, [p], .57, "s") for j, p in enumerate(four)]
    for i, (a, b) in enumerate(zip(beats, beats[1:])):
        up = (0, 2, 4, 5)[i % 4]
        c = chord(chords[i % 8])
        for beat in range(a, b):
            s.beat("tick", [beat, beat + .5], .52, who="pulse", swing=.5)
            s.beat("temple1" if (beat - a) % 2 == 0 else "temple3", beat, .50, who="small")
            s.beat("temple5", beat + .5, .34, who="small")
            p = near(c[1] if (beat - a) % 2 == 0 else c[2][2], 40, 33, 48)
            s.write("pizz4", 0, [(beat, .4, [p], .52, "s")])
            s.write("bassoon", 0, [(beat, .3, [p + 12], .48, "s")])
            s.write("pizz2", 0, [(beat + .5, .3, spread(c, 60, 72, 2), .42, "s")])
        j = a
        while j + 2 <= b - (1 if i < len(beats) - 2 else 0):   # the hook, on tiptoe, one step higher for each drawing
            now = [(j + b0, d, p, k, fl) for b0, d, p, k, fl in hook]
            s.write("pizz", 0, now, up=up, k=-.02)
            s.write("marimba", 0, now, up=up, k=-.10)
            j += 2
        if b - j >= 1:
            s.write("clarinet", b - 1, "C5:.25. D5:.25. E5:.25. G5:.25.", up=up, k=-.06, swing=.5)
        if i < len(beats) - 2:                                 # pass!
            for who, ps in ("pizz", [84 + up]), ("glock", [84 + up + (0, 4)[i % 2]]), ("pizz3", [60 + up]):
                s.write(who, 0, [(b, .4, ps, .58, "s")])
            s.beat("block", b, .62, who="small")
            s.beat("triangle", b, .32, who="small")
            s.say("pass", b)
    st = m[stop]
    s.write("pizz", 0, [(st, .3, [66, 73], .78, "s")])         # STOP: the wrong note
    s.write("pizz4", 0, [(st, .3, [42], .78, "s")])
    s.write("straight", 0, [(st, .3, [78], .66, "s>")])
    s.beat("block", st, .85, who="small")
    s.beat("choke", st, .5)
    s.say("STOP", st)
    fl = s.end if flag is None else m[flag]
    room = fl - st
    for beat in np.arange(st + 1, fl - 1.99, 1.):              # only the clock goes on
        s.beat("tick", beat, .40, who="pulse")
    a0, b0, c0 = four[:3]                                      # a question: the hook, its top note too low. The answer: the same steps upside down
    if room >= 6:                                              # something is compared: the hook, and the hook in a mirror
        k = .44
        s.write("clarinet", 0, [(st + 1.5, .5, [a0], k, "~"), (st + 2, .5, [b0], k, "~"), (st + 2.5, 1.2, [c0 - 1], k + .03, "")])
        s.write("bassoon", 0, [(st + 4, .5, [57], k, "~"), (st + 4.5, .5, [57 - (b0 - a0)], k, "~"), (st + 5, 1.2, [57 - (c0 - a0)], k + .04, "")] if room >= 8 else [])
        s.say("a question", st + 2.5)
        if room >= 8:
            s.say("the same upside down", st + 5)
        if room >= 11:
            s.write("clarinet", 0, [(st + 7, .5, [a0], k, "~"), (st + 7.5, .5, [b0], k, "~"), (st + 8, 1.3, [c0], k + .05, "")])
            s.write("bassoon", 0, [(st + 7, .5, [57], k, "~"), (st + 7.5, .5, [57 - (b0 - a0)], k, "~"), (st + 8, 1.3, [c0 - 24], k + .05, "")])
            s.write("celesta", 0, [(st + 9, .5, [88], .42, ""), (st + 9.5, .5, [84], .38, "")])
            s.say("both together: understood", st + 8)
    if flag is None:
        s.beat("tick", fl, .45, who="pulse")
        s.write("pizz4", 0, [(fl, .4, [36], .46, "s")])
        s.say("only the clock is left", fl)
        return s
    c = chord("G7")
    for who, to in ("flute", 84), ("clarinet2", 72), ("xylophone", 84):
        run(s, who, c, fl - 1, fl, to, 4 if who == "xylophone" else 8, (.45, .75))
    s.roll(fl - 1, fl, .25, .6, who="small")
    # the flag: a very small fanfare
    for who, p in ("straight", 79), ("trumpet2", 76), ("trumpet3", 72):
        s.write(who, 0, [(fl, .5, [p], .74, "s>"), (fl + .5, .25, [p], .60, "s"), (fl + .75, .25, [p], .60, "s"), (fl + 1, .5, [p], .70, "s>")], swing=.5)
    s.write("glock", 0, [(fl, 1, [84, 91], .6, ""), (fl + 1, 1, [96], .5, "")])
    s.beat("triangle", fl, .55, who="small")
    s.beat("splash", fl, .55)
    s.beat("snare", [fl, fl + .5, fl + .75, fl + 1], .55, swing=.5)
    s.write("pizz4", 0, [(fl, .4, [48], .7, "s"), (fl + 1, .4, [43], .62, "s")])
    s.say("the flag goes up", fl)
    left = s.end - fl
    f = Form(q.th, plan(left - 1, 0, fl + 1) if left >= 5 else [Cell(fl, max(1, left), "vamp", 9, 0)], lead=False)
    if left >= 5:
        for cell, rows in f.tune():
            rows = [n for n in rows if n[0] >= fl + 1.4]
            block(s, f, rows, ("straight", "trumpet2", "trumpet3"), k=.05)
            s.write("glock", 0, rows, up=12, k=-.08)
            s.write("violins", 0, [(b0, d, p, k0, fl_ + "s") for b0, d, p, k0, fl_ in rows], up=12, k=-.02)
        oompah(s, f, fl + 1, s.end, ("walking", "pizz4"), ("horn", "horn2", "trombone"), .52)
        for beat in range(fl + 1, s.end):
            s.beat("snare", [beat, beat + .5, beat + .75], .42, swing=.5)
            s.beat("tick", [beat, beat + .5], .4, who="pulse", swing=.5)
    e = s.end
    for who, p in ("straight", 72), ("trumpet2", 67), ("trumpet3", 64), ("horn", 60), ("tuba", 36):
        s.write(who, 0, [(e, .5, [p], .76, "s>")])
    s.write("pizz", 0, [(e, .4, [72, 84], .7, "s")])
    s.write("pizz4", 0, [(e, .4, [48], .7, "s")])
    s.write("xylophone", 0, [(e, .4, [84, 96], .62, "")])
    s.write("glock", 0, [(e, 1, [96], .5, "")])
    s.beat("block", e, .7, who="small")
    s.beat("snare", e, .55)
    return s


def full(s, f, a, b, k=0., brass=True, wild=False):
    """The whole orchestra with the tune, from beat a to beat b: strings in octaves, brass in blocks, woodwinds that answer."""
    inside = lambda rows: [n for n in rows if a - 2 <= n[0] < b - .01]
    k_all, arch = k, (-.02, -.03, 0., -.03, .02, .05, .07, .0)
    for c, rows in f.tune():
        rows = inside(rows)
        k = k_all + arch[c.i]                                  # a phrase rises to its sixth bar
        if not rows or not a <= c.at < b:
            continue
        s.write("violins", 0, [(b0, d, p, k0, fl.replace("s", "") + "_") for b0, d, p, k0, fl in rows], up=12, k=.16 + k)
        s.write("violins2", 0, [(b0, d, p, k0, fl.replace("s", "") + "_") for b0, d, p, k0, fl in rows], k=.14 + k)
        if brass:
            block(s, f, rows, ("trumpet", "trumpet2", "trumpet3"), k=.12 + k)
        s.write("glock", 0, [n for n in rows if n[1] >= .9], up=12, k=-.02 + k)
        if c.i == 6 and c.kind == "tune" and c.at + 4 >= f.b:  # So. Go. Do. (It.)
            for b0, d, p, _, _ in [n for n in rows if n[0] >= c.at]:
                x = f.at(b0)
                s.write("timpani", 0, [(b0, 1, [near(x[0], 43, 38, 52)], .74 + k, "")])
                s.beat("snare", b0, .66 + k)
                s.write("trombones", 0, [(b0, d, spread(x, 48, 64, 3), .70 + k, ">_")])
        else:
            s.write("timpani", 0, [(c.at, 1, [near(f.at(c.at)[0], 43, 38, 52)], .60 + k, "")])
    k = k_all
    pad(s, f, a, b, "horns", 55, 70, 2, .52 + k)
    before, rows = None, []
    for at, long, c in f.harm:                                 # the cellos sing against the tune
        x, y = max(a, at), min(b, at + long)
        if y - x > .1:
            p = near(c[2][1], before or 55, 48, 62)
            rows.append((x, y - x, [p], .60 + k, "~" if y < b else "_"))
            before = p
    s.write("cellos", 0, rows)
    s.write("violas", 0, rows, up=12 if rows and rows[0][2][0] < 53 else 0, k=-.05)
    home = b - 4 if b >= f.b and f.cells[-1].i == 6 else b      # in the last bar the low ones play So. Go. Do. too
    oompah(s, f, a, home, ("tuba", "basses"), ("trombone", "trombone2", "trombone3"), .60 + k, 50, 65)
    for beat in range(int(home), int(b)):
        p = near(f.at(beat)[0], 36, 28, 42)
        for who in ("tuba", "basses"):
            s.write(who, 0, [(beat, .9, [p], .68 + k, ">_")])
    march(s, f, a, b, .56 + k)
    for i, gap in enumerate(g for g in f.rests() if a <= g[0] < b):
        comment(s, gap, ("winds", "xylophone", "horns", "winds")[i % 4], .62 + k)
        if i % 2 == 0:
            comment(s, gap, "xylophone", .50 + k)


def _fanfare(q):
    total = max(5, int(round(q.sec / q.beat)))
    go = total % 4 or (4 if total > 4 else 0)
    come = q.hits[0][0] if q.hits else q.sec * go / total
    s = q.score([come, *(t for t, _ in q.hits[1:])])
    go = s.marks.get(come, 0)
    f = Form(q.th, plan(s.end - go, 0, go))
    c = chord("G7")
    rush = max(0, go - 2)
    s.write("trombones", 0, [(0, .5, [62, 55, 43], .84, "s>")])
    s.write("tuba", 0, [(0, .5, [31], .84, "s>")])
    s.write("timpani", 0, [(0, .5, [43], .85, "")])
    s.beat("kick", 0, .85)
    s.beat("choke" if go < 3 else "crash", 0, .7)
    s.roll(.3, go, .35, .85, p=43)
    s.roll(.3, go, .25, .72)
    s.swell(max(0, go - 2), go, .62)
    first = [n for _, rows in f.tune()[:1] for n in rows if n[0] >= go] or [(0, 0, [76])]
    top = 12 + first[0][2][0]
    for who, to, per in ("violins", top, 4), ("violins2", top - 12, 4), ("flute", top, 4), ("piccolo", top + 12, 4), ("clarinet", top - 12, 4):
        run(s, who, c, rush + .25, go, to, per, (.45, .86))
    full(s, f, go, s.end, .06)
    for t, w in q.hits[1:]:
        if t in s.marks:
            s.beat("crash", s.marks[t], .8)
            s.write("timpani", 0, [(s.marks[t], 1, [48], .8, "")])
    blow(s, s.end, .96, 1.6, "C6", 72)
    s.say("the tune comes in", go)
    s.say("the last note", s.end)
    return s


def _grand(q):
    come = q.hits[0][0] if q.hits else min(4., q.sec * .3)
    s = q.score([come, *(t for t, _ in q.hits[1:])])
    go = s.marks[come]
    tune = q.th["tune"]
    # the door: two long notes of the hook, everything rises
    c = chord("G9sus4")
    s.roll(0, go, .15, .85, p=43, rate=17)
    s.roll(go * .5, go, .15, .6)
    s.swell(go - 3, go, .70)
    grow(s, "basses", 0, go, [31], .38, .74, "*")
    grow(s, "cellos", 0, go, [43], .38, .76, "*")
    grow(s, "tuba", go * .4, go, [31], .22, .70)
    low, high = [p[0] for _, _, p, _, _ in read(tune[0][2])[0] + read(tune[0][1])[0]][:2]       # an upbeat may be one note only
    grow(s, "horns", 0, go / 2, [low, low - 5], .44, .56)
    grow(s, "horns", go / 2, go, [high, high - 7], .56, .82)
    grow(s, "trombones", go * .45, go, [62, 57, 53], .20, .76)
    steps = tones(c, 60, 79)
    for i, p in enumerate(steps):
        a, b = go * i / len(steps), go * (i + 1) / len(steps)
        fl = "*~" if i + 1 < len(steps) else "*"
        s.write("violins2", 0, [(a, b - a, [p], .34 + .40 * i / len(steps), fl)])
        s.write("violins", 0, [(a, b - a, [p + 12], .34 + .42 * i / len(steps), fl)])
        s.write("violas", 0, [(a, b - a, [p - 5 if (p - 5) % 12 in c[2] else p - 7], .34 + .40 * i / len(steps), fl)])
    harp = tones(chord("G13"), 43, 91)
    s.write("harp", 0, [(max(0, go - 2) + min(2, go) * i / len(harp), 1, [p], .42 + .3 * i / len(harp), "") for i, p in enumerate(harp)], swing=.5)
    s.write("trumpets", 0, [(go - .5, .25, [74, 71, 67], .70, "s"), (go - .25, .25, [74, 71, 67], .74, "s")], swing=.5)
    f = Form(q.th, plan(s.end - go, 0, go), lead=False)
    first = [x for x in f.cells if x.turn == 1 and x.kind == "tune"] or f.cells
    mid = [x for x in f.cells if x.kind == "middle"]
    a, b = go, (mid[0].at if mid else s.end)
    full(s, f, a, b, .06)
    if mid:                                                    # the departments, one after the other
        c0, c1 = mid[0].at, mid[-1].at + 4
        walk(s, f, c0, c1, k=.60)
        brushes(s, f, c0, c1, .56)
        chop(s, f, c0, c1, "guitar", 52, 66, 3, .42, (0, 1, 2, 3), .5, "")
        chop(s, f, c0, c1, "pizz3", 55, 69, 3, .40, (1, 3))
        for cell, rows in f.tune():
            if cell.kind != "middle":
                continue
            dep = cell.i // 2
            if dep == 0:
                s.write("xylophone", 0, rows, up=0 if rows[0][2][0] > 70 else 12, k=.02)
                s.write("pizz", 0, rows, k=.05)
                s.beat("temple3", [cell.at + 3, cell.at + 3.5], .5, who="small")
            elif dep == 1:
                s.write("clarinet", 0, rows, k=.06)
                s.write("clarinet2", 0, [(b0, d, [below(p[0], f.at(b0), 1)[0]], k0, fl) for b0, d, p, k0, fl in rows], k=.02)
                s.write("bassoon", 0, [(b0, d, p, k0, fl) for b0, d, p, k0, fl in rows], up=-12, k=-.02)
            elif dep == 2:
                s.write("plunger", 0, [(b0, d, p, k0, fl + ("w" if d >= .5 else "")) for b0, d, p, k0, fl in rows], k=.10)
                s.write("slide", 0, [(b0, d, [below(p[0], f.at(b0), 2)[-1]], k0, fl + ("/" if d > 1 else "")) for b0, d, p, k0, fl in rows], up=-12 if rows[0][2][0] > 74 else 0, k=.02)
            else:
                s.write("violins", 0, rows, up=12, k=.12)
                s.write("violins2", 0, rows, k=.10)
                s.write("flute", 0, rows, up=12, k=.06)
                pad(s, f, cell.at, cell.at + 4, "horns", 55, 69, 2, .50)
            s.say(("strings that are plucked", "clarinets", "brass with a hat", "strings")[dep], cell.at) if cell.i % 2 == 0 or cell is mid[0] else None
        for i, g in enumerate(g for g in f.rests() if c0 <= g[0] < c1):
            comment(s, g, ("wahs", "celesta", "bassoon", "glock")[i % 4], .48)
        s.roll(c1 - 1, c1, .3, .7)
        run(s, "violins", f.at(c1 - 1), c1 - 1, c1, 88, 4, (.6, .85))
        full(s, f, c1, s.end, .08)
        s.say("everybody again", c1)
    for t, w in q.hits[1:]:
        if t in s.marks:
            s.beat("crash", s.marks[t], .75)
            s.write("glock", 0, [(s.marks[t], 1, tones(f.at(s.marks[t]), 84, 100)[-2:], .6, "")])
    blow(s, s.end, .98, 2.6, "C69", 76)
    s.say("the door is open: the tune", go)
    s.say("the last note", s.end)
    return s


def _thoughtful(q):
    s = q.score([t for t, _ in q.hits], light=True)
    total = s.end
    f = Form(q.th, plan(total, 1 if total >= 20 else 0), "Cmaj9", dress={"C6": "C69", "F6": "F69", "Dm7": "Dm9", "Am7": "Am9"})
    before = None
    for i, (at, long, c) in enumerate(f.harm[:-1]):            # warm strings: every chord a little louder, then softer
        before = spread(c, 53, 74, 4, before)
        k = .36 + .07 * np.sin(np.pi * min(1., at / total))
        s.write("strings", 0, [(at, long, before, k, "~" if i % 4 != 3 else "_")])
        s.write("basses", 0, [(at, long, [near(c[0], 36, 29, 42)], k - .02, "_")])
    for c in f.cells:                                          # the harp
        for b0, d, x in [h for h in f.harm if c.at <= h[0] < c.at + c.beats]:
            up = tones(x, 43, 79)
            n = int(d * 2)
            s.write("harp", 0, [(b0 + j / 2, 1, [up[min(len(up) - 1, j * 2 if j * 2 < len(up) else j)]], .42 - .02 * (j % 3), "") for j in range(min(n, 6))], swing=.5)
    tune = f.tune()
    for c, rows in tune:
        long = [(b0, d + (.45 if "s" in fl and i == len(rows) - 1 else 0), p, k0, fl.replace("s", "").replace(">", "") + "~") for i, (b0, d, p, k0, fl) in enumerate(rows)]
        long[-1] = (*long[-1][:4], long[-1][4].replace("~", ""))
        if c.kind == "tune" and c.i < 4:
            s.write("solo_horn", 0, long, up=-12, k=-.09)
        elif c.kind == "tune":
            s.write("solo_cello", 0, long, up=-12, k=-.03)
            s.write("clarinet", 0, long, k=-.16)
        else:
            s.write("oboe" if c.i % 4 < 2 else "clarinet", 0, long, k=-.12)
    for i, g in enumerate(f.rests()):
        b0, d, x = g
        hi = tones(x, 72, 88)
        s.write("celesta" if i % 2 else "flute", 0, [(b0, .5, [hi[-3]], .34, "~"), (b0 + .5, .5 if i % 2 else 1.2, [hi[-2]], .34, "")])
    for t, w in q.hits:
        beat = s.marks.get(t)
        if w != "hush" and beat is not None and 0 < beat < s.end - .5:      # a light comes on: the harp runs up, two small bells
            x = f.at(beat)
            s.write("harp", 0, [(beat + i * .09, 2, [p], .46 - .015 * i, "") for i, p in enumerate(tones(x, 48, 86))])
            s.write("celesta", 0, [(beat, 2, tones(x, 79, 96)[-2:], .40, "")])
            s.write("highs", 0, [(beat, 1.5, [near(x[2][-1], 79, 74, 88)], .34, "")])
            s.write("basses", 0, [(beat, 1.5, [near(x[0], 36, 29, 42)], .42, "")])
            s.say("a light comes on", beat)
    z = s.end
    s.write("strings", 0, [(z, 3.2, [74, 67, 64, 55], .34, "")])
    s.write("basses", 0, [(z, 3.2, [36], .34, "")])
    s.write("solo_horn", 0, [(z, 2.6, [60], .38, "")])
    s.write("harp", 0, [(z + i * .11, 2, [p], .40, "") for i, p in enumerate((48, 55, 62, 64, 71, 74, 79, 86))])
    s.write("celesta", 0, [(z + 1, 2, [86, 91], .32, "")])
    s.say("the last chord", z)
    return s


def _startup(q):
    come = q.hits[-1][0] if q.hits else q.sec * 16 / 44
    s = q.score([t for t, _ in q.hits] if q.hits else [come])
    go = s.marks[come]
    c, g = chord("C6"), chord("G7")
    bars = go / 4
    hook = [p[0] for _, _, p, _, _ in read(q.th["tune"][0][2])[0] + read(q.th["tune"][0][1])[0]][:4]
    at = lambda x: x * go
    s.write("walking", 0, [(0, .5, [36], .6, "")])             # one lamp
    s.write("celesta", 0, [(0, 1, [84], .5, "")])
    s.beat("block", 0, .5, who="small")
    s.say("one", 0)
    for beat in range(int(go)):
        x = beat / go
        k = .34 + .34 * x
        s.beat("tick", [beat, beat + .5], .5, who="pulse", swing=.5)
        if x >= .12:                                           # ten lamps: a wheel begins to turn
            s.write("walking", 0, [(beat, .4, [(43, 38)[beat % 2]], k + .10, "")])
            s.write("marimba", 0, [(beat + j / 4, .25, [p], k - .02, "") for j, p in enumerate(hook)], swing=.5)
        if x >= .25:
            s.write("pizz2", 0, [(beat + .5, .3, spread(g if beat % 4 > 1 else c, 60, 74, 3), k, "s")])
            s.beat("tap", [beat + .5, beat + .75], k - .08, swing=.5)
        if x >= .5:
            s.write("xylophone", 0, [(beat + j / 4, .25, [p + 12], k - .04, "") for j, p in enumerate(hook)], swing=.5)
            s.write("bassoon", 0, [(beat, .4, [(43, 50)[beat % 2]], k, "s")])
            s.write("clarinet", 0, [(beat + .5, .3, [76 if beat % 2 else 74], k, "s")])
            s.write("clarinet2", 0, [(beat + .5, .3, [71 if beat % 2 else 69], k, "s")])
        if x >= .62:
            s.write("horns", 0, [(beat, .8, [67 + (beat % 4), 59 + (beat % 4)], k - .04, "")])
            s.beat("snare", [beat, beat + .25, beat + .5, beat + .75], k - .16, swing=.5)
    top = [67, 69, 71, 74, 76, 77, 79, 81, 83, 86]
    a = at(.25)
    for i, p in enumerate(top):                                # the strings climb all the way
        x, y = a + (go - a) * i / len(top), a + (go - a) * (i + 1) / len(top)
        s.write("violins", 0, [(x, y - x, [p], .30 + .48 * i / len(top), "*~" if i + 1 < len(top) else "*")])
        s.write("violins2", 0, [(x, y - x, [p - 5 if (p - 5) % 12 in (0, 2, 4, 5, 7, 9, 11) else p - 4], .28 + .46 * i / len(top), "*~" if i + 1 < len(top) else "*")])
    grow(s, "cellos", a, go, [43], .32, .76, "*")
    grow(s, "basses", at(.4), go, [31], .30, .76, "*")
    s.roll(at(.5), go, .15, .85, p=43)
    s.swell(go - 3, go, .70)
    if go >= 4:
        grow(s, "trombones", go - 4, go - .1, [65, 59, 55], .20, .78)
        s.write("trumpets", 0, [(go - 1, .5, [67, 62, 59], .74, "s>"), (go - .5, .5, [69, 65, 59], .80, "s>")])
        for who, to in ("flute", 88), ("piccolo", 100), ("clarinet2", 76):
            run(s, who, g, go - 1, go, to, 8, (.5, .85))
    s.say("ten", at(.25))
    s.say("everybody: the tune", go)
    f = Form(q.th, plan(s.end - go, 0, go), lead=False)
    full(s, f, go, s.end, .08)
    for beat in range(int(go), int(s.end)):                    # the wheel goes on turning
        if f.cell(beat).i < 5:
            s.write("marimba", 0, [(beat + j / 4, .25, [near(f.at(beat)[2][x % len(f.at(beat)[2])], 70 + 3 * x, 62, 84)], .52, "") for j, x in enumerate((0, 1, 3, 2))], swing=.5)
        s.beat("tick", [beat, beat + .5], .5, who="pulse", swing=.5)
    blow(s, s.end, .98, 2.2, "C69", 76)
    s.say("the last note", s.end)
    return s


def _iris(q):
    """The last three notes. The third one lies on the end."""
    n = max(3, int(round(q.sec / q.beat)))
    s = q.score([], whole=1)
    e = s.end
    rows = [x for x in read(q.th["tune"][6][1])[0]][-2:]
    a, b = rows[0][2][0], rows[1][2][0]
    z = read(q.th["tune"][7][1])[0][0][2][0]
    d9, g13, c6 = chord("D9"), chord("G13"), chord("C69")
    lead = e - 2
    run(s, "clarinet", g13, max(0, lead - 1), lead, a, 6, (.45, .8))
    run(s, "flute", g13, max(0, lead - 1), lead, a + 12, 6, (.45, .8))
    run(s, "harp", g13, max(0, lead - 1), lead, a + 12, 6, (.4, .7))
    s.roll(max(0, lead - 1), lead, .3, .7, p=43)
    if lead > 1.5:
        s.write("strings", 0, [(0, lead, [69, 65, 60, 50], .4, "*")])
    for at, p, c, k in (lead, a, d9, .80), (lead + 1, b, g13, .86):
        s.write("violins", 0, [(at, .95, [p + 12], k, ">_")])
        s.write("violins2", 0, [(at, .95, [p], k, ">_")])
        block(s, Form(q.th, [Cell(at, 1, "vamp", 9, 0)], "D9" if c is d9 else "G13"), [(at, .92, [p], k - .02, ">")], ("trumpet", "trumpet2", "trumpet3"))
        for who, ps in ("trombone", spread(c, 52, 64, 1)), ("trombone2", spread(c, 47, 57, 1)), ("horns", spread(c, 57, 70, 2)), ("violas", spread(c, 57, 67, 1)):
            s.write(who, 0, [(at, .92, ps, k - .08, ">")])
        root = near(c[0], 34, 28, 40)
        for who, r in ("tuba", root), ("basses", root), ("cellos", root + 12), ("trombone3", root + 12):
            s.write(who, 0, [(at, .92, [r], k - .04, ">")])
        s.write("timpani", 0, [(at, 1, [near(c[0], 43, 38, 52)], k, "")])
        s.write("glock", 0, [(at, 1, [p + 12], k - .2, "")])
        s.beat("snare", at, k - .1)
        s.beat("kick", at, k - .1)
        s.say("the last but one" if c is g13 else "the last but two", at)
    blow(s, e, 1., 2.4, "C69", z)
    s.say("the last note", e)
    return s


PIECES = dict(fanfare=_fanfare, stroll=_stroll, shabby=_shabby, scribble=_scribble, shock=_shock, gallop=_gallop, puzzle=_puzzle, clockwork=_clockwork, grand=_grand, thoughtful=_thoughtful, startup=_startup, iris=_iris)
TAIL = dict(fanfare=2.6, stroll=2.4, shabby=2.6, scribble=1.6, shock=2.2, gallop=1.4, puzzle=3., clockwork=1.8, grand=3.4, thoughtful=4.5, startup=3.2, iris=3.2)
ROOM = dict(fanfare=(1., 1.35), stroll=(.7, 1.1), shabby=(.30, .8), scribble=(.7, 1.1), shock=(1.25, 1.7), gallop=(.6, 1.1), puzzle=(1.1, 1.6), clockwork=(.6, 1.1), grand=(1.1, 1.6), thoughtful=(1.25, 1.8), startup=(1., 1.4), iris=(1., 1.5))


def compose(mood, sec=None, hits=(), speech=(), home=None, beat=None, number=0, under=None):
    """A piece, cut to the picture. -> dict(full, under: two sounds in two columns, sec: the last blow or the dead stop, at 48000 samples a second; they ring on behind it).

    sec: seconds. hits: seconds, or (second, what); what each mood does with them stands at the top. "stop" or "hush": silence from there to the next hit.
    speech: [(from, to)] in seconds: there the tune holds its breath and the rest goes down. beat: pictures (24 a second) for one beat, if the usual speed does not fit.
    home: the film's folder, for its theme. under: dB for the quiet version (LUFS of its loudest moment); it has the same beats, without tune and brass."""
    if mood not in PIECES:
        raise ValueError(f"there is no piece {mood!r}. There are: {', '.join(PIECES)}")
    q = Order(mood, sec, hits, speech, home, beat, number)
    s = PIECES[mood](q)
    for a, b in speech:
        for who, row in s.parts.items():
            if BOOK[who][4] == "tune":
                s.parts[who] = [n for n in row if not (a - .25 < n.on < b - .1)]
    for (t, w), (t2, _) in zip(q.hits, [*q.hits[1:], (None, None)]):
        if w == "hush" and mood not in ("clockwork",):
            s.cut(t + .16, t2 if t2 else q.sec - .05)
    wet, long = ROOM[mood]
    st = s.play(TAIL[mood], wet, long)
    tilt = TILT.get(mood, 0.)
    bed = _tilt(st.room("bed"), tilt)
    whole = _tilt(st.room("tune") + st.room("brass"), tilt) + bed
    n = size(q.sec)
    dip = np.ones(len(bed), "f4")
    for a, b in speech:                                        # the rest goes down gently, and comes back when the voice is through
        t = np.arange(len(bed)) / RATE
        dip = np.minimum(dip, 1 - .5 * np.clip((t - a + .3) / .3, 0, 1) * np.clip((b + .4 - t) / .4, 0, 1)).astype("f4")
    g = float(db(VOICE + q.m["level"] - lufs(energy(whole[:n], n))))
    whole = whole * dip[:, None] * np.float32(g)
    whole = _end(whole * hold(whole)[:, None])
    if getattr(s, "dead", False):                               # it stops dead: the hall hardly answers
        whole *= np.exp(-np.clip(np.arange(len(whole)) / RATE - q.sec - .03, 0, 9) / .14)[:, None].astype("f4")
    low = _even(bed)
    e = energy(low, len(low))
    w = 40
    most = -.691 + 10 * np.log10(np.convolve(e, np.ones(w) / w, "valid").max() + 1e-14)
    low = low * np.float32(db((UNDER if under is None else under) - most))
    low = _end(low * hold(low)[:, None])
    last.clear()
    last.update(mood=mood, sec=q.sec, end=len(whole) / RATE, beats=[round(s.clock(b), 4) for b in range(int(np.ceil(s.end)) + 1)], hits=[(t, w or "") for t, w in q.hits], events=sorted(s.events), key=q.m["key"], swing=q.m["swing"],
                parts={k: len(v) for k, v in s.parts.items()}, score=s, stage=st, gain=g)
    return dict(full=whole, under=low, sec=q.sec)


VOICE, UNDER, PEAK = -20., -34., .70                           # a voice (LUFS); music under it; the highest point of a wave


def hold(y, top=PEAK):
    """How far the peaks must be held down, as a slow curve. One curve for everything, so nothing is bent."""
    a = np.abs(y).max(1)
    if a.max() <= top:
        return np.ones(len(a), "f4")
    need = np.minimum(1., top / np.maximum(a, 1e-9))
    m = 480
    need = need[:len(need) // m * m + (m if len(need) % m else 0)]
    cut = np.pad(need, (0, -len(need) % m), constant_values=1).reshape(-1, m).min(1)
    cut = np.minimum.reduce([np.r_[cut[1:], 1.], cut, np.r_[1., cut[:-1]]])
    out = cut.copy()
    for i in range(1, len(out)):                               # it lets go slowly
        out[i] = min(cut[i], out[i - 1] + (1 - out[i - 1]) * .10)
    return np.interp(np.arange(len(a)), np.arange(len(out)) * m + m / 2, out).astype("f4")


TILT = dict(fanfare=-1.5, grand=-1.5, startup=-1.5, gallop=-1.3, clockwork=-.9, shock=-1.2, scribble=-1.2, iris=-.9)


def _tilt(y, much):
    """The whole a little darker or brighter: dB for each octave, the hinge is at 600 Hz."""
    if not much:
        return y
    n = sfft.next_fast_len(len(y) + 4800, real=True)
    f = np.clip(sfft.rfftfreq(n, 1 / RATE), 60, 12000)
    h = (db(much * np.log2(f / 600))).astype("f4")
    return sfft.irfft(sfft.rfft(y, n, axis=0) * h[:, None], n, axis=0)[:len(y)]


def _even(y, much=.6, most=9.):
    """What lies under a voice has no loud and no quiet halves: slowly, within two seconds, it is brought nearer to its loudest part."""
    e = energy(y, len(y))
    w = 200
    slow = -.691 + 10 * np.log10(np.convolve(np.pad(e, (w // 2, w - w // 2 - 1), "edge"), np.ones(w) / w, "valid") + 1e-9)
    up = np.clip((slow.max() - slow) * much, 0, most)
    up = np.convolve(np.pad(up, (50, 49), "edge"), np.ones(100) / 100, "valid")
    return y * db(np.interp(np.arange(len(y)), np.arange(len(up)) * 480 + 240, up)).astype("f4")[:, None]


def _end(y, sec=.8):
    k = min(len(y), size(sec))
    y[-k:] *= (np.linspace(1, 0, k, dtype="f4") ** 1.5)[:, None]
    return y
