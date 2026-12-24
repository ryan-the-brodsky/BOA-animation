#!/usr/bin/env python3
"""Real instruments for the music: a written score (cartoon.py) is played by sampled players out of a sound font, on this computer, or handed on as a MIDI file to whoever has better ones.

The moods of music.py are computed waves. They are good for timing a picture to them, but after three notes everybody hears that nobody plays there. For the film itself let somebody play.

    players.py fonts [FILM]                                        what this computer has, and which font is taken
    players.py play stroll OUT.wav --for 24.5 --hits 3.2,7.75=stop      a mood of the kit, by real instruments (--home FILM: with the film's own theme)
    players.py play FILM/sounds/cues/chase.py OUT.wav              a cue of your own (chase.py:walk, if the file holds several)
    players.py midi stroll OUT.mid --for 24.5                      the same notes as a MIDI file: one track for each player, with the beats, and with what happens when
    players.py fit FILM [CUE ...]                                  every cue that the storyboards name is played for the length and the hits of its row -> FILM/sounds/music/CUE.wav

Needed: the library of fluidsynth (brew install fluid-synth, apt install libfluidsynth3) and one sound font, a file .sf2 or .sf3. MuseScore brings a good one along. Without them only `midi` works.
Beside OUT.wav lie OUT-under.wav (for under a voice: without tune and brass; or with a softer tune, s.under below) and OUT.json (the second of every beat, and what happens when). Then it says how loud every player is beside
the others and where two notes rub (half tones that sound together longer than a moment), because whoever reads this probably cannot hear. Let somebody listen all the same.

A cue of your own is a function in FILM/sounds/cues/*.py that returns a Score of cartoon.py. Its times are pictures of the storyboard, 24 a second:

    from night.cartoon import Clock, Score

    def chase(first=818, stop=996, hits=(891, 909), door=850):
        sec = lambda p: (p - first) / 24
        s = Score(sec(stop), Clock([(0, 0), (8, sec(hits[0])), (10, sec(hits[1])), (16, sec(stop))]), key=-2, swing=.6, seed=1)
        s.write("clarinet", 0, "mf G4:1.5> A4:.5 C5:2"); s.write("walking", 0, "mf C2:1 G2:1 C2:1 D2:1"); s.say("the door", sec=sec(door))
        s.tail, s.loud = 1.2, -20                              # it rings on for so many seconds; as loud as this beside the voices, which have -20 LUFS
        s.under = -7                                           # while somebody speaks the tune goes on, 7 dB softer beside the others. Without this line it is silent: right for a quick or a high tune
        return s

and in the storyboard {"music": "chase", "from": 818, "to": 996, "hits": [891, 909]}. `fit` calls it with the numbers of the row. What the row does not name (here the door) moves along between
its neighbours. When the storyboard has moved, call `fit` again: only what has changed is played again. A recording by somebody else takes the same place: FILM/sounds/music/chase.wav.

The letters of a note (s.write) are those of orchestra.py, and three more: < it grows, - it fades, V vibrato from the start.
FILM/sounds/players.json may change the band: {"fonts": ["a.sf3", "b.sf2"], "band": {"flute": {"gain": -3}}, "sound": {"high": 16000, "wide": 1}}. The second font gives second and third players another instrument."""
if __name__ == "__main__":                                     # the Python that has the packages
    import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import right_python; sys.path.pop(0); right_python.go()
import argparse
import ctypes
import ctypes.util
import glob
import hashlib
import importlib.util
import inspect
import json
import os
import re
import struct
import sys
import wave
from pathlib import Path

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path[0] = str(Path(__file__).resolve().parents[1])

import numpy as np
from scipy import fft as sfft

from night import cartoon, music
from night import orchestra as O
from night.orchestra import N, RATE, Stage, chance, db
from night.waves import ear, energy, lufs

BLOCK = 64
FPS = 24
UNDER = -34.                                                   # LUFS of the version for under a voice (which has -20); its loudest moment 4 dB more. The film machine holds it 14 dB under every word
PLAYED = 2                                                     # one more whenever the players or the room sound different: then `fit` plays everything anew


class Missing(Exception):
    """Something that is not on this computer, in a sentence that says what to do."""


# ==================================================================== what this computer has
PLACES = ("/Applications/MuseScore*.app/Contents/Resources/sound/*.sf[23]", "~/Library/Audio/Sounds/Banks/*.sf[23]", "/Library/Audio/Sounds/Banks/*.sf[23]", "/usr/share/sounds/sf[23]/*.sf[23]", "/usr/share/soundfonts/*.sf[23]",
          "/usr/share/mscore*/sounds/*.sf[23]", "/usr/local/share/soundfonts/*.sf[23]", "/opt/homebrew/share/soundfonts/*.sf[23]", "C:/Program Files/MuseScore*/sound/*.sf[23]")
GOOD = ("ms basic", "musescore", "generaluser", "fluidr3")     # these are known to hold recorded players; of the others the largest comes first


def own(home):
    """What the film says about its band."""
    p = Path(home) / "sounds" / "players.json" if home else None
    return json.loads(p.read_text(encoding="utf-8")) if p and p.exists() else {}


def fonts(home=None):
    """The sound fonts that are there, the best one first: those of the film, those in SOUNDFONTS (paths with : between them), then what programs have brought along."""
    named = [Path(home, "sounds", os.path.expanduser(f)) for f in own(home).get("fonts", ())] + [Path(os.path.expanduser(f)) for f in os.environ.get("SOUNDFONTS", "").split(os.pathsep) if f]
    rank = lambda f: (next((i for i, g in enumerate(GOOD) if g in f.name.lower()), len(GOOD)), -f.stat().st_size)
    found = sorted({Path(f) for q in PLACES for f in glob.glob(os.path.expanduser(q))}, key=rank)
    return list(dict.fromkeys(f for f in named + [f for f in found if f.stat().st_size > 3e6] if f.exists()))


_lib = None


