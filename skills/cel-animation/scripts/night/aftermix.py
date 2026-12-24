#!/usr/bin/env python3
"""After the mix: what can still be done with the finished sound of a film, without mixing all of it again. The mix is a WAV as soundkit.py film writes it (48 kHz, stereo, 16 bit).

    aftermix.py words FILM MIX.wav [NEW.wav] [leave=1200-1380 ...]
        how far every single word stands over music, noises and rooms. With NEW.wav the cure too: under words that are spoken softly the rest goes down, by 3 to 10 dB.
        The voices stay as they are, and so does everything outside those places. leave= names pictures of the film in which the noises may win, a chase for example
    aftermix.py scene FILM MIX.wav FIRST STOP NEW.wav
        only these pictures of the film are mixed again and set into the finished mix, everything else stays the same, sample for sample. Take whole scenes, from a cut to a cut
    aftermix.py changed FILM TABLE.json
        has anything that sounds changed since the mix? TABLE.json is the film.json of which the mix was made: keep a copy of it beside every mix
    aftermix.py drawings FILM [SHOT ...]
        every noise beside the drawing on which it falls, out of the charts. A step or a blow belongs on a contact
    aftermix.py test

First scene, then words, and words always out of the mix that has no dips yet. A film of five minutes needs about 200 MB for words, a scene as much as its music.
All of it measures, nothing of it hears: a person has to listen to the places that are named."""
if __name__ == "__main__":                                     # the Python that has the packages
    import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import right_python; sys.path.pop(0); right_python.go()
import json
import sys
import wave
from pathlib import Path

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path[0] = str(Path(__file__).resolve().parents[1])
    from night import aftermix
    sys.exit(aftermix.main(sys.argv[1:]))

import numpy as np

from . import sound
from .drawing import Wrong
from .waves import F, HOP, RATE, db, energy

STEPS = RATE // HOP                                            # steps in a second: everything is measured every 10 ms
FEW = 6.                                                       # dB: a word that stands less than this over the rest is told
WANT, LESS, MOST = 8., 5., 10.                                 # a soft word shall stand so far over the rest; one that has LESS already is left alone; the rest never goes down by more than MOST
NEAR, BACK = 1.2, 25.                                          # between two soft words that are closer than this (seconds) the rest stays down; afterwards it comes back by so many dB in a second
BLOW = 6.                                                      # dB: a noise that rises so far over what sounded before it hides the step when the rest comes back at once
BODY = "step hit mallet stamp clap pat fall".split()           # the noises that a body makes: they need a drawing of the contact
MET = "contact over extreme start".split()                      # drawings on which something may sound: it touches, it gives way, it is at its farthest, it is there already
SOUNDS = "shot place frames sounds music says".split()         # what can be heard of a shot


# -------------------------------------------------------------------- the finished mix
def opened(file, n):
    """The mix as an open file, if it belongs to this film."""
    try:
        w = wave.open(str(file))
    except (OSError, EOFError, wave.Error) as e:
        raise Wrong(f"{file} cannot be read as a WAV: {e}")
    if (w.getframerate(), w.getnchannels(), w.getsampwidth()) != (RATE, 2, 2):
        raise Wrong(f"{file} must have {RATE} Hz, two sides and 16 bit, as soundkit.py film writes it")
    if w.getnframes() != n:
        raise Wrong(f"{file} lasts {w.getnframes() / RATE:.2f} s, the film {n / RATE:.2f} s: this is not the mix of this film")
    return w


def read(w, i, j):
    w.setpos(i)
    return np.frombuffer(w.readframes(j - i), "<i2").reshape(-1, 2).astype(F) / 32767


def whole_numbers(y):
    return (np.clip(y, -1, 1) * 32767).astype("<i2").tobytes()


def another(new, old):
    if Path(new).resolve() == Path(old).resolve():
        raise Wrong("give the new mix another name: the old one is the way back")
    Path(new).parent.mkdir(parents=True, exist_ok=True)


def voices(film):
    """A desk with nothing on it but the voices, each one where it stands in the mix, and as loud beside the others."""
    class Voices(sound.Desk):
        places = noises = music = lambda self: None
    return Voices(film)


