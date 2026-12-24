"""The commands of soundkit.py: lists, pictures and measurements of the kit. Nobody here can listen, so every sound is drawn and measured."""
import re
import sys
import time
from pathlib import Path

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


def large(cells, file, wide=1500, tall=230, lo=50, hi=14000):
    """Sounds one under the other, large, with a scale in Hz: [(name, words, sound, marks)]. marks: [(second, words)], red with words, blue without."""
    import skia as sk

    from .drawing import font, surface
    s = surface(wide + 60, len(cells) * (tall + 50) + 8)
    c = s.getCanvas()
    c.clear(0xfff7f5f0)
    letters, small = font(14), font(11)
    ink, red, blue, orange = (sk.Paint(AntiAlias=True, Color=q) for q in (0xff222222, 0xffc00030, 0x553050c0, 0xffe25c14))
    orange.setStyle(sk.Paint.kStroke_Style), orange.setStrokeWidth(1.3)
    for i, (name, words, y, marks) in enumerate(cells):
        x0, y0, m, sec = 46, 8 + i * (tall + 50), stereo(y).mean(1).astype(float), len(y) / RATE
        rows, k = np.zeros((tall, wide)), np.geomspace(hi, lo, tall + 1)
        at = np.linspace(0, len(m) - 1, wide).astype(int)
        for n, a, b in ((8192, 0, 300), (4096, 300, 1200), (1536, 1200, 1e9)):       # long windows for low tones, short ones for high
            z = np.pad(m, (n // 2, n))
            f = np.concatenate([np.abs(np.fft.rfft(np.stack([z[j:j + n] for j in part]) * np.hanning(n))) for part in np.array_split(at, 1 + wide // 200)]) / n
            for row in range(tall):
                if a <= np.sqrt(k[row] * k[row + 1]) < b:
                    p, q = k[row + 1] * n / RATE, k[row] * n / RATE
                    rows[row] = f[:, max(1, int(p)):max(int(p) + 1, int(np.ceil(q))) + 1].max(1)
        v = 20 * np.log10(rows / (rows.max() + 1e-12) + 1e-9)
        grey = (252 - 225 * np.clip((v + 70) / 70, 0, 1) ** 1.15).astype("u1")
        c.drawImage(sk.Image.fromarray(np.dstack([grey, grey, grey, np.full(grey.shape, 255, "u1")]).copy(order="C"), sk.kRGBA_8888_ColorType), x0, y0 + 32)
        c.drawString(name, x0, y0 + 13, letters, ink)
        c.drawString(words, x0 + letters.measureText(name) + 8, y0 + 13, small, ink)
        for f in (100, 200, 500, 1000, 2000, 5000, 10000):
            q = y0 + 32 + tall * np.log(hi / f) / np.log(hi / lo)
            c.drawLine(x0 - 5, q, x0, q, ink)
            c.drawString(f"{f} Hz", 2, q + 4, small, ink)
        edge = np.linspace(0, len(m), wide + 1).astype(int)
        e = np.r_[0, np.cumsum(m ** 2)]
        e = 10 * np.log10((e[np.maximum(edge[1:], edge[:-1] + 1).clip(max=len(m))] - e[edge[:-1]]) / np.maximum(1, np.diff(edge)) + 1e-12)
        way = sk.Path()
        for x, h in enumerate(np.clip((e - e.max()) / 60 + 1, 0, 1)):
            (way.lineTo if x else way.moveTo)(x0 + x, y0 + 32 + (1 - h) * (tall - 3))
        c.drawPath(way, orange)
        last = -99
        for t, text in marks:
            x = x0 + t / sec * wide
            c.drawLine(x, y0 + 32, x, y0 + 32 + tall, red if text else blue)
            if text and x > last:
                c.drawString(text, x + 1, y0 + 28, small, red)
                last = x + small.measureText(text) + 5
        c.drawString(f"{sec:.2f} s", x0 + wide - 40, y0 + 32 + tall + 11, small, ink)
    s.makeImageSnapshot().save(str(file), sk.kPNG if str(file).endswith("png") else sk.kJPEG, 90)
    print(f"{file}: {len(cells)} sounds")


def look(file, *names):
    """Recordings, or the sound of a film, large."""
    import subprocess

    from .sound import tool
    cells = []
    for f in names:
        raw = subprocess.run([tool("ffmpeg"), "-v", "error", "-i", f, "-f", "f32le", "-ac", "2", "-ar", str(RATE), "-"], capture_output=True)
        if raw.returncode or not raw.stdout:
            raise ValueError(f"{f} cannot be heard: {raw.stderr.decode()[-200:]}")
        y = np.frombuffer(raw.stdout, "<f4").reshape(-1, 2)
        cells.append((f.split("/")[-1], f"{lufs(energy(y, len(y))):.1f} LUFS, its loudest moment {strong(y):.1f}", y, []))
    large(cells, file)
    return 0


def score(file, mood, sec=None, hits="", home=None):
    """A piece for a cartoon, large, with its beats (blue) and what happens when (red). For whoever times a movement to it."""
    from . import cartoon
    hits = [(float(a), w or None) for a, _, w in (q.partition(":") for q in hits.split(",") if q)]
    y = cartoon.compose(music.mood_of(mood), float(sec) if sec else None, hits, home=home)["full"]
    j = cartoon.last
    large([(f"{mood} {j['sec']:g} s", f"a beat every {np.median(np.diff(j['beats'])) * 24:.1f} pictures of 24 in a second", y, [(t, "") for t in j["beats"]] + [(t, f"{w} ({round(t * 24)})") for t, w in j["events"]])], file)
    for t, w in j["events"]:
        print(f"  {t:7.2f} s  picture {round(t * 24):4}  {w}")
    print("  beats on the pictures", *(f"{t * 24:.0f}" for t in j["beats"]))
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
    from . import cartoon
    print('\nMUSIC   {"music": MOOD, "from": PICTURE, "to": PICTURE, "hits": [PICTURE], "leave": "ring" | "fade" | "stop"}\n  ' + ", ".join(m for m in music.MOODS if m not in music.CARTOON) + "\n  how: " + ", ".join(f"{k} ({v})" for k, v in music.WORDS.items()))
    print('\n  For a cartoon, with an orchestra and ONE tune for the whole film (sounds/theme.json, or the kit\'s own). A hit may have a word: [PICTURE, "stop"]\n' + cartoon.__doc__.split("\n\n")[2])
    return 0


def write(file, text):
    from .sound import write as save
    kind, _, more = text.partition(" ")
    if kind == "room":
        n = 40 * RATE
        y = sum(np.take(v, np.arange(n), axis=0, mode="wrap") for v in rooms.room(more)) * db(18)
        said = "40 seconds, 18 dB louder than in the film"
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


BEGINS = "creak|open|scrape|up|slide|stir|eat|rustle|zip|page|doors|run|horn|whistle|wheel|brake|far|growl|wave|stretch|rise|pushed"       # with these words a sound begins on the picture, it has no blow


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
    lost = d.covered()
    if lost:
        print(f"{len(lost)} of {len(d.names)} noises are covered: nobody hears them. A rustle under a word may stay so. What must be heard: louder, some pictures away, or softer what covers it")
        print("\n".join(f'   shot {s}, picture {at}: {name}, under {by}. One hears it from "loud": {need} on' for s, at, name, _, by, need in lost))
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
    say("  its loudness is -20 LUFS, its peaks lie under -2 dB", abs(d.told["loudness"] + 20) < 1 and d.told["peak"] <= -2, sound.heard(d))
    d, _ = run({**good, "sounds": [dict(sound="gloop", at=12)]})
    say("a sound nobody knows", any("gloop" in t for *_, t in d.said))
    d, _ = run({**good, "sounds": [dict(sound="door", how="purple", at=12)]})
    say("a word the sound does not know", any("purple" in t for *_, t in d.said))
    (d, y1), (_, y2) = (run({**good, "music": [], "sounds": [dict(sound="step", how="wood", at=100)] * n}) for n in (2, 1))
    say("the same noise twice on the same picture is told, and heard once", len([t for *_, t in d.said if "twice" in t]) == 1 and np.array_equal(y1, y2), str(d.said))
    d, _ = run({**good, "music": [{"music": "warm", "at": 0, "for": 500}]})
    say("music that runs over the end of the film", any("over the end" in t for *_, t in d.said))
    d, _ = run({**good, "sounds": [{"sound": "engine", "at": 0, "for": 230, "loud": 12}]})
    say("a loud noise over speech", any("dB over the rest" in t for *_, t in d.said), str(d.told["over"]))
    soft = lambda loud, at=12: run({**good, "sounds": [dict(sound="cup", at=at, loud=loud), dict(sound="cup", at=170)]})[0].covered()
    lost = soft(.02)
    say("a noise that lies under the music is told, a second one that is loud enough is not", [q[1] for q in lost] == [12] and lost[0][4] == "the music", str(lost))
    say("  with the loudness that is named there one hears it", bool(lost) and not soft(lost[0][5]))
    lost = soft(.05, 50)
    say("  under a line it is the voice that covers it", [q[1] for q in lost] == [50] and lost[0][4] == "a voice", str(lost))
    d, _ = run({**good, "lines": [line(.02)], "music": [], "sounds": []})
    say("a recording that is much too quiet is brought to -20 LUFS", abs(d.told["loudness"] + 20) < 1, sound.heard(d))
    d, _ = run({**good, "lines": [], "music": [], "sounds": []})
    say("a film with only a quiet room in it stays quiet, and that is told", d.told["loudness"] < -30 and any("hardly anything" in t for *_, t in d.said), sound.heard(d))
    d, _ = run({**good, "lines": [line(0.)]})
    say("a recording that is silent", any("is silent" in t for *_, t in d.said))
    told = []
    for mid in ("nowhere", "kitchen"):                         # the close-up of a thing that lies in the kitchen
        side = {**good, "frames": 120, "music": []}
        d = sound.Desk(_Film([side, dict(frames=60, place=mid), side]))
        d.mix()
        told.append([(n, f) for n, f, t in d.said if "not even a room" in t])
    say("a shot without the tone of a room, in the middle of a scene, is a hole; with it there is none", len(told[0]) == 1 and told[0][0][0] == "02" and not told[1], str(told))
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


def orchestra_():
    """The players of orchestra.py, one note each: in tune, on time, brighter when louder. And the pieces of cartoon.py: written out without sound for many lengths, two of them with it."""
    from . import cartoon as C, orchestra as O
    out, off, late, dull = [], [], [], []
    for who, p in O.MIDDLE.items():
        ys = [np.asarray(O.sing(who, [O.N(.1, .95, p, k, "v")], 1.2), float) for k in (.35, .9)]
        f0 = float(O.hz(p))
        x = ys[0][int(.4 * RATE):int(.9 * RATE)] * np.hanning(int(.5 * RATE))
        n = 1 << 18
        z, hz = np.abs(np.fft.rfft(x, n)), np.fft.rfftfreq(n, 1 / RATE)
        at = [hz[a:b][z[a:b].argmax()] / h for h in (1, 2, 3) for a, b in [np.searchsorted(hz, (h * f0 * .97, h * f0 * 1.03))] if z[a:b].max() > .1 * z.max()]
        cents = 1200 * np.log2(np.median(at) / f0) if at else 99
        if abs(cents) > 14:
            off.append(f"{who} {cents:+.0f} cents")
        if not .085 < begin(ys[1], .1) < .15:
            late.append(f"{who} {1000 * (begin(ys[1], .1) - .1):+.0f} ms")
        high = [share(y, 2.6 * f0, 20000) for y in ys]
        if high[1] < high[0]:
            dull.append(who)
    out.append(("every player is in tune", not off, ", ".join(off)))
    out.append(("  begins with the beat", not late, ", ".join(late)))
    out.append(("  and is brighter when loud", not dull, ", ".join(dull)))
    odd = []
    for mute in (None, "plunger", "cup"):                      # a line whose notes all come after the end of the piece, or a line without notes
        for row in ([], [O.N(2., 2.5, O.MIDDLE["trumpet"], .5, "w")]):
            try:
                if np.abs(np.asarray(O.sing("trumpet", row, 1.2, mute=mute), float)).max(initial=0) > 1e-6:
                    odd.append(f"{mute}: not silent")
            except Exception as e:
                odd.append(f"{mute}: {type(e).__name__} {e}")
    out.append(("  a line without a note is silent, whatever is in the bell", not odd, "; ".join(odd)))
    bad, count = [], 0
    for mood in C.PIECES:
        for sec in (1.5, 2.9, 5., 8.4, 12.3, 20., 47.):
            for hits in ((), (sec * .31, sec * .44, sec * .83), ((sec * .4, "stop"), sec * .6)):
                count += 1
                try:
                    q = C.Order(mood, sec, hits, (), None, None, 0)
                    s = C.PIECES[mood](q)
                except Exception as e:                         # whatever happens in a piece is a fault of the piece
                    bad.append(f"{mood} {sec} {hits}: {type(e).__name__} {e}")
                    continue
                notes = [(who, n) for who, row in s.parts.items() for n in row]
                far = [f"{t:.2f}" for t, b in s.marks.items() if abs(s.at(b) - t) > .003] if hits else []
                if far:
                    bad.append(f"{mood} {sec}: the hits at {far} are missed")
                if any(n.on < -.001 or n.on > sec + 4 for _, n in notes) or len(notes) < 3:
                    bad.append(f"{mood} {sec}: a note lies outside the piece")
                if any(who in C.COMPASS and not C.COMPASS[who][0] <= n.p <= C.COMPASS[who][1] for who, n in notes):
                    bad.append(f"{mood} {sec}: a note that its instrument does not have")
                if abs(s.at(s.end) - sec) > .05:
                    bad.append(f"{mood} {sec}: it ends at {s.at(s.end):.2f}")
    out.append((f"{count} pieces for a cartoon written out: every hit on its picture, every note on its instrument", not bad, "; ".join(bad[:4])))
    y = music.compose("iris", 1.5)
    m = band(np.asarray(y, float).mean(1), 60, 0) ** 2
    rise = 10 * np.log10(m[int(1.505 * RATE):int(1.6 * RATE)].mean() / m[int(1.4 * RATE):int(1.495 * RATE)].mean())
    out.append(("  its last note lies on its end", rise > 2, f"{rise:.0f} dB louder than just before"))
    y = music.compose("shock", 3.5, [1.2], "stop")
    out.append(('  "leave": "stop" is silent after its end', np.abs(y[int(3.76 * RATE):]).max(initial=0) < 1e-3 and abs(begin(y[int(.9 * RATE):], .5) - .3) < .03, f"the stab comes at {begin(y[int(.9 * RATE):], .5) + .9:.3f} s, ordered at 1.200"))
    for what, name, hit in (("a hit with a word that a mood does not know", "stroll", "chase"), ("a mood of the cartoon in the middle of another", "warm", "stroll")):
        try:
            music.compose(name, 8, [(4, hit)])
            out.append((what, False, "is not refused"))
        except music.Unknown:
            out.append((what + " is refused", True, ""))
    return out


def megaphone_():
    """The ways of megaphone.py, tried on a voice made of a buzz, two throats and a hiss: the line stays as long and as loud, the chest goes, what carries the words stays."""
    from . import megaphone as M
    t = np.arange(int(2.4 * RATE)) / RATE
    f0 = 118 + 14 * np.sin(2.1 * t)
    buzz = sum(np.sin(2 * np.pi * h * np.cumsum(f0) / RATE) / h for h in range(1, 40))
    open_ = np.clip(np.sin(2 * np.pi * 1.9 * t - .6) * 3, 0, 1)                    # syllables
    voice = (.5 * band(buzz, 80, 900, 1) + band(buzz, 1000, 2600, 1)) * open_ + .02 * band(chance("voice").standard_normal(len(t)), 3000, 9000) * (1 - open_)
    voice = stereo(voice * db(-20 - lufs(energy(stereo(voice), len(voice)))))
    out, bad = [], []
    for how in M.WAYS:
        v = M.through(voice, how)
        more = lufs(energy(v, len(v))) - lufs(energy(voice, len(voice)))
        low, words = (10 * np.log10(share(v, *q) / share(voice, *q)) for q in ((80, 300), (900, 3200)))
        if len(v) != len(voice) or abs(more) > .6 or np.abs(v).max() > .9 or np.abs(np.nan_to_num(v, nan=9)).max() > 1:
            bad.append(f"{how}: {len(v) / RATE:.2f} s instead of {len(voice) / RATE:.2f}, {more:+.1f} dB")
        chest = dict(cone=(-13, -5), radio=(-8, -3), electric=(-19, -8), telephone=(-25, -12), wall=(-99, 99))[how]     # a person stays a person. This buzz has more chest than people have: 13 dB less of it are 8 dB less of a real voice
        if not chest[0] < low < chest[1] or (words > -8 if how == "wall" else words < -.5):
            bad.append(f"{how}: the chest (80 to 300 Hz) {low:+.0f} dB, allowed {chest[0]} to {chest[1]}; the words {words:+.0f} dB")
    out.append((f"a voice through {', '.join(M.WAYS)}: as long, as loud, less chest, the words stay (behind a wall they go)", not bad, "; ".join(bad)))
    out.append(("  the same line twice gives the same sound, and an echo makes it longer", np.array_equal(M.through(voice, "radio"), M.through(voice, "radio")) and len(M.through(voice, "cone", hall=.8)) > len(voice) + .7 * RATE, ""))
    out.append(("  a small room makes it longer by its tail, as loud as before", len(v := M.through(voice, "cone", room=.3)) == len(voice) + int(.3 * RATE) and abs(lufs(energy(v, len(v))) - lufs(energy(voice, len(voice)))) < .6, ""))
    out.append(("  half of it leaves half of the chest", share(M.through(voice, "cone"), 60, 250) < share(M.through(voice, "cone", .5), 60, 250) < share(voice, 60, 250), ""))
    try:
        M.through(voice, "bucket")
        out.append(("  a way that does not exist", False, "is not refused"))
    except ValueError:
        out.append(("  a way that does not exist is refused", True, ""))
    return out


def read_midi(raw):
    """A MIDI file, read back: {name of the track: [(second, second, half tone)]}. Only for the test, only what players.py writes."""
    tracks, at = [], 14
    while at < len(raw):
        n = int.from_bytes(raw[at + 4:at + 8], "big")
        tracks.append(raw[at + 8:at + 8 + n])
        at += 8 + n
    per, speeds, out = int.from_bytes(raw[12:14], "big"), [], {}
    for d in tracks:
        i, tick, name, on, notes = 0, 0, "", {}, []

        def number():
            nonlocal i
            v = 0
            while True:
                b, i = d[i], i + 1
                v = v * 128 + (b & 127)
                if b < 128:
                    return v
        while i < len(d):
            tick += number()
            kind = d[i]
            i += 1
            if kind == 255:
                what, i = d[i], i + 1
                n = number()
                said, i = d[i:i + n], i + n
                name = said.decode() if what == 3 else name
                if what == 81:
                    speeds.append((tick, int.from_bytes(said, "big") / 1e6))
            elif kind >> 4 == 12:
                i += 1
            else:
                if kind >> 4 == 9:
                    on[d[i]] = tick
                elif d[i] in on:
                    notes.append((on.pop(d[i]), tick, d[i]))
                i += 2
        out[name] = notes
    b, s = [0.], [0.]
    for (x, v), (y, _) in zip(speeds, speeds[1:] + [(speeds[-1][0] + 100 * per, 0)]):
        b, s = b + [y], s + [s[-1] + (y - x) / per * v]
    return {k: [(np.interp(a, b, s), np.interp(z, b, s), q) for a, z, q in v] for k, v in out.items()}


def players_():
    """players.py: the MIDI file says what the score says; a cue moves with its storyboard; a recording takes the place of a mood; and if this computer has a sound font, every player is in tune and on time."""
    import tempfile
    from . import cartoon as C, players as P
    out, bad = [], []
    with tempfile.TemporaryDirectory() as box:
        box = Path(box)
        for mood, sec, hits in (("stroll", 12., [6.1]), ("gallop", 9., [4., 6.2, 7.5])):
            s = P.score(mood, sec, hits)
            P.midi(s, box / "a.mid")
            back = read_midi((box / "a.mid").read_bytes())
            for who, row in s.parts.items():
                if who in ("kit", "small", "pulse"):
                    continue
                a, b = sorted((n.on, int(round(n.p))) for n in row), sorted((x, q) for x, _, q in back.get(who, ()))
                if len(a) != len(b) or any(abs(x - y) > .004 for (x, _), (y, _) in zip(a, b)) or sorted(q for _, q in a) != sorted(q for _, q in b):
                    bad.append(f"{mood}, {who}: {len(a)} notes, {len(b)} came back")
        out.append(("a score comes back out of its MIDI file, every note on its second, also when the speed changes", not bad, "; ".join(bad[:4])))

        def cue(first=100, stop=200, hits=(150,), door=125, many=(140, 160)):
            pass
        got = P.moved(cue, 300, 420, [340])
        out.append(("a cue moves with its row, and what the row does not name stays between its neighbours", got == dict(first=300, stop=420, hits=(340,), door=320, many=(332, 356)), str(got)))
        try:
            P.moved(cue, 300, 420, [340, 350])
            out.append(("  a hit too many", False, "is not refused"))
        except ValueError:
            out.append(("  a hit too many is refused", True, ""))
        s = C.Score(4., C.Clock([(0, 0.), (8, 4.)]))
        s.write("flute", 0, "C5:4 C5:4"), s.write("oboe", 0, "E4:4 C#5:4")
        out.append(("two notes that rub are told, a third is not", [q[1:5] for q in P.rubs(s)] == [(4., 1.84, "C5", "C#5")], str(P.rubs(s))))
        (box / "sounds" / "music").mkdir(parents=True)
        x = np.sin(2 * np.pi * 440 * np.arange(6 * RATE) / RATE)[:, None] * np.ones((1, 2))
        for name, k in (("ours", .2), ("ours-under", .02)):
            P.write(box / "sounds" / "music" / f"{name}.wav", x * k)
        (box / "sounds" / "music" / "ours.json").write_text('{"sec": 5.0, "hits": [2.0]}')
        y = music.compose("ours", 5., [2.], speech=[(2.5, 3.5)], home=box)
        part = lambda a, b: float(np.abs(y[int(a * RATE):int(b * RATE)]).max())
        out.append(("a recording of the film is played as it is, and without its tune under a voice", abs(part(1, 2) - .2) < .003 and abs(part(2.6, 3.4) - .02) < .003 and abs(part(4.2, 5) - .2) < .003, f"{part(1, 2):.3f}, {part(2.6, 3.4):.3f}, {part(4.2, 5):.3f}"))
        out.append(("  and it is told when the storyboard has moved away from it", music.misfit(box, "ours", 5., [2.]) is None and bool(music.misfit(box, "ours", 5.5, [2.])) and bool(music.misfit(box, "ours", 5., [2.2])) and music.misfit(box, "warm", 9.) is None, ""))
    try:
        P.lib()
        have = P.fonts()
        if not have:
            raise P.Missing("no sound font on this computer")
    except P.Missing as e:
        return out + [(f"the players themselves were not tried: {e}", True, "")]
    off, late, n = [], [], 1 << 18
    for who, b in P.BAND.items():
        p = P.MIDDLE[b["seat"]]
        s = C.Score(1.3, C.Clock([(0, 0.), (2, 1.3)]))
        s.parts[who] = [C.N(.1, .95, p, .6, "")]
        y = next(P.stems(s, 1.3))[1][0]
        z, hz, f0 = np.abs(np.fft.rfft(y[int(.3 * RATE):int(.8 * RATE)] * np.hanning(int(.5 * RATE)), n)), np.fft.rfftfreq(n, 1 / RATE), float(P.O.hz(p))
        at = [hz[a:b_][z[a:b_].argmax()] / h for h in (1, 2, 3) for a, b_ in [np.searchsorted(hz, (h * f0 * .96, h * f0 * 1.04))] if z[a:b_].max() > .1 * z.max()]
        cents = 1200 * np.log2(np.median(at) / f0) if at else 99
        if abs(cents) > 22 and who not in ("timpani", "xylophone"):         # these two have no plain overtones
            off.append(f"{who} {cents:+.0f} cents")
        if not .08 < begin(y, .1) < .19:
            late.append(f"{who} {1000 * (begin(y, .1) - .1):+.0f} ms")
    s = C.Score(1.5, C.Clock([(0, 0.), (2, 1.5)]))
    s.write("flute", 0, "f C6:2"), s.write("cellos", 0, "mf A2:2_")      # C6 is no overtone of A2
    s.tail, there = .3, []
    for s.under in (None, -7):
        y = P.perform(s)["under"]
        there.append(share(y, 1025, 1068) / share(y, 60, 400))
    out.append(("under a voice the tune is silent, or goes on softer if the score says so", there[1] > 8 * there[0], f"{there[0]:.4f}, {there[1]:.4f}"))
    out.append((f"{len(P.BAND)} players of {have[0].name} are in tune", not off, ", ".join(off)))
    out.append(("  and begin with the beat", not late, ", ".join(late)))
    return out


def test(*only):
    """Everything (eight minutes), or only what is named: noises by their names, rooms, planted, cartoon, megaphone, players."""
    parts = dict(planted=planted, cartoon=orchestra_, megaphone=megaphone_, players=players_)
    wrong = [q for q in only if q not in NOISES and q not in parts and q != "rooms"]
    if wrong:
        raise ValueError(f"there is nothing called {', '.join(wrong)} to test. There are the noises, rooms, {', '.join(parts)}")
    start, bad, count = time.time(), 0, 0
    names = [q for q in NOISES if not only or q in only]
    for name in names:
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
    if names:
        print(f"noises: {len(names)} names, {count} kinds, measured one by one")
    kinds = [("step", f"{on}, {who}", n) for on in ("wood", "tile", "carpet", "stone", "street", "wet") for who in ("man", "woman", "boots") for n in range(3)] + \
            [("door", how, n) for how in ("wood", "slam", "glass", "metal", "garden", "wood soft") for n in range(9)]
    if not only or {"step", "door"} & set(only):
        right = sum(step_or_door(soundkit.make(q, h, f"blind {n}")[0]) == q for q, h, n in kinds)
        print(f"steps against doors, told by measuring only: {right} of {len(kinds)} right")
        bad += right < .9 * len(kinds)
    for r in list(rooms.ROOMS)[:-1] if not only or "rooms" in only else ():
        for loop in rooms.room(r):
            j = np.abs(np.diff(np.r_[loop[-200:], loop[:200]].mean(1)))
            if j[199] > 6 * np.median(j) + 1e-5:
                bad += 1
                print(f"FAULT  room {r}: one hears the seam")
        y = sum(np.take(v, np.arange(24 * RATE), axis=0, mode="wrap") for v in rooms.room(r))
        k = lufs(energy(y, len(y)))
        if k > soundkit.VOICE - 18 or strong(y) > soundkit.VOICE - 12:
            bad += 1
            print(f"FAULT  room {r}: {k:.1f} LUFS, its loudest moment {strong(y):.1f}: too loud under a voice")
    if not only or "rooms" in only:
        print(f"rooms: {len(rooms.ROOMS) - 1}, seam and loudness measured")
    for what, ok, more in (q for k, part in parts.items() if not only or k in only for q in part()):
        bad += not ok
        print(("ok     " if ok else "FAULT  ") + what + (f"  [{more}]" if more and (not ok or "its loudness" in what) else ""))
    print(f"{'OK' if not bad else f'{bad} FAULTS'}, {time.time() - start:.0f} s. This measures. It does not know whether a sound is pleasant: a person must listen once")
    return int(bool(bad))


COMMANDS = {"list": listing, "sheet": sheet, "score": score, "look": look, "write": write, "tape": tape, "film": film, "test": test}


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