def lib():
    """fluidsynth, called directly: every player alone, no file in between, exact to a sample."""
    global _lib
    if _lib is None:
        for name in (ctypes.util.find_library("fluidsynth"), "/opt/homebrew/lib/libfluidsynth.dylib", "/usr/local/lib/libfluidsynth.dylib", "libfluidsynth.so.3", "libfluidsynth-3.dll"):
            try:
                _lib = ctypes.CDLL(name) if name else None
            except OSError:
                continue
            if _lib is not None:
                break
        if _lib is None:
            raise Missing("fluidsynth is not on this computer: brew install fluid-synth (Mac), apt install libfluidsynth3 (Linux). `players.py midi` works without it")
        P, I, S, D = ctypes.c_void_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_double
        for name, back, takes in (
                ("new_fluid_settings", P, []), ("fluid_settings_setnum", I, [P, S, D]), ("fluid_settings_setint", I, [P, S, I]), ("new_fluid_synth", P, [P]), ("delete_fluid_synth", None, [P]), ("delete_fluid_settings", None, [P]), ("fluid_synth_sfload", I, [P, S, I]),
                ("fluid_synth_program_select", I, [P, I, I, I, I]), ("fluid_synth_noteon", I, [P, I, I, I]), ("fluid_synth_noteoff", I, [P, I, I]), ("fluid_synth_cc", I, [P, I, I, I]), ("fluid_synth_pitch_bend", I, [P, I, I]),
                ("fluid_synth_pitch_wheel_sens", I, [P, I, I]), ("fluid_synth_write_float", I, [P, I, P, I, I, P, I, I]), ("fluid_synth_set_interp_method", I, [P, I, I]), ("fluid_synth_all_sounds_off", I, [P, I]),
                ("fluid_synth_get_active_voice_count", I, [P]),
                ("fluid_set_log_function", P, [I, P, P])):
            f = getattr(_lib, name)
            f.restype, f.argtypes = back, takes
        for loudly in range(5):
            _lib.fluid_set_log_function(loudly, None, None)
    return _lib


_open, _with = {}, {}


def close():
    """Gives back the memory of the fonts (a large one needs a hundred megabytes). The next note opens them again."""
    for font, (s, _) in _open.items():
        lib().delete_fluid_synth(s), lib().delete_fluid_settings(_with[font])
    _open.clear(), _with.clear()


def synth(font):
    """One synthesizer for each font. Only the samples that are played are read."""
    font = str(font)
    if font not in _open:
        L = lib()
        q = L.new_fluid_settings()
        for k, v in (("synth.sample-rate", float(RATE)), ("synth.gain", .6)):
            L.fluid_settings_setnum(q, k.encode(), v)
        for k, v in (("synth.reverb.active", 0), ("synth.chorus.active", 0), ("synth.dynamic-sample-loading", 1), ("synth.polyphony", 192), ("synth.cpu-cores", 1)):
            L.fluid_settings_setint(q, k.encode(), v)
        s = L.new_fluid_synth(q)
        i = L.fluid_synth_sfload(s, font.encode(), 1)
        if i < 0:
            raise Missing(f"cannot read the sound font {font}")
        L.fluid_synth_set_interp_method(s, -1, 4)              # the best way (7) takes thirty times as long, and the difference lies 60 dB under the sound
        _open[font], _with[font] = (s, i), q
    return _open[font]


_has = {}


def pick(font, ways):
    """Of several "bank:program" the first one that the font has, or None."""
    key = str(font), ways
    if key not in _has:
        s, sf = synth(font)
        _has[key] = next((w for w in ways.split() if lib().fluid_synth_program_select(s, 0, sf, *map(int, w.split(":"))) == 0), None)
    return _has[key]


# ==================================================================== one player
def spelled(row, tremolo):
    """Trills and tremolos, written out as single notes. tremolo: the font has a tremolo of its own, so a "*" stays a long note."""
    out = []
    for q in row:
        if "t" not in q.fl and ("*" not in q.fl or tremolo):
            out.append(q)
            continue
        step, r, t, i = (1 + ("n" in q.fl)) * ("t" in q.fl), chance("trill", q.on, q.p), q.on, 0
        while t < q.off - .04:
            to = min(q.off, t + r.normal(1 / 13., .004))
            out.append(N(t, to, q.p + (step if i % 2 else 0), q.k * (1 if i == 0 else r.uniform(.78, .92)), "~" if step else "s"))
            t, i = to, i + 1
    return out