def raised(desk, w):
    """How much louder the voices are in the finished mix than on the desk. It is read off where a voice stands nearly alone and the limiter rests."""
    k, step = [], RATE // 5
    for a, b, *_ in desk.says:
        for i in range(a, min(b, desk.n) - step, step):
            v, z = desk.part("voice", i, i + step), read(w, i, i + step)
            e = float((v * v).sum())
            if e > 2 and np.abs(z).max() < .5:
                g = float((v * z).sum()) / e
                k.append((float(np.square(z - g * v).sum() / (np.square(z).sum() + 1e-9)), g))
    k = sorted(k)[:max(12, len(k) // 6)]
    if len(k) < 5 or k[len(k) // 2][0] > .25:
        raise Wrong("the voices of the film are not found in this mix: other takes, another place, or hardly any voices. Mix it again, then come back")
    return float(np.median([g for _, g in k]))


# -------------------------------------------------------------------- words
def spoken(film):
    """Every word with its time in the film: [(shot, picture, word, first, last)], times in steps. And how many lines nobody has measured."""
    out, without = [], 0
    for s in film.shots:
        for q in s.lines:
            told = q.get("words") or sound.words_of(film, q)
            without += not told
            for word, a, b in told or ():
                x, y = ((q["start"] + v) * STEPS / film.fps for v in (a, b))
                out.append((s, int(q["start"] - s.start + a), word, x, y))
    return out, without


def over(word, voice, rest):
    """How many dB a word stands over everything else."""
    i = int(word[3])
    j = max(i + 4, int(word[4]))
    return float(10 * np.log10((voice[i:j].mean() + 1e-12) / (rest[i:j].mean() + 1e-12))) if len(rest[i:j]) else 99.


def dips(film, words, voice, rest, leave=()):
    """The curve that takes the rest down under soft words, and what lies in its valleys: (strength for every step, [soft word], [(shot, noise, dB, whether it kept its strength)])."""
    n, cut, soft = len(rest), np.zeros(len(rest)), []
    for w in words:
        q, at = over(w, voice, rest), w[3] / STEPS * film.fps
        if q < LESS and not any(a <= at < b for a, b in leave):
            soft.append(w)
            i, j = max(0, int(w[3]) - 10), int(w[4]) + 8
            cut[i:j] = np.minimum(cut[i:j], -min(MOST, WANT - q))
    for a, b in zip(soft, soft[1:]):                           # up and down again between two words: that would pump
        i, j = int(a[4]) + 8, int(b[3]) - 10
        if i < j and b[3] - a[4] < NEAR * STEPS:
            cut[i:j] = np.minimum(cut[i:j], max(cut[i - 1], cut[min(j, n - 1)]))
    low = np.lib.stride_tricks.sliding_window_view(np.pad(cut, 6), 13).min(1).copy()
    for i in range(1, n):
        low[i] = min(low[i], low[i - 1] + BACK / STEPS)
    w = np.hanning(33)[1:-1]
    g = 10 ** (np.convolve(low, w / w.sum(), "same") / 20)
    lie = []
    for s in film.shots:
        for q in s.sounds:
            t = int((s.start + q.get("at", 0)) * STEPS / film.fps)
            if not 12 <= t < n - 8 or g[t:t + 8].min() > db(-2):
                continue
            said, coming = [w[4] for w in soft if w[3] < t], [w[3] for w in soft if w[3] >= t]
            up = 10 * np.log10((rest[t:t + 8].max() + 1e-12) / (np.median(rest[t - 12:t - 1]) + 1e-12))
            free = bool(said) and t >= said[-1] - 3 and (not coming or coming[0] - t > NEAR * STEPS) and up > BLOW
            lie.append((s, q, float(20 * np.log10(g[t:t + 8].min())), free))
            if free:                                           # the word is over and then something falls: it falls with all its strength, and hides that the rest is back at once
                e = t + int(np.argmax(np.append(g[t:], 1.) > .9995))
                g[t - 1], g[t:e] = (g[t - 2] + 1) / 2, 1.
    g[g > .9995] = 1.
    return g, soft, lie


def valleys(g):
    on = np.flatnonzero(np.diff(np.concatenate([[0], (g < 1).astype("i1"), [0]])))
    return list(zip(on[::2], on[1::2]))


def lowered(desk, w, up, g, new):
    """The new mix: what is not a voice is taken down by the curve, everything else is copied. Gives back how much of a voice was left in what went down (a share)."""
    n, at, left = desk.n, 0, 0.
    with wave.open(str(new), "wb") as o:
        o.setnchannels(2), o.setsampwidth(2), o.setframerate(RATE)

        def copy(to):
            nonlocal at
            while at < to:
                w.setpos(at)
                m = min(to - at, 10 * RATE)
                o.writeframes(w.readframes(m))
                at += m
        for a, b in valleys(g):
            i, j = a * HOP, min(n, b * HOP)
            copy(i)
            z, v = read(w, i, j), desk.part("voice", i, j) * F(up)
            u, e = z - v, float((v * v).sum())
            if e > .05:
                left = max(left, abs(float((u * v).sum()) / e))
            k = np.interp(np.arange(i, j), np.arange(len(g)) * HOP + HOP / 2, g).astype(F)[:, None]
            o.writeframes(whole_numbers(v + u * k))
            at = j
        copy(n)
    return left


def words(home, file, new=None, leave=(), film=None):
    film = film or _film(home)
    desk = voices(film)
    with opened(file, desk.n) as w:
        up = raised(desk, w)
        voice = energy(lambda i, j: desk.part("voice", i, j) * F(up), desk.n)
        around = lambda w: energy(lambda i, j: read(w, i, j) - desk.part("voice", i, j) * F(up), desk.n)
        rest = around(w)
        said, without = spoken(film)
        if without:
            print(f"LOOK  {without} lines have no words with times beside them: scripts/voice.py cut writes them. They are not in this list")
        if not said:
            raise Wrong("there is no line with the times of its words")
        before = [over(q, voice, rest) for q in said]
        count = lambda v: f"{sum(q < FEW for q in v)} of {len(v)} words stand less than {FEW:.0f} dB over the rest, {sum(q < 0 for q in v)} of them lie under it"
        name = lambda q: f'shot {q[0].name}, picture {q[1]}: "{q[2]}"'
        print(f"{file}: {count(before)}")
        if not new:
            print("\n".join(f"   {name(q)} {b:+.1f} dB" for q, b in zip(said, before) if b < FEW))
            return int(any(b < 3 for b in before))
        another(new, file)
        g, soft, lie = dips(film, said, voice, rest, leave)
        left = lowered(desk, w, up, g, new)
    with opened(new, desk.n) as w:                             # measured once more, in the new file
        after = [over(q, voice, r) for r in (around(w),) for q in said]
    deep, places = -20 * np.log10(max(g.min(), 1e-3)), valleys(g)
    print(f"{new}: {count(after)}")
    print("\n".join(f"   {name(q)} {b:+.1f} -> {a:+.1f} dB" for q, b, a in zip(said, before, after) if b < FEW))
    print(f"The rest goes down under {len(soft)} soft words, in {len(places)} places, {100 * (g < 1).mean():.1f} % of the film, by {deep:.0f} dB at most. The voices are not touched ({100 * left:.1f} % of one went down with the rest at most)")
    for text, kept in ("noises that go down with it", False), ("blows after a word, with all their strength", True):
        rows = [f"shot {s.name}, picture {q.get('at', 0)}: {q['sound']} {q.get('how', '')}".strip() + ("" if kept else f" {d:.0f} dB") for s, q, d, k in lie if k == kept]
        if rows:
            print(f"   {text}: " + "; ".join(rows))
    long = sorted(places, key=lambda q: float(np.log(g[q[0]:q[1]]).sum()))[:4]
    print("Nobody has listened to it. Listen there first: " + ", ".join(f"{a / STEPS:.0f} to {b / STEPS:.0f} s" for a, b in sorted(long)))
    return 0


# -------------------------------------------------------------------- one scene again
def scene(home, file, first, stop, new, film=None):
    film = film or _film(home)
    first, stop = int(first), int(stop)
    if not 0 <= first < stop <= film.n:
        raise Wrong(f"the film has the pictures 0 to {film.n}, there is no piece from {first} to {stop}")
    another(new, file)
    lo, hi = max(0, first - 2 * film.fps), min(film.n, stop + 2 * film.fps)        # voices press the music down over a cut, and tails ring over it
    while lo and int(round(lo * RATE / film.fps)) % HOP:       # the same steps of 10 ms as in the mix of the whole film
        lo -= 1
    d = sound.Desk(film, lo, hi)
    x, y, i, j = d.at(lo), d.at(hi), d.at(first), d.at(stop)
    g, z = d.gains(x, y), np.zeros((j - i, 2), F)
    steps = np.arange(len(g["music"])) * HOP + HOP / 2
    for a in range(i, j, 10 * RATE):
        b = min(j, a + 10 * RATE)
        z[a - i:b - i] = d.part("voice", a, b)
        for k in g:
            z[a - i:b - i] += d.part(k, a, b) * np.interp(np.arange(a - x, b - x), steps, g[k]).astype(F)[:, None]
    with opened(file, d.n) as w:
        old, same, h = read(w, i, j), [], RATE // 2
        for p in range(0, len(z) - h + 1, h):                  # how much the whole film was raised: read off the half seconds in which nothing has changed
            a, b = z[p:p + h], old[p:p + h]
            k = float((a * b).sum() / ((a * a).sum() + 1e-12))
            if np.square(b - k * a).sum() < 1e-4 * np.square(b).sum() and np.abs(b).max() < .45:
                same.append(k)
        if len(same) < 4:
            raise Wrong("hardly anything in these pictures is as it was in the mix, so it cannot be seen how loud they must be. Take a longer piece, or mix the whole film")
        up = float(np.median(same))
        z *= F(up)
        held = sound.limit(z)
        with wave.open(str(new), "wb") as o:
            o.setnchannels(2), o.setsampwidth(2), o.setframerate(RATE)
            for a, b in (0, i), (j, d.n):
                for p in range(a, b, 10 * RATE):
                    w.setpos(p)
                    o.writeframes(w.readframes(min(b, p + 10 * RATE) - p))
                if a == 0:
                    for p in range(0, j - i, 10 * RATE):
                        o.writeframes(whole_numbers(z[p:p + 10 * RATE]))
    e = min(RATE // 5, j - i)
    jump = max(np.abs(z[:e] - old[:e]).max() if i else 0., np.abs(z[-e:] - old[-e:]).max() if j < d.n else 0.)
    other = [p for p in range(0, len(z) - h + 1, h) if np.square(z[p:p + h] - old[p:p + h]).sum() > 1e-4 * np.square(old[p:p + h]).sum() + 1e-7]
    at = lambda p: f"{(i + p) / RATE:.1f}"
    print(f"{new}: the pictures {first} to {stop} are new, everything else is the same, sample for sample. Raised by {20 * np.log10(up):+.2f} dB as the whole film, read off {len(same)} half seconds; the limiter takes {abs(held):.1f} dB at most")
    print(f"   what sounds different: {', '.join(at(p) for p in other[:20]) + ' s' + (f' and {len(other) - 20} more' if other[20:] else '') if other else 'nothing'} (half seconds from there)")
    d.told, d.mixed = dict(raised=20 * np.log10(up)), (g, x, y)
    d.over(g, x), d.holes(g, x)
    here = {s.name for s in film.shots if s.start < stop and s.end > first}
    said = [f"shot {s}, picture {f}: {t}" for s, f, t in d.said if s in here]
    said += [f"shot {s}, picture {f}: nobody hears {q}, it lies under {by}. From \"loud\": {need} on one does" for s, f, q, _, by, need in d.covered() if s in here]
    said += [f"one hears the join: the samples beside it differ by {100 * jump:.1f} % of full strength. Begin and end at a cut where nothing has changed"] if jump > .01 else []
    print("\n".join("LOOK  " + t for t in said) or "OK")
    return int(bool(said))


# -------------------------------------------------------------------- the mix and the storyboards
def changed(home, table):
    """The rows that can be heard, in the table of the mix and in the table of now."""
    home, table = Path(home), Path(table)
    old, new = (json.loads(f.read_text(encoding="utf-8")) for f in (table, home / "film.json"))
    out = [f"{k}: {old.get(k)} -> {new.get(k)}" for k in ("fps", "rooms", "beds", "voices", "loudness") if old.get(k) != new.get(k)]
    a, b = ({s["shot"]: s for s in t["shots"]} for t in (old, new))
    if list(a) != list(b):
        out.append(f"shots: gone {[k for k in a if k not in b]}, new {[k for k in b if k not in a]}")
    for name in (k for k in a if k in b):
        for k in SOUNDS:
            x, y = a[name].get(k), b[name].get(k)
            if x != y:
                x, y = ([q for q in x or () if q not in (y or ())], [q for q in y or () if q not in (x or ())]) if isinstance(x or y, list) else (x, y)
                out.append(f"shot {name}, {k}: {json.dumps(x, ensure_ascii=False)[:300]} -> {json.dumps(y, ensure_ascii=False)[:300]}")
    made = table.stat().st_mtime
    out += [f"saved after the mix: {f.relative_to(home)}" for f in sorted((home / "sounds").rglob("*")) if f.is_file() and f.stat().st_mtime > made and "__pycache__" not in f.parts and not f.name.startswith(".")]
    print("\n".join("LOOK  " + t for t in out) or f"OK: nothing that sounds has changed since the mix, {len(b)} shots, {sum(s['frames'] for s in new['shots'])} pictures. Were the storyboards changed after film.json was written? Then board.py film first")
    return int(bool(out))


def contacts(home, shot):
    """The drawings of everybody in a shot that mean something: [(picture, kind, name, who)]. A step of a walk is a contact, and so is a foot that lands in the take."""
    from . import takes
    out = []
    for p in shot.get("people", ()):
        file = Path(home) / "charts" / f"{p.get('take')}.json"
        if not file.is_file():
            continue
        c, a, z, zero = json.loads(file.read_text(encoding="utf-8")), p.get("enters", 0), p.get("leaves", shot["frames"]), p.get("from", 0)
        rows = [(q["at"], q["is"], q.get("name", "")) for q in c.get("drawings", ()) if q.get("is") not in (None, "between")]
        rows += [(q[1], "contact", f"{q[0]} foot") for q in (c["walk"].get("steps") or () if isinstance(c.get("walk"), dict) else ())]
        if takes.file_of(home, p["take"]).exists():
            rows += [(at, "contact", "a foot lands") for at in takes.take(home, p["take"]).get("lands", {}).get(p.get("who"), ()) if not any(k == "contact" and abs(x - at) <= 1 for x, k, _ in rows)]
        out += [(zero + at, kind, name, p.get("who", "")) for at, kind, name in rows if a <= zero + at < z]
    return sorted(out)


def drawings(home, *only):
    home, bad, n = Path(home), 0, 0
    for s in json.loads((home / "film.json").read_text(encoding="utf-8"))["shots"]:
        if only and s["shot"] not in only:
            continue
        keys = contacts(home, s)
        for q in sorted(s.get("sounds", ()), key=lambda q: q["at"]) if keys else ():
            at, n = q["at"], n + 1
            on = sorted((k for k in keys if abs(k[0] - at) <= 1 and k[1] in MET), key=lambda k: MET.index(k[1]))[:2]
            near = on or [k for k in keys if k[0] <= at][-1:] or keys[:1]
            body = "for" not in q and str(q["sound"]).lower() in BODY and "far" not in q.get("how", "")
            bad += body and not on
            print(f"{'LOOK ' if body and not on else '     '} shot {s['shot']}, picture {at:4}: {(q['sound'] + ' ' + q.get('how', '')).strip():26} " + "; ".join(f"{who} {p:g} {kind}: {name[:60]}" for p, kind, name, who in near))
    print(f"{n} noises beside drawings. " + (f"{bad} times a body makes a noise and nobody has a drawing for it within one picture: look there. It may be right, off the picture or on a screen" if bad else "Every step and every blow falls on a drawing that is made for it"))
    return int(bool(bad))


# -------------------------------------------------------------------- planted faults
def test():
    """Faults that are put in on purpose. Each must be found or mended, and nothing else may change."""
    import contextlib
    import io
    import tempfile
    import time

    from .soundtest import _Film, speech
    t0, bad = time.time(), 0

    def say(what, ok, more=""):
        nonlocal bad
        bad += not ok
        print(("ok     " if ok else "FAULT  ") + what + (f"  [{more}]" if more and not ok else ""))

    def quiet(f, *a, **k):
        with contextlib.redirect_stdout(io.StringIO()) as o:
            r = f(*a, **k)
        return r, o.getvalue()
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        (t / "sounds/voice").mkdir(parents=True)
        parts = (1.2, 1.), (.1, 0.), (.4, .16), (1.4, 0.), (.4, .16), (.5, 0.), (.4, .16), (.6, 0.), (1., 1.)      # seconds, strength: a sentence whose ends are spoken softly
        line = np.concatenate([speech(sec, max(k, 1e-6), i) for i, (sec, k) in enumerate(parts)]).astype(F)
        edge = np.cumsum([0] + [p[0] for p in parts])
        names = {0: "loud", 2: "way", 4: "done", 6: "there", 8: "end"}
        (t / "sounds/voice/words.json").write_text(json.dumps({"a": [[w, round(float(edge[i]), 3), round(float(edge[i + 1]), 3)] for i, w in names.items()]}))
        p = lambda i: int(round(24 + float(edge[i]) * 24))     # the picture on which a part begins
        rows = [dict(sound="hit", how="wood hard", at=p(3)), dict(sound="cup", at=p(6) + 3), dict(sound="hit", how="wood", at=230)]

        def film(sounds=rows, file="voice/a.wav"):
            shot = dict(frames=264, place="kitchen", lines=[dict(who="ann", says="", at=24, file=file, sound=line, recorded=True)], sounds=sounds, music=[{"music": "chase", "at": 0, "for": 264, "loud": 2.5}])
            f = _Film([shot, dict(frames=120, place="street", sounds=[dict(sound="step", how="wood", at=60)])])
            f.home = str(t)
            return f

        def mixed(f, name):
            sound.write(t / name, sound.mix(f))
            return t / name
        f = film()
        mix = mixed(f, "mix.wav")
        desk, n = voices(f), f.n * RATE // 24
        r, told = quiet(words, t, mix, film=f)
        weak = [w for w in names.values() if f'"{w}"' in told]
        say("soft words under loud music are told, loud ones are not", r == 1 and weak == ["way", "done", "there"], told)
        r, told = quiet(words, t, mix, t / "new.wav", film=f)
        with opened(mix, n) as a, opened(t / "new.wav", n) as b:
            up = raised(desk, a)
            v = desk.part("voice", 0, n) * F(up)
            x, y = read(a, 0, n), read(b, 0, n)
        far = lambda z, i: float(10 * np.log10(np.square(v[k(i):k(i + 1)]).sum() / np.square((z - v)[k(i):k(i + 1)]).sum()))
        k = lambda i: int((1 + float(edge[i])) * RATE)
        say("the cure: they stand higher, by 3 to 10 dB", all(3 < far(y, i) - far(x, i) < MOST + .5 for i in (2, 4, 6)), " ".join(f"{far(x, i):.1f} {far(y, i):.1f}" for i in (2, 4, 6)))
        some = slice(k(2), k(3))
        u = float((v[some] * y[some]).sum() / (v[some] * v[some]).sum() / ((v[some] * x[some]).sum() / (v[some] * v[some]).sum()))
        say("  the voice is as loud as before", abs(20 * np.log10(u)) < .5, f"{20 * np.log10(u):.2f} dB")
        same = np.array_equal(x[:k(1) - RATE // 2], y[:k(1) - RATE // 2]) and np.array_equal(x[k(8) + RATE // 2:], y[k(8) + RATE // 2:])
        say("  outside those places every sample is the same", same)
        fall = lambda z, q, sec=.08: float(10 * np.log10(np.square((z - v)[int(q / 24 * RATE):int((q / 24 + sec) * RATE)]).mean()))
        say("  a blow right after a soft word keeps all its strength, and that is told", abs(fall(y, p(3)) - fall(x, p(3))) < .3 and "all their strength" in told and "hit wood hard" in told.split("all their strength")[1], f"{fall(y, p(3)) - fall(x, p(3)):.1f} dB")
        say("  a noise under a soft word goes down with the rest, and that is told", fall(y, p(6) + 3) - fall(x, p(6) + 3) < -3 and "cup" in told, f"{fall(y, p(6) + 3) - fall(x, p(6) + 3):.1f} dB")
        mid = lambda z: float(10 * np.log10(np.square((z - v)[k(5) + RATE // 5:k(6) - RATE // 5]).mean()))
        say("  between two soft words that are close together it stays down", mid(y) - mid(x) < -3, f"{mid(y) - mid(x):.1f} dB")
        quiet(words, t, mix, t / "left.wav", leave=[(0, f.n)], film=f)
        say("where the noises may win nothing changes", (t / "left.wav").read_bytes() == mix.read_bytes())
        for what, go in (("a mix of another length is refused", lambda: words(t, mix, film=_Film([dict(frames=100)]))), ("nobody writes over the old mix", lambda: words(t, mix, mix, film=f)),
                         ("a mix with other voices is refused", lambda: words(t, mixed(_Film([dict(frames=f.n, place="kitchen", music=[{"music": "warm", "at": 0, "for": 300}])]), "other.wav"), film=f))):
            try:
                quiet(go)
                say(what, False)
            except Wrong as e:
                say(what, True, str(e))
        g = film([*rows[:2], dict(sound="hit", how="metal", at=215), rows[2]])                   # one noise more, in the first shot
        r, told = quiet(scene, t, mix, 0, 264, t / "patched.wav", film=g)
        with opened(mixed(g, "whole.wav"), n) as a, opened(t / "patched.wav", n) as b, opened(mix, n) as c:
            z, y, x = read(a, 0, n), read(b, 0, n), read(c, 0, n)
        cut = 264 * RATE // 24
        say("one scene again: behind it every sample is the same", np.array_equal(x[cut:], y[cut:]))
        off = 10 * np.log10(np.square(y[:cut] * F(np.sqrt(np.square(z[:cut]).sum() / np.square(y[:cut]).sum())) - z[:cut]).sum() / np.square(z[:cut]).sum())
        say("  it sounds as if the whole film had been mixed again", off < -30 and not np.array_equal(x[:cut], y[:cut]), f"{off:.0f} dB apart")
        table = dict(fps=24, shots=[dict(shot="01", place="kitchen", frames=100, sounds=[dict(sound="step", at=12), dict(sound="hit", at=40)], people=[dict(who="ann", take="ann-walks", **{"from": 2})])])
        (t / "film.json").write_text(json.dumps(table)), (t / "mix.json").write_text(json.dumps(table)), (t / "charts").mkdir()
        (t / "charts/ann-walks.json").write_text(json.dumps(dict(who="ann", drawings=[{"at": 0, "is": "start"}, {"at": 10, "is": "contact", "name": "the left foot"}, {"at": 12, "is": "over"}, {"at": 30, "is": "extreme"}])))
        import os
        os.utime(t / "mix.json", (time.time() + 9, time.time() + 9))
        r = quiet(changed, t, t / "mix.json")[0]
        r2, told = quiet(drawings, t)
        say("a blow without a drawing of the contact is told, a step on its contact is not", r2 == 1 and "LOOK  shot 01, picture   40" in told and "LOOK  shot 01, picture   12" not in told, told)
        table["shots"][0]["sounds"][1]["at"] = 41
        (t / "film.json").write_text(json.dumps(table))
        say("a noise that was moved after the mix is told, an unchanged film is not", r == 0 and quiet(changed, t, t / "mix.json")[0] == 1)
    print(f"{'OK' if not bad else f'{bad} FAULTS'}, {time.time() - t0:.0f} s")
    return int(bool(bad))


# -------------------------------------------------------------------- the commands
def _film(home):
    from .film import Film
    return Film(home)


def main(a):
    kinds = dict(words=(2, 3), scene=(5, 5), changed=(2, 2), drawings=(1, 99), test=(0, 0))
    if not a or a[0] in ("-h", "--help", "help"):
        print(__doc__)
        return 0
    name, rest = a[0], [q for q in a[1:] if not q.startswith("leave=")]
    if name not in kinds or not kinds[name][0] <= len(rest) <= kinds[name][1] or len(rest) < len(a) - 1 and name != "words":
        print(f"CANNOT RUN: aftermix.py {' '.join(a)}. The commands:\n\n{__doc__}")
        return 2
    try:
        more = {}
        if name == "words":
            more["leave"] = [tuple(int(v) for v in q[6:].split("-")) for q in a if q.startswith("leave=")]
        return globals()[name](*rest, **more)
    except (Wrong, OSError, ValueError) as e:
        print(f"CANNOT RUN: {e}")
        return 2
