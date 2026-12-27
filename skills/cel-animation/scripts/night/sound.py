"""Sound: noises, the tone of every place, music and lines, mixed once for the whole film, so a sound may run over a cut.

A noise is a name of the sound kit (soundkit.py list), a file in sounds/ (any format that ffmpeg reads) or a function in sounds/code.py:  def thud(rate): ...  gives numbers from -1 to 1.
A file wins over the kit. A line without a recording gets a voice that mumbles it: good enough to judge the timing, and the mouth has something to follow.

The mix: every person is brought to the same loudness. Noises have their natural strength beside a voice, "loud": 1. Rooms change with the place and fade over the cut.
Where somebody speaks, music and noises go down, only as far as needed. A speaker who is seen small stands farther away and is softer and duller. A blow that matters lies 7 dB over the voices.
At the end the voices lie at -20 LUFS ("loudness"), or the whole film if nobody speaks. The peaks stay under -2 dB. How it came out: night.py hear."""
import json
import os
import re
import shutil
import subprocess
import wave
from functools import lru_cache
from pathlib import Path

import numpy as np

from . import music, rooms, soundkit
from .drawing import Wrong, open_code
from .soundkit import HIT, LOUDEST, VOICE
from .waves import F, HOP, RATE, band, db, echo, energy, lufs, one, pan, strong

LUFS, CEILING = -20., -2.                                      # the finished film: the loudness of its voices (of everything, if nobody speaks), and its highest peak in dB
UNDER_MUSIC, UNDER_NOISE, UNDER_ROOM = 14., 8., 10.            # so many dB a voice stands over music, over noises and over the tone of the place
NEAR = 1 / 6                                                   # a head smaller than this share of the picture's height is a step back
STEP, DULL, ROOMY, FAR = 2.2, .55, .8, 1.7                     # for every halving: dB softer, how much treble goes (16000 Hz times 2 ** -.55), dB more of the room; and the most halvings
BEFORE, DIP = .33, 6.                                          # seconds before a blow that the ceiling holds down already, and by how many dB everything but the voices goes down there
FADE = .4                                                      # seconds: one room goes, the next one comes
EAR = (100, 200, 300, 400, 510, 630, 770, 920, 1080, 1270, 1480, 1720, 2000, 2320, 2700, 3150, 3700, 4400, 5300, 6400, 7700, 9500)      # Hz: the bands into which an ear sorts what it hears
STILL, LOOK = -66., .12                                        # softer than this (dB) in one band is under the noise of a living room; a noise is judged by its best LOOK seconds


def bands(v):
    """How strong a short piece is in every band of the ear, left and right."""
    e = np.abs(np.fft.rfft(v * np.hanning(len(v))[:, None], axis=0)) ** 2 * (16 / 3) / len(v) ** 2
    i = np.searchsorted(np.fft.rfftfreq(len(v), 1 / RATE), EAR)
    return np.stack([e[a:b].sum(0) for a, b in zip(i[:-1], i[1:])])


def tool(name):
    """ffmpeg or ffprobe: from the variable FFMPEG or FFPROBE, or from the path."""
    p = os.environ.get(name.upper()) or shutil.which(name)
    if not p:
        raise Wrong(f"{name} was not found. Install ffmpeg, or put the place of {name} into the variable {name.upper()}.")
    return p


_loaded = {}


def own(home, name):
    """A sound that the film brings along, one column for each ear, or None. The name may have its ending or not: thud, thud.wav."""
    k = str(home), name
    if k not in _loaded:
        _loaded[k] = None
        code = Path(home) / "sounds" / "code.py"
        folder = Path(home) / "sounds"
        file = next((f for f in [folder / name, *sorted(folder.glob(name + ".*"))] if f.is_file() and f.suffix != ".py"), None)
        if file:
            raw = subprocess.run([tool("ffmpeg"), "-v", "error", "-i", str(file), "-f", "f32le", "-ac", "2", "-ar", str(RATE), "-"], capture_output=True, check=True).stdout
            _loaded[k] = np.frombuffer(raw, "<f4").reshape(-1, 2)
        elif code.exists() and hasattr(open_code(code, home), name):
            v = np.asarray(getattr(open_code(code, home), name)(RATE), "f4")
            _loaded[k] = np.stack([v, v], 1) if v.ndim == 1 else v
    return _loaded[k]