class Player:
    """vib: (cents, turns a second, after so many seconds). one: plays one note at a time (winds, bows); then a note has a shape inside. cents, late: beside the others. loose: how much the hands wander.
    less: so many dB are missing when it plays ff: a clarinet that gives everything is still not a trumpet, though the samples of a font are all equally loud."""

    def __init__(self, font, sound, one=True, vib=(0, 5.4, .22), cents=0., loose=1., less=0.):
        self.font, (self.bank, self.program), self.one, self.vib, self.cents, self.loose, self.less = font, map(int, sound.split(":")), one, vib, cents, loose, less

    def events(self, row, seed, late):
        """What the hands do: [(second, order, what, a, b)]."""
        r, ev = chance("player", self.program, seed), []
        row = sorted(row, key=lambda q: q.on)
        spread, drift = .0075 * self.loose, 0.
        for i, q in enumerate(row):
            drift = .8 * drift + r.normal(0, spread * .45)       # a hand does not jump about, it wanders
            on = max(0., q.on + late + drift + r.normal(0, spread * .6))
            off = q.off + late + r.normal(0, spread)
            k = float(np.clip(q.k * (1 + r.normal(0, .055 * min(1, self.loose))) + (.10 if ">" in q.fl else 0), .04, 1.12))
            if self.one and i + 1 < len(row):
                off = min(off, row[i + 1].on + (.028 if "~" in q.fl else -.004))
            off = max(off, on + .035)
            p = int(round(q.p))
            ev += [(on, 2, "on", p, int(np.clip(round(127 * min(1., k) ** .78), 6, 127))), (off, 1, "off", p, 0)]
            if not self.one:
                continue
            long = off - on
            # inside a note: it speaks, blooms a little and lets go
            if "<" in q.fl or "w" in q.fl.lower():
                pts = [(0, .42), (1, 1.)]
            elif "-" in q.fl:
                pts = [(0, 1.), (1, .35)]
            elif long > .42:
                pts = [(0, .87), (min(.5, .16 / long), 1.), (1, .74)]
            else:
                pts = [(0, 1.)]
            t = np.linspace(0, 1, max(1, int(long / .012)) + 1)[:-1]
            v = np.interp(t, [a for a, _ in pts], [b for _, b in pts]) * (1 - .4 * (np.sin(2 * np.pi * 24 * t * long) > 0) if "f" in q.fl else 1) * float(db(-self.less * np.clip((k - .57) / .3, 0, 1.2)))
            ev += [(on + a * long, 0, "cc", 11, int(np.clip(round(127 * b ** .62), 1, 127))) for a, b in zip(t, v)]
            # its pitch: never exactly right, from below into an accent, vibrato when the note is long
            deep, speed, after = self.vib
            speed, after = speed * (1 + r.normal(0, .04)), .05 if "V" in q.fl else after
            x = np.linspace(0, long, max(1, int(long / .006)) + 1)[:-1]
            c = self.cents + r.normal(0, 2.6 * self.loose) - 7. * np.exp(-x / .022) * (0 if i and "~" in row[i - 1].fl else 1)
            if deep and "v" not in q.fl and long > after + .12:
                c = c + deep * np.clip((x - after) / .25, 0, 1) * np.sin(2 * np.pi * speed * np.maximum(0, x - after))
            if "/" in q.fl or "u" in q.fl:
                c = c - (190 if "/" in q.fl else 90) * np.clip(1 - x / min(.11, long * .45), 0, 1) ** 1.3
            if "\\" in q.fl:
                w = min(.20, long * .5)
                c = c - 620 * np.clip((x - (long - w)) / w, 0, 1) ** 1.6
            if "b" in q.fl:
                c = c - 70 * (x / long) ** 1.5
            now = None
            for a, b in zip(x, np.clip(np.round(8192 + np.broadcast_to(c, x.shape) / 1200 * 8192), 0, 16383).astype(int)):
                if b != now:
                    ev.append((on + a, 0, "bend", int(b), 0))
                    now = b
        return sorted(ev, key=lambda e: (e[0], e[1]))

    def play(self, row, sec, seed=0, late=0.):
        L, ch = lib(), 0
        s, sf = synth(self.font)
        L.fluid_synth_all_sounds_off(s, ch)                    # no complete reset: it would let go of the samples, and they are unpacked slowly
        if L.fluid_synth_program_select(s, ch, sf, self.bank, self.program) < 0:
            raise Missing(f"the sound font {Path(self.font).name} has no {self.bank}:{self.program}")
        L.fluid_synth_cc(s, ch, 121, 0), L.fluid_synth_cc(s, ch, 11, 127), L.fluid_synth_pitch_bend(s, ch, 8192), L.fluid_synth_pitch_wheel_sens(s, ch, 12)
        n, at = int(round(sec * RATE)), 0
        out = np.zeros((n + BLOCK, 2), np.float32)
        ptr = out.ctypes.data

        def until(to):
            nonlocal at
            if to > at:
                if L.fluid_synth_get_active_voice_count(s):    # while a player rests there is nothing to compute
                    L.fluid_synth_write_float(s, to - at, ptr, 2 * at, 2, ptr, 2 * at + 1, 2)
                at = to
        for t, _, what, a, b in self.events(row, seed, late):
            if t * RATE >= n:                                  # nobody begins after the end
                break
            until(min(n, int(round(t * RATE / BLOCK)) * BLOCK))
            {"on": lambda: L.fluid_synth_noteon(s, ch, a, b), "off": lambda: L.fluid_synth_noteoff(s, ch, a), "cc": lambda: L.fluid_synth_cc(s, ch, a, b), "bend": lambda: L.fluid_synth_pitch_bend(s, ch, a)}[what]()
        until(n)
        L.fluid_synth_all_sounds_off(s, ch)
        return out[:n].mean(1)


# ==================================================================== who plays what
def _p(seat, gain, track, *says, one=True, vib=(0, 5.4, .22), less=0.):
    return dict(seat=seat, gain=gain, track=track, says=says, one=one, vib=vib, less=less)


