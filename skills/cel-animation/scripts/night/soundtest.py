"""The commands of soundkit.py: lists, pictures and measurements of the kit. Nobody here can listen, so every sound is drawn and measured."""
import re
import sys
import time

import numpy as np

from . import music, rooms, soundkit
from .noises import NOISES
from .waves import F, HOP, RATE, band, chance, db, energy, lufs, one, stereo, strong


# -------------------------------------------------------------------- pictures
def spectrum(y, wide, tall, lo=60, hi=14000):
    """Pitch over time as greys: low at the bottom, dark is loud."""
    n = 1024 if len(y) < 1.2 * RATE else 2048
    z = np.pad(y, (n // 2, n))
    at = np.linspace(0, len(y) - 1, wide).astype(int)
    f = np.abs(np.fft.rfft(np.stack([z[i:i + n] for i in at]) * np.hanning(n)))
    k = np.geomspace(hi, lo, tall + 1) / (RATE / n)
    v = np.stack([f[:, max(1, int(b)):max(2, int(np.ceil(a)) + 1)].max(1) for a, b in zip(k[:-1], k[1:])])
    v = 20 * np.log10(v / (v.max() + 1e-9) + 1e-6)
    return (255 - 215 * np.clip((v + 62) / 62, 0, 1)).astype("u1")


def picture(y, moment=None, wide=300, tall=104):
    """One sound: its spectrum, over it its loudness from -60 to 0 dB (orange), and a red line on its moment."""
    m = stereo(y).mean(1)
    im = np.repeat(spectrum(m, wide, tall)[:, :, None], 3, 2)
    edge = np.linspace(0, len(m), wide + 1).astype(int)
    c = np.r_[0, np.cumsum(m.astype(float) ** 2)]
    e = (c[np.maximum(edge[1:], edge[:-1] + 1).clip(max=len(m))] - c[edge[:-1]]) / np.maximum(1, np.diff(edge))
    v = np.clip(10 * np.log10(e / (e.max() + 1e-12) + 1e-9) / 60 + 1, 0, 1)
    row = ((1 - v) * (tall - 3)).astype(int)
    for x in range(wide):
        a, b = sorted((row[x], row[max(0, x - 1)]))
        im[a:b + 2, x] = 226, 92, 20
    if moment is not None:
        im[::3, min(wide - 1, int(moment * RATE / len(m) * wide))] = 200, 0, 40
    return im


def board(cells, file, cols=6, wide=300, tall=104):
    """Pictures with their names, as one sheet."""
    import skia as sk

    from .drawing import font, surface
    rows = -(-len(cells) // cols)
    s = surface(cols * (wide + 10) + 10, rows * (tall + 32) + 10)
    c = s.getCanvas()
    c.clear(0xfff7f5f0)
    letters, small, ink = font(14), font(11), sk.Paint(AntiAlias=True, Color=0xff222222)
    for i, (im, name, text) in enumerate(cells):
        x, y = 10 + i % cols * (wide + 10), 10 + i // cols * (tall + 32)
        c.drawImage(sk.Image.fromarray(np.dstack([im, np.full(im.shape[:2], 255, "u1")]).copy(order="C"), sk.kRGBA_8888_ColorType), x, y + 18)
        c.drawString(name, x, y + 13, letters, ink)
        c.drawString(text, x + letters.measureText(name) + 8, y + 13, small, ink)
    s.makeImageSnapshot().save(str(file), sk.kPNG if str(file).endswith("png") else sk.kJPEG, 90)
    print(f"{file}: {len(cells)} sounds")


def ways(name):
    """The usual sound and every word of its first group, and the first other word of the other groups."""
    groups = list(NOISES[name]["groups"].values())
    if not groups:
        return [""]
    return [w for w in groups[0].split()] + [w for g in groups[1:] for w in g.split()[1:]]


def sheet(file, *names):
    cells = []
    for q in names or NOISES:
        if q == "rooms":
            for r in list(rooms.ROOMS)[:-1]:
                loops = rooms.room(r)
                n = min(24 * RATE, *map(len, loops))
                y = sum(v[:n] for v in loops)
                cells.append((picture(y), r, f"24 s, {lufs(energy(y, n)):.0f} LUFS"))
        elif q == "music":
            for m in music.MOODS:
                y = music.compose(m, 24, [12])
                cells.append((picture(y), m, "24 s and its end, a hit at 12 s"))
        elif q not in NOISES:
            raise soundkit.Unknown(f"there is no sound {q!r}")
        else:
            for w in ways(q) if names else [""]:
                y, at = soundkit.make(q, w)
                cells.append((picture(y, at), f"{q} {w}".strip(), f"{len(y) / RATE:.2f} s, {strong(y) - soundkit.VOICE - soundkit.LOUDEST:.0f} dB"))
    board(cells, file)
    return 0


# -------------------------------------------------------------------- words
def listing(name=None):
    if name:
        q, *_ = soundkit.sort(name)
        c = NOISES[q]
        print(f"{q}: {c['what']}\n  on the picture: {c['at']}. At most {c['most']:g} s" + (', or as long as "for" says (pictures)' if c["lasts"] else "") + f". Beside a voice {c['level']:+d} dB")
        for g, ws in c["groups"].items():
            print(f"  {g}: {ws}")
        return 0
    print('NOISES  {"sound": NAME, "how": WORDS, "at": PICTURE}. The first word of each group is the usual one')
    for q, c in NOISES.items():
        print(f"  {q:10s} {c['what']}\n  {'':10s}   " + " | ".join(c["groups"].values()))
    print(f"  Every noise knows: {' '.join(soundkit.EVERY)}. Other names are understood: {' '.join(sorted(q for q in soundkit.OTHER if q not in NOISES))}")
    print('\nROOMS   about.json: "rooms": {PLACE: ROOM}\n  ' + ", ".join(rooms.ROOMS))
    print('\nMUSIC   {"music": MOOD, "from": PICTURE, "to": PICTURE, "hits": [PICTURE], "leave": "ring" | "fade" | "stop"}\n  ' + ", ".join(music.MOODS) + "\n  how: " + ", ".join(f"{k} ({v})" for k, v in music.WORDS.items()))
    return 0


def write(file, text):
    from .sound import write as save
    kind, _, more = text.partition(" ")
    if kind == "room":
        n = 40 * RATE
        y = sum(np.take(v, np.arange(n), axis=0, mode="wrap") for v in rooms.room(more))
        y, said = y * db(-17 - strong(y, .5)), "40 seconds, much louder than in the film"
    elif kind == "music":
        m, _, sec = more.partition(" ")
        y, said = music.compose(m, float(sec or 30), [float(sec or 30) / 2]), "a hit in the middle"
    else:
        name, _, how = text.partition(",")
        y, said = np.concatenate([np.pad(one(soundkit.make(name.strip(), how, i)[0]) * .7, ((0, RATE // 2), (0, 0))) for i in range(3)]), "three of them"
    save(file, y)
    print(f"{file}: {text}, {said}")
    return 0


def tape(file):
    """Everything once, for a person who listens: music, noises, rooms. Beside it a list with the times, to cross out what sounds wrong."""
    from pathlib import Path

    from .sound import write as save
    parts, rows, at = [], [], 0.
    def add(what, y, rest=.45):
        nonlocal at
        rows.append(f"{int(at // 60)}:{at % 60:04.1f}  {what}")
        parts.append(np.pad(stereo(y), ((0, int(rest * RATE)), (0, 0))).astype("f4"))
        at += len(parts[-1]) / RATE
    level = lambda y, to: y * min(db(to - strong(y)), .8 / (np.abs(y).max() + 1e-9))
    fade = lambda y, sec: y[:int(sec * RATE)] * np.minimum(1, np.arange(min(len(y), int(sec * RATE)))[::-1] / (.3 * RATE))[:, None]
    for m in music.MOODS:
        add(f"music {m}", level(music.compose(m, 12, [6]), -16)[:int(14.5 * RATE)])
    for name in NOISES:
        for how in ways(name)[:2 if name not in ("crowd", "bird", "dog", "breath", "door", "step") else 9]:
            y = stereo(soundkit.make(name, how)[0])
            add(f"{name} {how}".strip(), fade(level(y, -17), 3.2) if len(y) > 3.2 * RATE else level(y, -17))
    for r in list(rooms.ROOMS)[:-1]:
        y = sum(np.take(v, np.arange(int(4.5 * RATE)), axis=0, mode="wrap") for v in rooms.room(r))
        add(f"room {r} (much louder than in a film)", fade(level(y, -24), 4.5))
    save(file, np.concatenate(parts))
    Path(file).with_suffix(".txt").write_text("\n".join(rows) + "\n", encoding="utf-8")
    print(f"{file}: {len(rows)} sounds, {at / 60:.1f} minutes, and their times in {Path(file).with_suffix('.txt').name}")
    return 0


# -------------------------------------------------------------------- measuring
def begin(y, part=.1):
    """The second at which a sound is first as strong as a tenth (part) of its highest point."""
    e = np.abs(stereo(y)).max(1)
    return int(np.argmax(e > part * e.max())) / RATE


def share(y, lo, hi):
    """How much of a sound's strength lies between two pitches, 0 ... 1."""
    f = np.abs(np.fft.rfft(stereo(y).mean(1))) ** 2
    k = np.fft.rfftfreq(len(y), 1 / RATE)
    return float(f[(k >= lo) & (k < hi)].sum() / (f.sum() + 1e-20))


BEGINS = "creak|open|scrape|up|slide|stir|eat|rustle|zip|page|doors|run|horn|whistle|wheel|brake|far|growl"       # with these words a sound begins on the picture, it has no blow


def has_blow(name, how, moment):
    """Does the blow of this noise lie at its very beginning? Then it can be measured whether it comes on its picture."""
    first = "".join(list(NOISES[name]["groups"].values())[:1]).split(" ")[0]
    said = soundkit.sort(name, how)
    words = said[1] + said[2]
    group = next(iter(NOISES[name]["groups"].values()), "").split()
    words += [] if any(w in group for w in words) else [first]
    return NOISES[name]["at"] == "contact" and moment == 0 and not any(re.fullmatch(BEGINS, w) for w in words)


def faults(name, how, y, moment):
    """What is wrong with one noise."""
    c, out, top = NOISES[name], [], float(np.abs(y).max())
    if not np.isfinite(y).all():
        return ["is no sound"]
    if top < .003:
        out.append("is empty")
    if top > .9 or np.mean(np.abs(y) > .98 * top) > .25:
        out.append("is clipped")
    if len(y) / RATE > c["most"] + (.8 if "far" in how else .02):
        out.append(f"is too long: {len(y) / RATE:.2f} s, allowed are {c['most']}")
    if max(abs(float(y[0].max())), abs(float(y[-1].max()))) > .05 * top:
        out.append("begins or ends with a click")
    if share(y, 250, 9000) < .05:
        out.append("cannot be heard on a phone: nearly all of it lies under 250 Hz")
    late = begin(y, .2) - moment
    if late > .02 and has_blow(name, how, moment):
        out.append(f"its blow comes {late * 1000:.0f} ms after the picture")
    if c["at"] == "contact" and moment > 0:
        e = energy(y, len(y))
        k = int(moment * 100)
        if e[max(0, k - 1):k + 6].max() < .3 * e.max() and name != "bus" and name != "car":
            out.append("its loudest point does not lie on the picture")
    return out


def shape(y):
    """Two numbers of a blow: how far it has died away 45 to 85 ms after it (dB, the quietest 15 ms of them), and whether something comes down again 80 to 160 ms after it (dB over that quiet)."""
    m = np.r_[stereo(y).mean(1), np.zeros(RATE // 3)]
    i = int(begin(y) * RATE)
    e = 10 * np.log10(np.convolve(m[i:i + RATE // 4] ** 2, np.ones(720) / 720, "valid")[::48] + 1e-12)        # 15 ms, every ms
    calm = e[45:85].min()
    return calm - e[:20].max(), e[80:160].max() - calm


def step_or_door(y):
    """Told by measuring only. A foot comes down twice, heel and ball, and is quiet between them. A door comes once, and the leaf, the frame and the wall go on."""
    calm, again = shape(y)
    return "step" if again > 9 else "door"


def on_time(desk, shot, q):
    """Does a blow come on its picture? Measured on the track of the noises alone: the steepest rise within a third of a second. Gives back by how many pictures it is off, or None."""
    fps = desk.film.fps
    at = desk.at(shot.start + q.get("at", 0))
    a = max(0, at - RATE // 6)
    y = np.abs(desk.part("noise", a, at + RATE // 6)).max(1)
    w = RATE // 500                                            # 2 ms
    e = np.sqrt(np.convolve(y ** 2, np.ones(w) / w, "full")[:len(y)])
    rise = e[w:] - e[:-w]
    first = int(np.argmax(rise > .5 * rise.max()))
    return round((a + first - at) / RATE * fps, 1) if rise.max() > 0 else None


def film(home, file=None):
    """The sound of a film without its pictures: mixed, measured, drawn, and written beside the picture as a sound file."""
    from pathlib import Path

    import skia as sk

    from . import sound
    from .drawing import font, surface
    from .film import Film
    f = Film(home)
    file = Path(file or f.out / "sound.png")
    file.parent.mkdir(parents=True, exist_ok=True)
    y = sound.mix(f)
    d = sound.last
    late = []
    for s in f.shots:
        for q in s.sounds:
            name = soundkit.sort(q["sound"], q.get("how", ""))[0] if soundkit.known(q["sound"]) and sound.own(f.home, q["sound"]) is None else None
            if name and has_blow(name, q.get("how", ""), soundkit.make(name, q.get("how", ""))[1]):
                off = on_time(d, s, q)
                if off is not None and abs(off) > 1:
                    late.append(f"shot {s.name}, picture {q.get('at', 0)}: {q['sound']} {q.get('how', '')} comes {off} pictures off")
    # ---- the picture: rows of 20 or 30 seconds, the spectrum of everything, under it the four tracks
    long = 20 if f.n / f.fps <= 90 else 30
    wide, tall, low = 1800, 150, 64
    rows = int(np.ceil(f.n / f.fps / long))
    high = tall + low + 78
    page = surface(wide + 20, rows * high + 10)
    c = page.getCanvas()
    c.clear(0xfff7f5f0)
    letters, ink = font(12), sk.Paint(AntiAlias=True, Color=0xff222222)
    colours = dict(voice=0xff1f6fb2, noise=0xffd9571a, music=0xff3a8f3f, room=0xff8a8a8a)
    pen = lambda col, w=1.: sk.Paint(AntiAlias=True, Color=col, Style=sk.Paint.kStroke_Style, StrokeWidth=w)
    g = d.gains(0, d.n)
    track = {k: 10 * np.log10(d.e[k] * (g[k] ** 2 if k in g else 1) + 1e-9) for k in colours}
    x_of = lambda sec, r: 10 + (sec - r * long) / long * wide
    for r in range(rows):
        top = 10 + r * high
        part = y[int(r * long * RATE):int((r + 1) * long * RATE)].mean(1)
        n = int(len(part) / RATE / long * wide)
        im = np.repeat(spectrum(part, n, tall)[:, :, None], 3, 2)
        c.drawImage(sk.Image.fromarray(np.dstack([im, np.full(im.shape[:2], 255, "u1")]).copy(order="C"), sk.kRGBA_8888_ColorType), 10, top + 62)
        for k, col in colours.items():
            e = track[k][int(r * long * 100):int((r + 1) * long * 100)]
            path = sk.Path()
            for i in range(0, len(e), 3):
                p = (10 + i / 100 / long * wide, top + 62 + tall + 4 + low * float(np.clip(-e[i:i + 3].max() - 10, 0, 50)) / 50)
                path.lineTo(*p) if i else path.moveTo(*p)
            c.drawPath(path, pen(col, 1.4))
        ends = [0, 0, 0]
        cues = [((s.start) / f.fps, f"| {s.name}", 0xff222222) for s in f.shots] + [((s.start + q.get("at", 0)) / f.fps, f"{q['sound']} {q.get('how', '')}".strip(), colours["noise"]) for s in f.shots for q in s.sounds] + \
            [((s.start + q.get("at", 0)) / f.fps, f"MUSIC {q['music']} {q.get('how', '')}", colours["music"]) for s in f.shots for q in s.music] + [((s.start + q.get("at", 0) + (h[0] if isinstance(h, list) else h)) / f.fps, "HIT" + (f" {h[1]}" if isinstance(h, list) else ""), colours["music"]) for s in f.shots for q in s.music for h in q.get("hits", ())] + \
            [((s.start + q.get("at", 0) + q["for"]) / f.fps, "music " + q.get("leave", "ring"), colours["music"]) for s in f.shots for q in s.music] + [(q["start"] / f.fps, f"{q['who']}: {q['says'][:34]}", colours["voice"]) for s in f.shots for q in s.lines]
        for sec, text, col in sorted(cues):
            if r * long <= sec < (r + 1) * long:
                x = x_of(sec, r)
                k = int(np.argmin([max(0, e - x) for e in ends]))
                c.drawString(text, x + 2, top + 12 + k * 17, letters, sk.Paint(AntiAlias=True, Color=col))
                c.drawLine(x, top + 2 + k * 17, x, top + 62 + tall, pen(col & 0x80ffffff, 1))
                ends[k] = x + 6 + letters.measureText(text)
        for s in range(0, long + 1, 5):
            if (r * long + s) <= f.n / f.fps:
                c.drawString(f"{r * long + s} s", x_of(r * long + s, r) - (20 if s == long else 0), top + 62 + tall + low + 14, letters, ink)
    page.makeImageSnapshot().save(str(file), sk.kPNG)
    sound.write(file.with_suffix(".wav"), y)
    print(f"{file}: voices blue, noises orange, music green, rooms grey, from -10 down to -60 dB\n{file.with_suffix('.wav')}\n{sound.heard()}")
    said = [f"shot {a}, picture {b}: {t}" for a, b, t in d.said] + late
    said += [t for s in f.shots for at, _, words in sound.ask(f, s) if (t := f"shot {s.name}, picture {at}: {words}") not in said]
    print("\n".join(["LOOK  " + t for t in said]) or f"OK: {sum(len(s.sounds) for s in f.shots)} noises, those with a blow lie on their picture")
    return int(bool(said))


class _Film:
    """A film of nothing but sounds, for the planted faults."""

    def __init__(self, shots, fps=24, **more):
        from types import SimpleNamespace as N
        self.home, self.fps, self.voices, self.beds, self.rooms, self.shots, self.n = "/nowhere", fps, more.get("voices", {}), (), more.get("rooms", {}), [], 0
        for i, s in enumerate(shots):
            lines = [{**q, "start": self.n + q.get("at", 0)} for q in s.get("lines", ())]
            self.shots.append(N(name=f"{i + 1:02d}", row={"place": s.get("place", "nowhere")}, start=self.n, end=self.n + s["frames"], n=s["frames"], sounds=s.get("sounds", ()), music=s.get("music", ()), lines=lines))
            self.n += s["frames"]

    def shot(self, name):
        return next(s for s in self.shots if s.name == name)


def speech(sec, k=1., number=0):
    """A stand-in for a recorded line: noise that swells five times a second, with the pitch range of a voice."""
    n = int(sec * RATE)
    t = np.arange(n) / RATE
    y = band(chance("speech", number).standard_normal(n), 180, 3200) * (.1 + np.sin(np.pi * 4.6 * t) ** 2)
    return stereo(one(y) * k).astype(F)


def planted():
    """Faults that are put in on purpose. Each must be found, and the same film without the fault must be quiet."""
    from . import sound
    line = lambda k=1., who="ann", at=24, n=0: dict(who=who, says="", at=at, sound=speech(2.5, k, n), recorded=True)
    good = dict(frames=240, place="kitchen", lines=[line()], sounds=[dict(sound="cup", at=12)], music=[{"music": "warm", "at": 0, "for": 240}])

    def run(shot, **more):
        film = _Film([shot], **more)
        d = sound.Desk(film)
        y = d.mix()
        return d, y
    out = []
    say = lambda what, ok, more="": out.append((what, ok, more))
    d, y = run(good)
    say("a film without a fault: nothing is told", not d.said, str(d.said))
    voice = lambda d: lufs(d.e["voice"]) + d.told["raised"]
    say("  its voices lie at -20 LUFS, its peaks under -2 dB", abs(voice(d) + 20) < 1 and d.told["peak"] <= -2, sound.heard(d))
    d, _ = run({**good, "sounds": [dict(sound="gloop", at=12)]})
    say("a sound nobody knows", any("gloop" in t for *_, t in d.said))
    d, _ = run({**good, "sounds": [dict(sound="door", how="purple", at=12)]})
    say("a word the sound does not know", any("purple" in t for *_, t in d.said))
    d, _ = run({**good, "music": [{"music": "warm", "at": 0, "for": 500}]})
    say("music that runs over the end of the film", any("over the end" in t for *_, t in d.said))
    d, _ = run({**good, "sounds": [{"sound": "engine", "at": 0, "for": 230, "loud": 12}]})
    say("a loud noise over speech", any("dB over the rest" in t for *_, t in d.said), str(d.told["over"]))
    d, _ = run({**good, "lines": [line(.02)], "music": [], "sounds": []})
    say("a recording that is much too quiet is brought to -20 LUFS", abs(voice(d) + 20) < 1, sound.heard(d))
    d, _ = run({**good, "lines": [], "music": [], "sounds": []})
    say("a film with only a quiet room in it stays quiet, and that is told", d.told["loudness"] < -30 and any("hardly anything" in t for *_, t in d.said), sound.heard(d))
    d, _ = run({**good, "lines": [line(0.)]})
    say("a recording that is silent", any("is silent" in t for *_, t in d.said))
    two = [line(1, "ann", 10, 1), line(1, "ben", 120, 2)]
    levels = []
    for voices in ({}, {"ben": {"loud": 2.}}):
        d = sound.Desk(_Film([{**good, "lines": two, "music": [], "sounds": []}], voices=voices))
        e = [lufs(energy(d.part("voice", a, b), b - a)) for a, b, *_ in d.says]
        levels.append(e[1] - e[0])
    say('"loud": 2 of a voice in about.json makes recorded lines 6 dB louder', abs(levels[1] - levels[0] - 6) < .5, f"{levels[1] - levels[0]:.1f} dB")
    hit = sound.Desk(_Film([{**good, "lines": [], "music": [], "place": "nowhere", "sounds": [dict(sound="hit", how="wood", at=100)]}])).mix()
    say("a hit lies on its picture", abs(begin(hit) * 24 - 100) < .5, f"picture {begin(hit) * 24:.2f}")
    m = music.compose("warm", 20, [12.5])
    e = band(m.mean(1), 60, 0) ** 2
    rise = lambda s: 10 * np.log10(e[int((s + .005) * RATE):int((s + .105) * RATE)].mean() / e[int((s - .105) * RATE):int((s - .005) * RATE)].mean())
    say("music arrives on its hit and on its end", rise(12.5) > 3 and rise(20) > 3, f"{rise(12.5):.0f} and {rise(20):.0f} dB louder than just before")
    stop = music.compose("chase", 8, leave="stop")
    say('music with "leave": "stop" is silent after its end', np.abs(stop[int(8.04 * RATE):]).max(initial=0) < 1e-3)
    return out


def test():
    start, bad, count = time.time(), 0, 0
    for name in NOISES:
        for how in ways(name):
            y, moment = soundkit.make(name, how)
            count += 1
            for f in faults(name, how, y, moment):
                bad += 1
                print(f"FAULT  {name} {how}: {f}")
        a, b = soundkit.make(name, "", 1)[0], soundkit.make(name, "", 2)[0]
        if NOISES[name]["what"] and len(a) == len(b) and np.allclose(a, b, atol=1e-4) and name not in ("beep", "phone"):                             # small machines always say the same
            bad += 1
            print(f"FAULT  {name}: two of them are the same")
    print(f"noises: {len(NOISES)} names, {count} kinds, measured one by one")
    kinds = [("step", f"{on}, {who}", n) for on in ("wood", "tile", "carpet", "stone", "street", "wet") for who in ("man", "woman", "boots") for n in range(3)] + \
            [("door", how, n) for how in ("wood", "slam", "glass", "metal", "garden", "wood soft") for n in range(9)]
    right = sum(step_or_door(soundkit.make(q, h, f"blind {n}")[0]) == q for q, h, n in kinds)
    print(f"steps against doors, told by measuring only: {right} of {len(kinds)} right")
    bad += right < .9 * len(kinds)
    for r in list(rooms.ROOMS)[:-1]:
        for loop in rooms.room(r):
            j = np.abs(np.diff(np.r_[loop[-200:], loop[:200]].mean(1)))
            if j[199] > 6 * np.median(j) + 1e-5:
                bad += 1
                print(f"FAULT  room {r}: one hears the seam")
        y = sum(np.take(v, np.arange(24 * RATE), axis=0, mode="wrap") for v in rooms.room(r))
        k = lufs(energy(y, len(y)))
        half, aim = strong(y, .5), rooms.OUTSIDE if rooms.outside(r) else rooms.INSIDE
        if not aim - 4 < half < aim + 1 or k > aim + 1:
            bad += 1
            print(f"FAULT  room {r}: {k:.1f} LUFS, its loudest half second {half:.1f}, wanted are {aim:g}")
    print(f"rooms: {len(rooms.ROOMS) - 1}, seam and loudness measured")
    for what, ok, more in planted():
        bad += not ok
        print(("ok     " if ok else "FAULT  ") + what + (f"  [{more}]" if more and (not ok or "its loudness" in what) else ""))
    print(f"{'OK' if not bad else f'{bad} FAULTS'}, {time.time() - start:.0f} s. This measures. It does not know whether a sound is pleasant: a person must listen once")
    return int(bool(bad))


COMMANDS = {"list": listing, "sheet": sheet, "write": write, "tape": tape, "film": film, "test": test}


def main(a, page):
    if not a or a[0] in ("-h", "--help", "help"):
        print(page)
        return 0
    if a[0] not in COMMANDS:
        print(f"CANNOT RUN: there is no command {a[0]!r}. There are: {', '.join(COMMANDS)}")
        return 2
    try:
        return COMMANDS[a[0]](*a[1:])
    except (soundkit.Unknown, music.Unknown, TypeError, ValueError) as e:
        print(f"CANNOT RUN: {e}")
        return 2