def load(home, name, how="", number=0, sec=None):
    """A sound by its name: of the film, or of the kit. None if nobody knows it."""
    v = own(home, name)
    if v is None:
        try:
            v = soundkit.make(name, how, number, sec)[0]
        except soundkit.Unknown:
            return None
    return v


def single(rows):
    """Rows of sounds, one for each time: "at" may be a list."""
    out = []
    for q in rows:
        at = q.get("at", 0)
        out += [{**q, "at": a} for a in (at if isinstance(at, (list, tuple)) else [at])]
    return out


@lru_cache(200)
def mumble(text, pitch=170., speed=1.):
    """A voice without words: the melody and the rhythm of a line, made from the same letters as the mouth."""
    from .acting import LETTERS
    F = dict(wide=(800, 1250), open=(620, 1500), small=(480, 1650), round=(480, 850), purse=(350, 750), teeth=(320, 2200), tongue=(400, 1500), fv=(300, 1300), seal=(230, 900))
    rest, steps = text.lower().strip(), []
    while rest:
        for letters, mouth, long in LETTERS:
            m = re.match(letters, rest)
            if m:
                loud = 0. if mouth in ("rest", None) else .30 if mouth in ("teeth", "fv", "seal", "tongue") and long <= 1. else .34 if long < 1 else 1.
                steps.append((F.get(mouth, (400, 1200)), loud, long * (.072 if loud else .05) / speed))
                rest = rest[m.end():]
                break
        else:
            rest = rest[1:]
    if not steps:
        return np.zeros(1, "f4")
    n = [max(1, int(d * RATE)) for _, _, d in steps]
    soft = np.hanning(int(.034 * RATE))
    even = lambda v: np.convolve(np.pad(np.repeat(v, n), len(soft) // 2, mode="edge"), soft / soft.sum(), "valid")[:sum(n)]
    f1, f2, loud = even([s[0][0] for s in steps]), even([s[0][1] for s in steps]), even([s[1] for s in steps])
    t = np.arange(sum(n)) / RATE
    asks = text.strip().endswith("?")
    melody = 1 + .10 * np.sin(2 * np.pi * 1.7 * t) - .16 * t / t[-1] + (.34 if asks else 0) * np.clip(t / t[-1] * 3 - 2, 0, 1) + .012 * np.sin(2 * np.pi * 5.2 * t)
    phase = np.cumsum(pitch * melody) / RATE
    out = np.zeros_like(t)
    for h in range(1, 26):                                     # a buzzing reed, and two resonances that move like a mouth
        f = h * pitch * melody
        k = np.exp(-((f - f1) / 140) ** 2) + .55 * np.exp(-((f - f2) / 220) ** 2) + .06
        out += k / h ** .55 * np.sin(2 * np.pi * h * phase)
    out *= loud * np.minimum(1, np.minimum(t, t[-1] - t) / .03)
    return (out / (np.abs(out).max() or 1)).astype("f4")


def of_line(film, line):
    """The sound of a line of dialogue, and whether it was recorded."""
    if line.get("file"):
        v = own(film.home, line["file"])
        if v is not None:
            return v, True
    voice = film.voices.get(line["who"], {})
    v = mumble(line["says"], voice.get("pitch", 170), voice.get("speed", 1.)) * .5
    return np.stack([v, v], 1), False


def words_of(film, line):
    """The words of a recorded line and their times, in frames of the line: [(word, first, last), ...]. scripts/recordings.py measures them and writes words.json beside the recordings. None: nobody has."""
    if not line.get("file"):
        return None
    file, home = Path(line["file"]), Path(film.home) / "sounds"
    for f in [home / file.parent / "words.json", *sorted(home.rglob("words.json"))]:
        if f.exists() and isinstance(told := json.loads(f.read_text(encoding="utf-8")).get(file.stem), list) and told:
            return [(str(w), float(a) * film.fps, float(b) * film.fps) for w, a, b in told]
    return None


def loudness(v, fps):
    """How loud a sound is on each frame, 0 ... 1."""
    step = RATE / fps
    n = int(np.ceil(len(v) / step))
    e = np.array([np.sqrt(np.square(v[int(i * step):int((i + 1) * step)]).mean()) if int(i * step) < len(v) else 0. for i in range(n)])
    return e / (e.max() or 1.) if n else e


def stretches(e, start):
    """The parts with a voice in it, as film frames. Short gaps belong to the word, long ones are pauses."""
    on = np.flatnonzero(e > .10)
    out = []
    for i in on:
        if out and i - out[-1][1] <= 4:
            out[-1][1] = i
        else:
            out.append([i, i])
    return [(start + a, start + b + 1) for a, b in out]


# -------------------------------------------------------------------- what sounds when
def room_of(film, place, sure=False):
    """The tone of a place: what about.json says under "rooms", else what the words of its name say ("old_kitchen_wide": kitchen), else a quiet room. sure: None if it is only that last guess."""
    told = getattr(film, "rooms", None) or {}
    for q in (place, place.split("_")[0]):
        if q in told:
            if rooms.find(told[q]) is None:
                raise Wrong(f"rooms, {q}: there is no room {told[q]!r}. There are: {', '.join(rooms.ROOMS)}")
            return told[q]
    r, known = rooms.guess(place, _made(film, place))
    return r if known or not sure else None


def _made(film, place):
    """The hour for which a place was painted, if places.py has painted it: at night a street sounds different."""
    try:
        return (film.place(place).told.get("made") or {}).get("hour", "")
    except (AttributeError, OSError, ValueError):
        return ""


def recorded_room(film, place, room):
    """A recording of the tone of a place, as a circle: sounds/kitchen.wav for the place or the room called kitchen. A name that is also a noise (car, train) needs "room" before it: sounds/room car.wav."""
    names = dict.fromkeys(q for p in (place, place.split("_")[0], room) for q in (p, p.replace(" ", "_")))
    for q in [f"room{gap}{n}" for n in names for gap in (" ", "_")] + [n for n in names if not soundkit.known(n)]:
        v = own(film.home, q)
        if v is not None and len(v) >= RATE:
            k = id(v), rooms.outside(rooms.find(room))
            if k not in _circles:
                _circles[k] = v, rooms.as_loud([circle(v)], k[1])      # v is kept, so its number stays its own
            return _circles[k][1]
    return None


_circles = {}


def circle(v):
    """A recording that can be repeated without end: its end is laid over its beginning, so nobody hears the seam."""
    over = min(len(v) // 4, RATE // 5)
    ramp = np.linspace(0, 1, over)[:, None]
    return np.vstack([v[:over] * ramp + v[len(v) - over:] * (1 - ramp), v[over:len(v) - over]]).astype(F) if over else v


def halvings(film, shot, line):
    """How far away a speaker is: how many times the head is half as large as a sixth of the picture, 0 to 1.7. It counts where most of the line is heard and the speaker is seen; the voice does not jump at a cut.
    0 for a narrator, for somebody outside the picture, and with "near": true in the row of the line."""
    if line.get("near") or not hasattr(shot, "head_share"):
        return 0.
    best, a, b = (0, 0.), line["start"], line["start"] + max(1, len(line["loud_at"]))
    for s in film.shots[film.shots.index(shot):]:
        x, y = max(a, s.start), min(b, s.end)
        if x >= y:
            break
        share = s.head_share(line["who"], x - s.start, y - s.start)
        if share and y - x > best[0]:
            best = y - x, share
    return float(np.clip(np.log2(NEAR / best[1]), 0, FAR)) if best[1] else 0.


class Desk:
    """All sounds of a film on four tracks: voice, noise, music, room. A sound is (first sample, last sample, function that gives the samples i to j)."""

    def __init__(self, film, first=0, last=None):
        self.film, self.track, self.says, self.said = film, dict(voice=[], noise=[], music=[], room=[]), [], []
        self.names = []                                        # which noise of the track is which: (its number there, shot, row, its moment in seconds)
        self.far, self.hits, self.dips = [], [], []            # of every line: how many halvings; (first sample, last sample, shot, row) of every blow that matters; and where everything goes down before one
        self.at = lambda f: int(round(f * RATE / film.fps))
        self.n = self.at(film.n)
        self.first, self.last = first, film.n if last is None else last            # for a clip only what is heard in it is made
        self.near = lambda a, b: b + 6 * film.fps > self.first and a - 6 * film.fps < self.last
        self.voices()
        self.places()
        self.noises()
        self.music()

    def lay(self, track, v, a, k=1., side=0.):
        g, v = (k * np.array([min(1, 1 - side), min(1, 1 + side)])).astype(F), np.asarray(v, F)
        self.track[track].append((a, a + len(v), lambda i, j: v[i - a:j - a] * g))

    def note(self, shot, frame, text):
        self.said.append((getattr(shot, "name", None), int(frame), text))

    def voices(self):
        film, lines = self.film, [(s, q) for s in self.film.shots for q in s.lines]
        level = {id(q): lufs(energy(q["sound"], len(q["sound"]))) for _, q in lines}
        for s, q in lines:
            if level[id(q)] < -60:
                self.note(s, q.get("at", 0), f"the line of {q['who']} is silent" + (f" ({q['file']})" if q.get("file") else ""))
                continue
            usual = np.median([level[id(p)] for _, p in lines if p["who"] == q["who"] and p["recorded"] == q["recorded"] and level[id(p)] > -60])
            want = VOICE + float(np.clip(.4 * (level[id(q)] - usual), -5, 5)) + 20 * np.log10(max(1e-3, q.get("loud", 1.) * film.voices.get(q["who"], {}).get("loud", 1.)))
            a, v, far = self.at(q["start"]), q["sound"], halvings(film, s, q)
            if far > .05:                                      # a step back: softer and duller, and the room comes nearer. No echo: that sounds like an empty hall
                v = band(v, 0, 16000 * 2 ** (-DULL * far)).astype(F)
                want -= STEP * far
            self.lay("voice", v, a, float(db(want - level[id(q)])), q.get("pan", 0.))
            self.says.append((a, a + len(v), want, s, q))
            self.far.append(far)

    def places(self):
        film, spans = self.film, []
        for s in film.shots:
            r = room_of(film, s.row["place"])
            mine = recorded_room(film, s.row["place"], r) if rooms.find(r) != "none" else None
            if spans and spans[-1][2] == r and spans[-1][3] is mine:
                spans[-1][1] = s.end
            else:
                spans.append([s.start, s.end, r, mine])
        for a, b, r, mine in spans:
            for loop in (mine or rooms.room(r)) if self.near(a, b) else ():
                self.circle("room", loop, self.at(a), self.at(b), FADE if a else .1, FADE if b < film.n else .1)
        for bed in film.beds:
            a, b = film.shot(bed["from"]).start if "from" in bed else 0, film.shot(bed["to"]).end if "to" in bed else film.n
            v, k, side = own(film.home, bed["sound"]), bed.get("loud", 1.), bed.get("pan", 0.)
            if v is not None and len(v):
                loops = [circle(v)]
            elif rooms.find(bed["sound"]):
                loops = rooms.room(bed["sound"])
            elif soundkit.known(bed["sound"]):                 # a noise that lasts: a clock, a fire, a machine
                v, _ = soundkit.make(bed["sound"], bed.get("how", ""), f"bed {a}", (b - a) / film.fps)
                self.lay("room", v[:self.at(b) - self.at(a)], self.at(a), k, side)
                continue
            else:
                self.note(film.shots[0], 0, f"there is no sound {bed['sound']} for the bed")
                continue
            for loop in loops:
                self.circle("room", loop, self.at(a), self.at(b), bed.get("fade", .4), bed.get("fade", .4), k, side, inside=True)

    def circle(self, track, loop, a, b, into, out, k=1., side=0., inside=False):
        """A sound without end, between two cuts. It is half there on the cut itself (inside: it begins and ends within the two)."""
        u, w = max(1, int(into * RATE / 2)), max(1, int(out * RATE / 2))
        a, b = (a + u, b - w) if inside else (a, b)
        g = (k * np.array([min(1, 1 - side), min(1, 1 + side)])).astype(F)
        shift = len(loop) // 3

        def give(i, j):
            t = np.arange(i, j)
            v = loop[(t + shift) % len(loop)]
            e = np.minimum(np.clip((t - a + u) / (2 * u), 0, 1), np.clip((b + w - t) / (2 * w), 0, 1))
            return v * np.sqrt(e).astype(F)[:, None] * g
        self.track[track].append((a - u, b + w, give))

    def noises(self):
        film = self.film
        for s in film.shots:
            r, laid, twice = room_of(film, s.row["place"]), set(), []
            for i, q in enumerate(s.sounds):
                f, name = q.get("at", 0), q["sound"]
                if not self.near(s.start + f, s.start + f + q.get("for", 0)):
                    continue
                same = name, q.get("how", ""), f, q.get("pan", 0.)
                if same in laid:                               # one pair of feet does not step twice at once
                    twice.append(f)
                    if len(twice) == 1:
                        self.note(s, f, f"the noise {name} stands here twice, on the same picture. It is heard once. Two rows \"feet of\" the same person in one scene? One row takes the steps of all its shots")
                    continue
                laid.add(same)
                sec, side, v = q["for"] / film.fps if "for" in q else None, q.get("pan", 0.), own(film.home, name)
                if v is not None:
                    moment, v = 0., v * F(db(VOICE + LOUDEST - 3 - max(strong(v[:20 * RATE]), -60)))
                    v = v[:int(sec * RATE)] if sec else v
                else:
                    try:
                        v, moment = soundkit.make(name, q.get("how", ""), f"{s.name} {f} {i}", sec)
                    except soundkit.Unknown as e:
                        self.note(s, f, str(e))
                        continue
                    hall = rooms.walls(r) if r else None
                    v = echo(v, *hall).astype(F) if hall and len(v) < 20 * RATE else v
                a = self.at(s.start + f) - int(moment * RATE)
                if soundkit.blow(name, q.get("how", ""), q.get("hit"), own(film.home, name) is not None):
                    v = soundkit.weighty(v, moment, f"{s.name} {f} {i}", own(film.home, name) is None, name, q.get("how", ""))
                    v = v * F(db(VOICE + HIT - strong(v, .5)))
                    self.hits.append((a, a + len(v), s, q))
                    if np.abs(v).max() * q.get("loud", 1.) > db(CEILING):
                        self.dips.append(a + int(moment * RATE))
                self.lay("noise", v, a, q.get("loud", 1.), side)
                self.names.append((len(self.track["noise"]) - 1, s, q, moment))

    def music(self):
        film = self.film
        for s in film.shots:
            for i, q in enumerate(getattr(s, "music", ())):
                a, long = s.start + q.get("at", 0), q["for"]
                if not self.near(a, a + long):
                    continue
                if a + long > film.n:
                    self.note(s, q.get("at", 0), f"the music {q['music']} runs {a + long - film.n} frames over the end of the film: it ends with the film now")
                    long = film.n - a
                sec = long / film.fps
                late = [h for h in q.get("hits", ()) if (h[0] if isinstance(h, (list, tuple)) else h) >= long]
                if late:
                    self.note(s, q.get("at", 0), f"the music {q['music']} has a hit after its end: {late}")
                if long < 1:
                    continue
                t0 = self.at(a)
                talk = [((x - t0) / RATE, (y - t0) / RATE) for x, y, *_ in self.says if y > t0 and x < t0 + sec * RATE]
                hits = [(h[0] / film.fps, h[1]) if isinstance(h, (list, tuple)) else h / film.fps for h in q.get("hits", ()) if h not in late]
                try:
                    v = music.compose(q["music"], sec, hits, q.get("leave", "ring"), q.get("how", ""), talk, home=film.home)
                except music.Unknown as e:
                    self.note(s, q.get("at", 0), str(e))
                    continue
                radio = "radio" in q.get("how", "")
                level = VOICE + (-12 if radio else music.level_of(q["music"], film.home))
                self.lay("room" if radio else "music", v, t0, float(db(level + 20)) * q.get("loud", 1.), q.get("pan", 0.))

    # ---------------------------------------------------------------- the mix
    def part(self, track, i, j):
        out = np.zeros((j - i, 2), F)
        for a, b, give in self.track[track]:
            x, y = max(a, i), min(b, j)
            if x < y:
                out[x - i:y - i] += give(x, y)
        return out

    def gains(self, first, last):
        """How far music and noises go down under each voice, in steps of 10 ms: only as far as needed, a little before the voice begins, and gently back."""
        n = -(-(last - first) // HOP)
        soft_ = lambda e, k: np.convolve(e, np.ones(k) / k, "same")[:len(e)] if len(e) >= k else np.full(len(e), e.mean())
        e = {k: energy(lambda i, j, k=k: self.part(k, first + i, first + j), last - first) for k in self.track}
        ref = np.full(n, -99.)
        for a, b, want, *_ in self.says:
            x, y = (a - first) // HOP, (b - first) // HOP
            ref[max(0, x):max(0, y)] = np.maximum(ref[max(0, x):max(0, y)], want)
        db_ = lambda v: -.691 + 10 * np.log10(v + 1e-12)
        out = {}
        for k, under, most, lead, back in ("music", UNDER_MUSIC, 24, 25, 60), ("noise", UNDER_NOISE, 14, 4, 10), ("room", UNDER_ROOM, 8, 40, 120):
            need = np.where(ref > -90, np.clip(ref - under - db_(soft_(e[k], 40 if k == "music" else 10)), -most, 0), 0.)
            if len(need) > lead + back:
                need = np.lib.stride_tricks.sliding_window_view(np.pad(need, (back, lead)), lead + back + 1).min(1)
                need = soft_(need, max(3, lead))
            if k == "noise":                                   # a blow is not held down by a word
                for a, b, *_ in self.hits:
                    need[max(0, (a - first) // HOP):max(0, (b - first) // HOP)] = 0.
            if k == "room":                                    # who stands farther away has more of the room round the voice
                more = np.zeros(n)
                for (a, b, *_), far in zip(self.says, self.far):
                    more[max(0, (a - first) // HOP):max(0, (b - first) // HOP)] = ROOMY * far
                need = need + soft_(more, 40)
            for t in self.dips:                                # the ceiling holds the blow down: so it is quiet before it
                j = (t - first) // HOP
                w = int(BEFORE * 100)
                if 0 < j < n + 1:
                    i = max(0, j - w)
                    need[i:j] = np.minimum(need[i:j], -DIP * np.minimum(1, (np.arange(i, j) - (j - w)) / 8 + .125))
            out[k] = db(need)
        self.e = e
        return out

    def mix(self, first=0, last=None):
        film = self.film
        first, last = self.at(first), self.at(film.n if last is None else last)
        whole, n = last - first == self.n, last - first
        g = self.gains(first, last)
        out = np.zeros((n, 2), F)
        steps = np.arange(len(g["music"])) * HOP + HOP / 2
        for i in range(0, n, 10 * RATE):
            j = min(n, i + 10 * RATE)
            out[i:j] = self.part("voice", first + i, first + j)
            for k in ("music", "noise", "room"):
                out[i:j] += self.part(k, first + i, first + j) * np.interp(np.arange(i, j), steps, g[k]).astype(F)[:, None]
        over = self.over(g, first)
        want, raised = getattr(film, "loudness", LUFS), 0.
        spoken = want - VOICE if self.says and whole else None # with voices the film is as loud as its voices: a film with long pauses is not made louder until its voices shout and its blows hit the ceiling
        most = (9 if self.says or self.track["music"] or self.track["noise"] else 0) + max(0, want - LUFS) if whole else 4         # a film with only a quiet room in it stays quiet
        for x in range(3):                                     # to its loudness, and once more after the peaks were held down
            now = lufs(energy(out, n))
            if now < -70:
                break
            up = float(np.clip(want - now, -30 if whole else -4, most - raised)) if spoken is None else spoken
            raised += up
            out *= F(db(up))
            held = limit(out)
            if held > -.1 or not whole or spoken is not None:
                break
        now = lufs(energy(out, n))
        top = float(20 * np.log10(max(out.max(), -out.min()) + 1e-9)) if n else -99.
        self.told, self.mixed = dict(loudness=now, peak=top, over=over, raised=raised), (g, first, last)
        if whole and now < -70:
            self.note(film.shots[0], 0, "the film is silent")
        elif whole and spoken is None and abs(now - want) > 1.5:
            self.note(film.shots[0], 0, f"the film has {now:.1f} LUFS, wanted are {want:.0f}: hardly anything loud happens in it. No voice, no music?")
        return out

    def over(self, g, first):
        """For each line: how many dB the voice stands over everything else. What is less than 6 dB is told."""
        rest = sum(self.e[k] * g[k] ** 2 for k in g)
        out = []
        for a, b, want, s, q in self.says:
            x, y = max(0, (a - first) // HOP), (b - first) // HOP
            v = self.e["voice"][x:y]
            if y <= x or not len(v) or v.max() <= 0:
                continue
            on = v > v.max() * .02
            d = float(10 * np.log10(v[on].mean() / (rest[x:y][on].mean() + 1e-12)))
            out.append((round(d, 1), s.name, q["who"]))
            if d < 6:
                self.note(s, q.get("at", 0), f"the line of {q['who']} stands only {d:.0f} dB over the rest: move or soften what sounds under it")
        return sorted(out)

    def covered(self):
        """After the mix: the noises that nobody hears. Each one is taken out and held against everything else in the same moment, in the bands of an ear and in the better of the two ears.
        Its three best bands must stand over the rest. [(shot, picture, noise, loud, what covers it, from which "loud" on one hears it)]"""
        (g, first, last), long, out = self.mixed, int(LOOK * RATE), []
        steps, still = np.arange(len(g["music"])) * HOP + HOP / 2, 10 ** ((STILL - self.told["raised"]) / 10)
        for i, shot, q, moment in self.names:
            a, b, give = self.track["noise"][i]
            hit, best, looks = a + int(moment * RATE), None, ()
            if first <= hit < last:                            # a blow is judged where it falls, a noise that lasts wherever one hears it best
                end = max(a, min(b, last) - long)
                looks = np.linspace(a, end, int(np.clip((end - a) / RATE / .06, 1, 60))) if "for" in q else [hit - RATE // 250]
            for u in looks:
                u = max(first, int(u))
                w = min(u + long, last)
                if w - u < RATE // 100:
                    continue
                down = {k: np.interp(np.arange(u, w) - first, steps, g[k]).astype(F)[:, None] for k in g}
                own, x, y = np.zeros((w - u, 2), F), max(a, u), min(b, w)
                if x < y:
                    own[x - u:y - u] = give(x, y)
                rest = {k: self.part(k, u, w) * down.get(k, F(1)) for k in self.track}
                own *= down["noise"]
                rest["noise"] -= own
                over = 10 * np.log10((bands(own) + 1e-14) / (bands(sum(rest.values())) + still)).max(1)
                three = np.argsort(over)[::-1][:3]
                if best is None or over[three].mean() > best[0]:
                    best = float(over[three].mean()), float(over.max()), int((over > 0).sum()), three, rest
            if best is None or best[1] >= 8 or best[1] >= 0 and best[2] > 1 and best[0] >= 0:
                continue
            e = {k: float(bands(v)[best[3]].sum()) for k, v in best[4].items()}
            by = max(e, key=e.get)
            by = {"voice": "a voice", "music": "the music", "noise": "another noise", "room": "the room"}[by] if e[by] > still else "nothing, it is only too soft"
            loud = q.get("loud", 1.)
            out.append((shot.name, q.get("at", 0), f"{q['sound']} {q.get('how', '')}".strip(), loud, by, round(float(loud * db(3.5 - best[0])) + .05, 1)))
        return out


def limit(y):
    """One curve of strength that keeps every peak under the ceiling, also between two samples. In place. Gives back by how many dB at most."""
    w, n, top = RATE // 1000, len(y) * 1000 // RATE, db(CEILING)
    if not n or max(y.max(), -y.min()) < top * .8:
        return 0.
    peak = np.concatenate([np.abs(y[i:min(i + 10 * RATE, n * w)]).reshape(-1, w * 2).max(1) for i in range(0, n * w, 10 * RATE)])
    for i in np.flatnonzero(peak.reshape(-1)[:n // 100 * 100].reshape(-1, 100).max(1) > top * .7) if n >= 100 else ():
        a, b = max(0, i * 100 * w - 480), min(len(y), (i + 1) * 100 * w + 480)
        z = np.fft.rfft(y[a:b], axis=0)
        fine = np.abs(np.fft.irfft(z, (b - a) * 4, axis=0) * 4).max(1)[(i * 100 * w - a) * 4:][:400 * w]
        peak[i * 100:i * 100 + 100] = np.maximum(peak[i * 100:i * 100 + 100], np.pad(fine, (0, 400 * w - len(fine))).reshape(100, -1).max(1))
    g = np.minimum(1, top * .99 / np.maximum(peak, 1e-9))
    g = np.lib.stride_tricks.sliding_window_view(np.pad(g, 4, mode="edge"), 9).min(1)
    for i in range(1, n):                                      # it comes back slowly
        if g[i] > g[i - 1]:
            g[i] = min(g[i], g[i - 1] + (1 - g[i - 1]) * .012)
    g = np.convolve(np.pad(g, 2, mode="edge"), np.ones(5) / 5, "valid")
    g = np.minimum(g, np.lib.stride_tricks.sliding_window_view(np.pad(g, 2, mode="edge"), 5).min(1))
    for i in range(0, len(y), 10 * RATE):
        j = min(i + 10 * RATE, len(y))
        y[i:j] *= np.interp(np.arange(i, j) / w - .5, np.arange(n), g).astype(F)[:, None]
    np.clip(y, -top, top, out=y)
    return float(20 * np.log10(g.min()))


last = None                                                    # the desk of the last mix: last.said (what a person must look at), last.told (what was measured)


def mix(film, first=0, stop=None):
    """The whole sound of the film from frame first to frame stop."""
    global last
    last = Desk(film, first, stop)
    return last.mix(first, stop)


def ask(film, shot):
    """What is wrong with the sounds of a shot, before anything is mixed: [(picture, kind, words)]."""
    out = []
    for q in shot.sounds:
        if own(film.home, q["sound"]) is not None:
            if q.get("how"):
                out.append((q.get("at", 0), "late", f'the film has its own sound {q["sound"]} in sounds/, so "how": "{q["how"]}" does nothing. For the one of the kit, give your own another name'))
        else:
            try:
                name = soundkit.sort(q["sound"], q.get("how", ""))[0]
                if "for" in q and not soundkit.NOISES[name]["lasts"]:
                    out.append((q.get("at", 0), "late", f'the sound {q["sound"]} has its own length, "for" does nothing. Give a list in "at" to hear it more than once'))
            except soundkit.Unknown as e:
                out.append((q.get("at", 0), "missing", str(e)))
    for q in getattr(shot, "music", ()):
        f = q.get("at", 0)
        try:
            for h in q.get("hits", ()):
                h, what = h if isinstance(h, (list, tuple)) else (h, None)
                music.hit_of(q["music"], what, film.home)
                if not 0 < h < q["for"]:
                    out.append((f, "late", f"the music {q['music']} has a hit on its picture {h}, but it lasts from 0 to {q['for']}"))
            music.mood_of(q["music"], film.home), music.said_of(q.get("how", ""), q.get("leave", "ring"))
            if (said := music.misfit(film.home, q["music"], q["for"] / film.fps, [(h[0] if isinstance(h, (list, tuple)) else h) / film.fps for h in q.get("hits", ())])):
                out.append((f, "late", said))
        except music.Unknown as e:
            out.append((f, "missing", str(e)))
        if shot.start + f + q["for"] > film.n:
            out.append((f, "late", f"the music {q['music']} runs {shot.start + f + q['for'] - film.n} pictures over the end of the film"))
    first = next(s for s in film.shots if s.row["place"] == shot.row["place"]) is shot
    if first and room_of(film, shot.row["place"], True) is None and not any("from" not in b for b in film.beds):
        out.append((0, "missing", f'the name of the place {shot.row["place"]} does not say how it sounds, so it gets the tone of a quiet room. In about.json: "rooms": {{"{shot.row["place"].split("_")[0]}": "street day"}}, or "none". All rooms: soundkit.py list'))
    return out


def heard(desk=None):
    """One line about the last mix, for the program that prints."""
    d = desk or last
    t = d.told
    return "sound: " + (f"voices at {VOICE + t['raised']:.0f} LUFS, " if d.says else "") + f"the whole {t['loudness']:.1f} LUFS, highest peak {t['peak']:.1f} dB" + (f", the voices stand at least {t['over'][0][0]:.0f} dB over the rest" if t["over"] else "") + ". Nobody has listened to it"


def write(file, v):
    with wave.open(str(file), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(RATE)
        for i in range(0, len(v), 10 * RATE):
            w.writeframes((np.clip(v[i:i + 10 * RATE], -1, 1) * 32767).astype("<i2").tobytes())