WARM = (6, 5.3, .28)
# who: chair, dB beside the others, track; then what is taken from the fonts: (0 the first font or 1 the second, "bank:program ..." the first of them that it has, dB, cents, seconds late).
# The last program is always one of the 128 that every font has (General MIDI); banks 20 to 50 are the separate string sections of MuseScore's font.
BAND = dict(
    violins=_p("violin1", .5, "tune", (0, "20:48 0:48", 0, 0, 0), (1, "0:48", -7, 5, .006)), violins2=_p("violin2", 0, "tune", (0, "25:48 0:48", 0, -3, .002), (1, "0:48", -8, -6, .008)),
    highs=_p("violin1", 2, "bed", (0, "20:49 0:49", 0, 2, 0)), seconds=_p("violin2", 1, "bed", (0, "25:49 0:49", 0, -2, 0)), violas=_p("viola", 1, "bed", (0, "30:48 0:48", 0, 0, 0)), cellos=_p("cello", -3, "bed", (0, "40:48 0:48", 0, 0, 0)),
    basses=_p("bass", -4, "bed", (0, "50:48 0:48", 0, 0, 0)), trem1=_p("violin1", 1, "bed", (0, "20:44 0:44", 0, 0, 0)), trem2=_p("violin2", 0, "bed", (0, "25:44 0:44", 0, 0, 0)), trem3=_p("viola", 0, "bed", (0, "30:44 0:44", 0, 0, 0)),
    pizz=_p("violin1", -1, "tune", (0, "20:45 0:45", 0, 0, 0), one=False), pizz2=_p("violin2", 3, "bed", (0, "25:45 0:45", 0, 0, 0), one=False), pizz3=_p("viola", -1, "bed", (0, "30:45 0:45", 0, 0, 0), one=False),
    pizz4=_p("cello", 0, "bed", (0, "40:45 0:45", 0, 0, 0), one=False), walking=_p("bass", -3.5, "bed", (0, "0:32", 0, 0, 0), (0, "50:45 0:45", -4, 0, .004), one=False), guitar=_p("guitar", 2, "bed", (0, "0:26", 0, 0, 0), one=False),
    solo_violin=_p("violin1", 1, "tune", (0, "0:40", 0, 0, 0), vib=(11, 5.7, .18)), solo_cello=_p("cello", 1, "tune", (0, "0:42", 0, 0, 0), vib=(9, 5.4, .2)),
    flute=_p("flute", -1.5, "tune", (0, "0:73", 0, 2, 0), vib=WARM, less=2), piccolo=_p("piccolo", -5, "tune", (1, "0:72", 0, 4, 0), vib=WARM), oboe=_p("oboe", -1, "tune", (0, "0:68", 0, 0, 0), vib=WARM, less=3),
    clarinet=_p("clarinet", 1.5, "tune", (0, "0:71", 0, -1, 0), vib=(5, 5.2, .3), less=3.5), clarinet2=_p("oboe", -4, "bed", (1, "0:71", 0, 3, 0), less=4), bassoon=_p("bassoon", 0, "bed", (0, "0:70", 0, 0, 0), less=3),
    trumpet=_p("trumpet", 3, "brass", (0, "0:56", 0, 2, 0), vib=WARM), trumpet2=_p("trumpet", .5, "brass", (1, "0:56", 0, -3, .003), vib=WARM), trumpet3=_p("trumpet", .5, "brass", (1, "1:56 0:56", 0, 4, .005), vib=WARM),
    mute1=_p("trumpet", 1, "tune", (0, "0:59", 0, 0, 0), vib=WARM), mute2=_p("trumpet", -1, "tune", (1, "0:59", 0, 3, .003), vib=WARM), cup=_p("trumpet", 1, "tune", (1, "0:59", 0, 0, 0), vib=WARM), straight=_p("trumpet", 1, "tune", (0, "0:59", 0, 0, 0), vib=WARM),
    plunger=_p("trumpet", 1, "tune", (0, "0:59", 0, 0, 0), vib=WARM), harmon=_p("trumpet", 0, "tune", (0, "0:59", 0, 0, 0), vib=WARM),
    trombone=_p("trombone", 0, "brass", (0, "0:57", 0, 0, 0)), trombone2=_p("trombone", -1, "brass", (1, "0:57", 0, 3, .003)), trombone3=_p("trombone", -1, "brass", (1, "1:57 0:57", 0, -4, .005)), slide=_p("trombone", 1, "tune", (1, "0:57", 0, 0, 0)),
    horn=_p("horn", 2, "bed", (0, "0:60", 0, 0, 0)), horn2=_p("horn", 1, "bed", (1, "1:60 0:60", 0, 3, .004)), solo_horn=_p("horn", 3, "tune", (0, "0:60", 0, 0, 0)), tuba=_p("tuba", -2, "brass", (0, "0:58", 0, 0, 0)), solo_tuba=_p("tuba", 1, "tune", (1, "0:58", 0, 0, 0)),
    xylophone=_p("xylophone", -4.5, "tune", (1, "0:13", 0, 0, 0), (0, "0:13", -5, 0, .002), one=False), glock=_p("glock", -8, "tune", (0, "0:9", 0, 0, 0), one=False), celesta=_p("celesta", -4, "tune", (0, "0:8", 0, 0, 0), one=False),
    vibes=_p("vibes", -4, "bed", (0, "0:11", 0, 0, 0), one=False), marimba=_p("marimba", -4, "bed", (0, "0:12", 0, 0, 0), one=False), toy=_p("left", -8, "bed", (0, "0:10", 0, 0, 0), one=False), harp=_p("harp", -6, "bed", (0, "0:46", 0, 0, 0), one=False),
    timpani=_p("timpani", -2, "bed", (0, "0:47", 0, 0, 0), one=False), organ=_p("celesta", -2, "bed", (0, "0:20", 0, 0, 0), one=False), piano=_p("celesta", -4, "bed", (0, "0:0", 0, 0, 0), one=False))
MIDDLE = dict(violin1=74, violin2=69, viola=62, cello=52, bass=38, flute=79, piccolo=88, oboe=72, clarinet=69, bassoon=50, trumpet=69, trombone=56, horn=62, tuba=36, xylophone=84, marimba=72, vibes=76, glock=91, celesta=84, harp=64, timpani=43, guitar=57, left=84)
# strokes: (kit, or the program of an instrument with keys), key, dB, the key of the General MIDI drum kit. What is not here (whip, ratchet, lid ...) is a noise: orchestra.py makes it
DRUMS = dict(kick=("128:48 128:0", 36, -4, 36), snare=("128:48 128:0", 38, -4, 38), roll=("128:48 128:0", 38, -8, 38), tom=("128:48 128:0", 45, -4, 45), rim=("128:40 128:0", 37, -8, 37), tap=("128:40", 38, -1, 38), swish=("128:40", 40, -3, 38),
             hat=("128:32 128:0", 42, -10, 42), **{"hat-foot": ("128:32 128:0", 44, -12, 44)}, crash=("128:48 128:0", 57, -1, 57), splash=("128:32 128:0", 55, -4, 55), choke=("128:48 128:0", 59, -3, 57), ride=("128:32 128:0", 51, -9, 51), swell=("128:48 128:0", 57, -5, 57),
             gong=("128:48 128:0", 52, -2, 52), triangle=("128:32 128:0", 81, -14, 81), block=("128:32 128:0", 76, -7, 76), temple1=("1:115 0:115", 55, -4, 77), temple2=("1:115 0:115", 60, -4, 77), temple3=("1:115 0:115", 63, -4, 76), temple4=("1:115 0:115", 67, -4, 76),
             temple5=("1:115 0:115", 70, -5, 76))
_level = {}


def loudest(y):
    e = energy(np.stack([y, y], 1), len(y))
    return float(-.691 + 10 * np.log10(np.convolve(e, np.ones(20) / 20, "valid").max() + 1e-14))


def level(font, sound, key):
    """How many dB until a middle note, mezzoforte, has -26 LUFS: the instruments of a font are not equally loud, and another font has other habits."""
    q = str(font), sound, key
    if q not in _level:
        y = Player(font, sound, one=False, loose=0).play([N(.05, .4 if sound.startswith("128:") else .9, key, .57)], 1.6)
        _level[q] = -26 - loudest(y)
    return _level[q]


def _strokes(who, row, sec, font):
    """The drums: what the font has is sampled, the rest is made."""
    y, by = np.zeros(int(round(sec * RATE)), np.float32), {}
    for q in row:
        by.setdefault(q.p, []).append(q)
    for name, notes in by.items():
        kit, key, g, _ = DRUMS.get(name, ("", 0, 0, 0))
        kit = kit and pick(font, kit)
        if not kit:
            r = chance("strokes", who, name)
            for i, q in enumerate(notes):
                v = O.drum(name, float(np.clip(q.k + r.normal(0, .025), .05, 1.1)), int(r.integers(5)) if name != "tick" else i % 2) * np.float32(db(cartoon.KIT.get(name, -5) + O.LEVEL.get(name, -12)))
                a = int(q.on * RATE)
                y[a:a + len(v)] += v[:max(0, len(y) - a)]
            continue
        if name == "swell":                                    # soft sticks on a cymbal, louder and louder
            r, hits = chance("swell"), []
            for q in notes:
                t = q.on
                while t < q.off - .01:
                    hits.append(N(t, t + .5, key, float(q.k * (.10 + .75 * ((t - q.on) / (q.off - q.on)) ** 1.6))))
                    t += .052 * r.normal(1, .08)
        else:
            hits = [N(q.on, q.on + (.16 if name == "choke" else 1.5), key, q.k) for q in notes]
        v = Player(font, kit, one=False, loose=.45).play(hits, sec, seed=name)
        if name == "choke":                                    # a hand takes hold of it
            t = np.arange(len(v)) / RATE
            v *= np.exp(-np.clip(t - notes[-1].on - .16, 0, 2) / .03)
        y += v * np.float32(db(level(font, kit, key) + g))
    return y


def stems(s, sec, home=None, only=None):
    """Every player alone, one after the other, dry, already as loud as in the mix -> who, (one channel, chair, track)."""
    have, mine = fonts(home), own(home).get("band", {})
    if not have:
        raise Missing("no sound font on this computer. MuseScore brings one along (musescore.org), or put a file .sf2 or .sf3 somewhere and name it in FILM/sounds/players.json: {\"fonts\": [\"/path/to/it.sf2\"]}")
    have = (have * 2)[:2]
    for who, row in s.parts.items():
        if only and who not in only or not row:
            continue
        how = s.how.get(who, {})
        if who in ("kit", "small", "pulse"):
            yield who, (_strokes(who, row, sec, have[0]) * np.float32(db(how.get("gain", 0.))), "kit" if who == "kit" else "small", how.get("track", "bed"))
            continue
        b = {**BAND[who], **mine.get(who, {})}
        y = 0
        for j, (n, ways, g, cents, late) in enumerate(b["says"]):
            star = any("*" in q.fl for q in row) and re.search(r":4[489]\b", ways)       # the font has strings that tremble
            for notes, w in ([([q for q in row if "*" not in q.fl], ways), ([q for q in row if "*" in q.fl], re.sub(r":4[89]\b", ":44", ways))] if star else [(row, ways)]):
                sound = pick(have[n], w)
                if sound is None:
                    raise Missing(f"the sound font {have[n].name} has none of {w}, which {who} needs")
                p = Player(have[n], sound, b["one"], b["vib"], cents + how.get("tune", 0.), 1. if "still" not in how else 1.6, b["less"])
                y = y + p.play(spelled(notes, bool(star)), sec, seed=(who, j), late=late) * np.float32(db(level(have[n], sound, MIDDLE[b["seat"]]) + g))
        yield who, (y * np.float32(db(b["gain"] + how.get("gain", 0.))), b["seat"], how.get("track", b["track"]))


# ==================================================================== the room, and the recording
SOUND = dict(low=65., high=6800., wide=.62, drive=1.35, presence=-2.5, warm=2.5)     # a good recording of about 1950. For today: high=16000, wide=1, drive=1.05, presence=0, warm=0


def recorded(y, low, high, wide, drive, presence, warm):
    """Nothing very low or very high, warm at 230 Hz, not sharp at 2300, narrow, an engineer's hand on the fader, soft at its loudest. One curve for whatever goes in.
    Sampled players are recorded close, one by one: added up they are 5 dB too sharp between 2 and 5 kHz beside a real band in a real room, and thin below 250 Hz."""
    n = sfft.next_fast_len(len(y) + 9600, real=True)
    f = np.maximum(sfft.rfftfreq(n, 1 / RATE), 1.)
    h = (f / low) ** 2 / np.sqrt(1 + (f / low) ** 4) / np.sqrt(1 + (f / high) ** 5) * db(presence * np.exp(-(np.log2(f / 2300) / 1.1) ** 2) + warm * np.exp(-(np.log2(f / 230) / 1.2) ** 2))
    h = h.astype(np.float32)[:, None]
    y = sfft.irfft(sfft.rfft(np.asarray(y, np.float32), n, axis=0) * h, n, axis=0)[:len(y)]
    m, d = (y[:, 0] + y[:, 1]) / 2, (y[:, 0] - y[:, 1]) / 2 * np.float32(wide)
    y = np.stack([m + d, m - d], 1)
    y *= np.float32(db(-15.5 - lufs(energy(y, len(y)))))
    e = 10 * np.log10(np.mean(y[:len(y) // 480 * 480].reshape(-1, 480, 2) ** 2, axis=(1, 2)) + 1e-9)
    slow, g = -60., []
    for v in e:                                                # loud passages come down a little, slowly
        slow += (v - slow) * (.45 if v > slow else .045)
        g.append(min(0., (-18. - slow) * (1 - 1 / 1.7)))
    y *= db(np.interp(np.arange(len(y)), np.arange(len(g)) * 480 + 240, g)).astype(np.float32)[:, None]
    return np.tanh(y * np.float32(drive)) / np.float32(drive)


_ear = {}


def felt(y):
    """How loud one player is, ten times a second, as the ear hears it (as waves.energy, but for one channel and quick)."""
    n, hop = sfft.next_fast_len(len(y) + 2400, real=True), RATE // 10
    if n not in _ear:
        _ear.clear()
        _ear[n] = ear(n).astype(np.complex64)
    y = sfft.irfft(sfft.rfft(np.asarray(y, np.float32), n) * _ear[n], n)[:len(y) // hop * hop]
    return 2 * np.mean(y.reshape(-1, hop) ** 2, axis=1)


def perform(s, home=None, tail=None, loud=None, only=None):
    """A score, played. -> dict(full, under: two sounds in two columns, players: the loudness of every player, ten times a second). s.tail, s.loud, s.room = (wet, long) may stand in the score."""
    tail, loud = getattr(s, "tail", 2.) if tail is None else tail, getattr(s, "loud", -18.) if loud is None else loud
    wet, long = getattr(s, "room", (1., 1.25))
    sec, note = s.sec + tail, {}
    st, soft = Stage(sec, wet, long), getattr(s, "under", None)
    for who, (y, seat, track) in stems(s, sec, home, only):
        st.line(y, seat, 0., track if track == "bed" or track == "tune" and soft is not None else "rest", (0., 0.), wet)
        note[who] = felt(y)
    y = None
    close()                                                    # mixing needs the memory
    sound = {**SOUND, **own(home).get("sound", {})}
    bed = st.room("bed")
    if soft is None:
        full = recorded(st.room("rest") + bed, **sound)
    else:
        tune = st.room("tune")
        full = recorded(st.room("rest") + tune + bed, **sound)
        bed += tune * np.float32(db(soft))
        tune = None
    if getattr(s, "dead", False):                              # it stops dead: the hall hardly answers
        full = full * np.exp(-np.clip(np.arange(len(full)) / RATE - s.sec - .02, 0, 9) / .12)[:, None].astype("f4")
    full = cartoon._end(full, .5)
    for _ in range(3):
        full = full * np.float32(db(loud - lufs(energy(full, len(full)))))
        full = full * cartoon.hold(full, .81)[:, None]
    low = cartoon._end(cartoon._even(recorded(bed, **sound)), .5) if np.abs(bed).max() > 1e-6 else np.zeros_like(full)
    e = energy(low, len(low))
    top = -.691 + 10 * np.log10(np.convolve(e, np.ones(40) / 40, "valid").max() + 1e-14)
    low = low * np.float32(db(min(UNDER - lufs(e), UNDER + 4 - top))) if e.max() > 0 else low
    return dict(full=full, under=low, players=note)


# ==================================================================== for whoever cannot hear
NAMES = "C C# D Eb E F F# G Ab A Bb B".split()
tone = lambda p: f"{NAMES[int(p) % 12]}{int(p) // 12 - 1}"


def rubs(s, least=.2):
    """Half tones, sevenths and ninths that sound together for longer than a moment. Some are meant (a chord with a seventh, somebody who plays wrong); a slip of the pen looks the same. -> [(second, beat, how long, low, high, who)]"""
    rows = sorted((q.on, q.off, q.p, who) for who, r in s.parts.items() if who not in ("kit", "small", "pulse") for q in r)
    out = {}
    for i, (a, b, p, w) in enumerate(rows):
        for c, d, q, v in rows[i + 1:]:
            if c >= b:
                break
            t0, t1 = max(a, c), min(b, d)
            if t1 - t0 >= least and abs(p - q) % 12 in (1, 11) and abs(p - q) < 26:
                (lo, _), (hi, _) = sorted(((p, w), (q, v)))
                out.setdefault((round(t0, 2), lo, hi), [round(t1 - t0, 2), set()])[1].update((w, v))
    return [(t, round(s.clock.beat(t), 2), long, tone(lo), tone(hi), " ".join(sorted(who))) for (t, lo, hi), (long, who) in sorted(out.items())]


def balance(s, note, parts=8):
    """How loud every player is (LUFS) in so many parts of the piece, the leading one on top."""
    step = max(1, int(np.ceil(s.sec * 10 / parts)))
    cuts = range(0, max(1, int(s.sec * 10)), step)
    rows = {}
    for who, e in note.items():
        rows[who] = [(lambda q: -.691 + 10 * np.log10(np.mean(np.sort(q)[len(q) // 2:]) + 1e-12) if len(q) else -99)(e[a:a + step][e[a:a + step] > 1e-9]) for a in cuts]
    head = f"{'from second':12}" + "".join(f"{a / 10:7.1f}" for a in cuts)
    return "\n".join([head] + [f"{who:12}" + "".join(f"{v:7.0f}" if v > -60 else "      ." for v in r) for who, r in sorted(rows.items(), key=lambda q: -max(q[1]))])


# ==================================================================== a score as a MIDI file
def midi(s, file, title=""):
    """Type 1, 480 to a beat. First track: the beats (every change of speed) and what happens when, as markers. Then one track for each player, as written: no loose hands, so a notation program shows the bars."""
    def number(n):
        out = [n & 127]
        while n := n >> 7:
            out.append(n & 127 | 128)
        return bytes(out[::-1])
    word = lambda kind, t: b"\xff" + bytes([kind]) + number(len(t.encode())) + t.encode()

    def track(ev):
        out, at = b"", 0
        for t, _, d in sorted(ev, key=lambda e: e[:2]):
            out, at = out + number(max(0, t - at)) + d, max(at, t)
        out += b"\x00\xff\x2f\x00"
        return b"MTrk" + struct.pack(">I", len(out)) + out
    tick = lambda sec: max(0, int(round(s.clock.beat(sec) * 480)))
    b, t = s.clock.b, s.clock.s
    ev = [(0, 0, word(3, title or "score")), (0, 1, b"\xff\x58\x04\x04\x02\x18\x08")]
    for b0, b1, t0, t1 in zip(b, b[1:], t, t[1:]):
        ev.append((int(round(b0 * 480)), 2, b"\xff\x51\x03" + struct.pack(">I", min(0xFFFFFF, max(1, int(round((t1 - t0) / (b1 - b0) * 1e6)))))[1:]))
    ev += [(tick(sec), 3, word(6, text)) for sec, text in s.events]
    tracks, channels = [track(ev)], {}
    for who, row in s.parts.items():
        drums = who in ("kit", "small", "pulse")
        program = 0 if drums else int(BAND[who]["says"][0][1].split()[-1].split(":")[1])
        ch = 9 if drums else channels.setdefault(program, len(channels))
        port, ch = (0, 9) if drums else (ch // 15, (ch % 15) + (ch % 15 > 8))
        ev = [(0, 0, word(3, who)), (0, 1, b"\xff\x21\x01" + bytes([port])), (0, 2, bytes([0xC0 | ch, program]))]
        for q in row:
            if drums and q.p not in DRUMS:
                continue
            p, a = DRUMS[q.p][3] if drums else int(round(q.p)), tick(q.on)
            ev += [(a, 5, bytes([0x90 | ch, p, int(np.clip(round(127 * min(1., q.k) ** .78), 6, 127))])), (max(a + 30, tick(q.off) if not drums or q.p == "swell" else a + 60), 4, bytes([0x80 | ch, p, 0]))]
        tracks.append(track(ev))
    Path(file).write_bytes(b"MThd" + struct.pack(">IHHH", 6, 1, len(tracks), 480) + b"".join(tracks))
    return len(tracks) - 1


# ==================================================================== a score by its name: a mood of the kit, or a cue of the film
def cue(home, name):
    """The function of a cue in FILM/sounds/cues, or None."""
    folder = Path(home) / "sounds" / "cues"
    for f in sorted(folder.glob("*.py")) if folder.is_dir() and re.fullmatch(r"[A-Za-z_]\w*", name) else ():
        if re.search(rf"^def {name}\(", f.read_text(encoding="utf-8"), re.M):
            return getattr(load(f), name)
    return None


def load(file):
    """A file with cues. While it is read it may import its neighbours (the theme lies in one of them)."""
    file = Path(file).resolve()
    name = "cues_" + file.stem
    if name not in sys.modules:
        m = importlib.util.module_from_spec(importlib.util.spec_from_file_location(name, file))
        sys.modules[name] = m
        sys.path.insert(0, str(file.parent))
        try:
            m.__spec__.loader.exec_module(m)
        finally:
            sys.path.remove(str(file.parent))
    return sys.modules[name]


def pictures(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def moved(f, first, stop, hits):
    """The times for a cue whose row has moved: first, stop and hits as they stand in the row; everything else that the cue names lies between the same neighbours as before."""
    was = {k: p.default for k, p in inspect.signature(f).parameters.items()}
    old = [was["first"], *sorted(was.get("hits", ())), was["stop"]]
    new = [first, *sorted(hits), stop]
    if len(old) != len(new):
        raise ValueError(f"{f.__name__} is written for {len(old) - 2} hits, the row has {len(new) - 2}: {list(hits)}. Write it anew, or give the row the hits it is written for: {list(was.get('hits', ()))}")
    x, y = np.array(old, float), np.array(new, float)

    def go(v):
        if isinstance(v, (tuple, list)):
            return tuple(go(q) for q in v)
        return int(round(v + (y[0] - x[0] if v <= x[0] else y[-1] - x[-1] if v >= x[-1] else np.interp(v, x, y) - v))) if pictures(v) else v
    return {**{k: go(v) for k, v in was.items() if k not in ("first", "stop", "hits")}, "first": first, "stop": stop, **({"hits": tuple(hits)} if "hits" in was else {})}


def score(name, sec=None, hits=(), home=None):
    """A mood of the kit, as a score."""
    q = cartoon.Order(name, sec, hits, (), home, None, 0)
    s = cartoon.PIECES[name](q)
    for (t, w), (t2, _) in zip(q.hits, [*q.hits[1:], (None, None)]):
        if w == "hush" and name != "clockwork":
            s.cut(t + .16, t2 if t2 else q.sec - .05)
    s.sec, s.tail, s.room, s.loud = q.sec, cartoon.TAIL[name], cartoon.ROOM[name], cartoon.VOICE + q.m["level"]
    return s


# ==================================================================== files
def write(file, y):
    """All at once: whoever reads it at this moment gets the old one or the new one, never half of it."""
    half = Path(f"{file}.{os.getpid()}.half")
    with wave.open(str(half), "wb") as w:
        w.setnchannels(2), w.setsampwidth(2), w.setframerate(RATE)
        w.writeframes((np.clip(y, -1, 1) * 32767).astype("<i2").tobytes())
    os.replace(half, file)


def table(s, more={}):
    """What lies beside a piece as OUT.json: the second of every beat, and what happens when."""
    beats = [round(s.clock(b), 4) for b in range(int(np.ceil(s.clock.beat(s.sec))) + 1)]
    return json.dumps(dict(sec=round(s.sec, 4), **more, beats=beats, events=sorted(s.events)), ensure_ascii=False)


def keep(s, out, home=None, more={}):
    """Played and written: OUT.wav, OUT-under.wav, OUT.json. -> what there is to say about it."""
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    v = perform(s, home)
    write(out, v["full"])
    write(out.with_name(out.stem + "-under.wav"), v["under"])
    out.with_suffix(".json").write_text(table(s, more), encoding="utf-8")
    y, r = v["full"], rubs(s)
    lines = [f"{out}: {s.sec:.2f} s, it rings until {len(y) / RATE:.2f}; {lufs(energy(y, len(y))):.1f} LUFS, highest point {20 * np.log10(np.abs(y).max() + 1e-9):.1f} dB. Nobody has listened to it", balance(s, v["players"])]
    lines += [f"{len(r)} places where notes rub:"] + [f"  {t:6.2f} s, beat {b:g}, for {long:.2f} s: {lo} and {hi} ({who})" for t, b, long, lo, hi, who in r[:12]] if r else ["no two notes rub"]
    return "\n".join(lines)


def rows(home):
    """Every row of the storyboards whose music is a cue of the film. -> [(board, its number, name, function, times, row)]"""
    out = []
    about = Path(home) / "about.json"
    fps = json.loads(about.read_text(encoding="utf-8")).get("fps", FPS) if about.exists() else FPS
    for f in sorted((Path(home) / "boards").glob("*.json")):
        b = json.loads(f.read_text(encoding="utf-8"))
        for i, q in enumerate(b.get("music", ())):
            g = cue(home, q["music"])
            if g is not None:
                k = FPS / b.get("fps", fps)
                hits = [(h[0] if isinstance(h, (list, tuple)) else h) * k for h in q.get("hits", ())]
                as_is = lambda v: int(v) if float(v).is_integer() else v
                out.append((f.stem, i, q["music"], g, moved(g, as_is(q["from"] * k), as_is(q["to"] * k), [as_is(h) for h in hits]), q))
    return out


def fit(home, *only):
    """Plays what the storyboards name and what is not there yet, or no longer right. A cue that is asked for by name and that no storyboard names is played as it is written."""
    home, done, said = Path(home), {}, []
    jobs = [(board, name, g, times) for board, _, name, g, times, _ in rows(home) if not only or name in only]
    for name in only:
        if name not in [q[1] for q in jobs]:
            g = cue(home, name)
            if g is None:
                raise ValueError(f"there is no cue {name} in {home}/sounds/cues")
            was = {k: p.default for k, p in inspect.signature(g).parameters.items()}
            jobs.append(("in no storyboard yet", name, g, moved(g, was["first"], was["stop"], was.get("hits", ()))))
    band = json.dumps(own(home), sort_keys=True)
    for board, name, g, times in jobs:
        s = g(**times)
        key = hashlib.sha1(repr((sorted((w, sorted(map(repr, r))) for w, r in s.parts.items()), sorted(s.how.items()), s.sec, getattr(s, "tail", 0), getattr(s, "loud", 0), getattr(s, "room", 0), getattr(s, "dead", 0), band, PLAYED, *([s.under] if getattr(s, "under", None) is not None else []))).encode()).hexdigest()[:16]
        if done.setdefault(name, key) != key:
            said.append(f"{board}: a second row with the cue {name} and other times. One file cannot fit both: give the second one a name of its own (a function that calls the first)")
            print(said[-1], flush=True)
            continue
        file, note = home / "sounds" / "music" / f"{name}.wav", home / "sounds" / "music" / f"{name}.json"
        told = dict(key=key, hits=[round((h - times["first"]) / FPS, 4) for h in times.get("hits", ())])
        if file.exists() and note.exists() and json.loads(was := note.read_text(encoding="utf-8")).get("key") == key:
            if was != table(s, told):                          # the same notes, only what is said about them has changed: nobody has to play for that
                note.write_text(table(s, told), encoding="utf-8")
            continue
        said.append(f"{board}, " + keep(s, file, home, told) + "\n")
        print(said[-1], flush=True)
    return said


def named(what, a):
    """What the command line means: a mood, a file, or a file and a function."""
    if ".py" in what:
        file, _, name = what.partition(".py:")
        m = load(file + ".py" if name else what)
        g = getattr(m, name or Path(what).stem, None)
        if g is None:
            raise ValueError(f"{what}: no function {name or Path(what).stem} in it. There are: {', '.join(k for k, v in vars(m).items() if inspect.isfunction(v) and 'first' in inspect.signature(v).parameters)}")
        return g()
    hits = [(float(h.split("=")[0]), h.split("=")[1]) if "=" in h else float(h) for h in a.hits.split(",") if h]
    return score(music.mood_of(what), getattr(a, "for"), hits, a.home)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("do", choices=("fonts", "play", "midi", "fit"))
    p.add_argument("what", nargs="*")
    p.add_argument("--for", type=float)
    p.add_argument("--hits", default="")
    p.add_argument("--home")
    a = p.parse_args()
    try:
        if a.do == "fonts":
            have = fonts(a.what[0] if a.what else None)
            print("\n".join(f"{'first ' if i == 0 else 'second' if i == 1 else '      '} {f}  ({f.stat().st_size / 1e6:.0f} MB)" for i, f in enumerate(have)) or "no sound font")
            lib()
            print("fluidsynth is here" + ("" if have else ". Now a sound font: see players.py --help"))
        elif a.do == "fit":
            said = fit(a.what[0], *a.what[1:])
            print("everything that the storyboards name is played" if not said else "")
        elif len(a.what) != 2:
            p.error(f"{a.do} needs a mood or a cue, and a file for the result")
        elif a.do == "midi":
            s = named(a.what[0], a)
            print(f"{a.what[1]}: {midi(s, a.what[1], Path(a.what[0]).stem)} players, {sum(map(len, s.parts.values()))} notes, {s.sec:.2f} s")
        else:
            print(keep(named(a.what[0], a), a.what[1], a.home))
    except (Missing, ValueError, music.Unknown) as e:
        sys.exit(str(e))


if __name__ == "__main__":
    main()
