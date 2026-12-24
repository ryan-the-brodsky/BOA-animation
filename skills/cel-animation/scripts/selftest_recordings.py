#!/usr/bin/env python3
"""Proves recordings.py on a speaker made of hum, hiss and bursts: here the true time of every sound is known. Nobody's voice is in it. About half a minute.
  selftest_recordings.py [FOLDER]     FOLDER keeps the material, to look at the pictures"""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import contextlib
import hashlib
import io
import json
import os
import re
import sys
import tempfile
import time
import wave
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfilt

import recordings as V

R, rng, bad = V.RATE, np.random.default_rng(5), []
FORM = dict(a=(730, 1090, 2440), e=(530, 1840, 2480), i=(390, 1990, 2550), o=(570, 840, 2410), u=(440, 1020, 2240), m=(250, 900, 2100))


def ok(what, yes, more=""):
    print(("ok    " if yes else "FAULT ") + what + (f"   ({more})" if more or not yes else ""))
    bad.extend([] if yes else [what])


# ------------------------------------------------------------ the speaker
def hum(sec, hz, letter, loud):
    """A vowel, or an m: all overtones, loud where the mouth would let them through."""
    n = int(sec * R)
    turn = np.cumsum(hz * (1 + .05 * np.sin(np.linspace(0, 3, n)))) / R
    y = sum((sum(np.exp(-((k * hz - f) / 160) ** 2) * 10 ** (-g / 20) for f, g in zip(FORM[letter], (0, 7, 14))) + .04 / k) * np.sin(2 * np.pi * k * turn) for k in range(1, int(4500 / hz)))
    return y * loud * (.35 if letter == "m" else 1)


def air(sec, lo, hi, loud):
    return sosfilt(butter(4, [lo, hi], "band", fs=R, output="sos"), rng.normal(size=int(sec * R) + 2000))[2000:] * loud


def speak(text, hz=160., loud=.12, whisper=False, late_t=False, hard=False):
    """-> sound, [[word, true start, true end]]. A comma is a pause of 0.2 seconds, a full stop one of 0.4."""
    out, words, at = [], [], 0
    for word in text.split():
        parts, first = [], True
        for m in re.finditer(r"sh|ch|th|[sfzx]|[ptkbdgqc]|[mnlrwyhvj]|[aeiou]+", V.plain(word)):
            q = m.group()
            if q[0] in "aeiou":
                y = air(.15, 600, 3000, loud * 1.5) if whisper else hum(.13, hz, q[0], loud)
            elif q in ("sh", "ch", "s", "f", "z", "x") or q == "th" and V.plain(word) not in V.SOFT_TH:
                y = air(.11, 3800, 9500, loud * .8)
            elif q in "ptkbdgqc":
                y = np.r_[np.zeros(0 if first else int(.045 * R)), air(.014, 1200, 7000, loud * 1.6)]
            else:
                y = air(.06, 500, 2500, loud * .5) if whisper else hum(.06, hz, "m", loud)
            parts.append(V.soft(y, .003, .003))
            first = False
        if late_t and word.endswith("."):                      # the last t opens after a gap
            parts += [np.zeros(int(.08 * R)), air(.02, 1500, 8000, loud * .9)]
        y = np.concatenate(parts)
        if hard and not words:                                 # one hard peak in the first burst, louder than any vowel
            y[int(.004 * R):int(.007 * R)] += loud * 14 * np.hanning(int(.007 * R) - int(.004 * R))
        words.append([word, at / R, (at + len(y)) / R])
        gap = np.zeros(int(R * (.4 if word[-1] in ".!?" else .2 if word[-1] == "," else 0)))
        out += [y, gap]
        at += len(y) + len(gap)
    return np.concatenate(out), words


def heard_as(words):
    """How a transcription times words: late after a pause, and late when a word begins with a hiss, because it waits for the vowel."""
    out = []
    for i, (w, a, b) in enumerate(words):
        late = .11 if re.match(r"s|f|ch", V.plain(w)) or V.plain(w).startswith("th") and V.plain(w) not in V.SOFT_TH else .07 if not i or words[i - 1][0][-1] in ".,!?" else rng.uniform(-.01, .01)
        out.append([w, round(a + late, 3), round(max(a + late + .03, b - .02), 3)])
    return out


def record(folder, name, *pieces, times=True, room=-62.):
    """Pieces (text, options), or a number of silent seconds, or "breath", one after the other in a room that hums. -> [[word, true start, true end]]"""
    sound, truth, at = [np.zeros(R // 2)], [], .5
    for p in pieces:
        if isinstance(p, (int, float)):
            y, w = np.zeros(int(p * R)), []
        elif p == "breath":
            y, w = np.r_[V.soft(air(.3, 500, 2500, .006), .08, .08), np.zeros(int(.07 * R))], []
        else:
            y, w = speak(p[0], **p[1])
        truth += [[q, a + at, b + at] for q, a, b in w]
        sound.append(y)
        at += len(y) / R
    y = np.concatenate([*sound, np.zeros(R // 2)])
    y[R // 5:] += rng.normal(size=len(y) - R // 5) * 10 ** (room / 20)      # the first fifth of a second is digital silence, as a program leaves it
    V.write(folder / f"{name}.wav", y)
    if times:
        (folder / f"{name}.json").write_text(json.dumps(times(truth) if callable(times) else heard_as(truth)), encoding="utf-8")
    return truth


def run(*args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = V.main([str(a) for a in args])
    return code, out.getvalue()


def finished(f, take):
    """A finished line, its form, and the second of its take at which the file begins: there the two waves lie over each other."""
    with wave.open(str(f)) as w:
        form = w.getframerate(), w.getnchannels(), w.getsampwidth()
    x, y = V.sound(take).astype(float), V.sound(f).astype(float)
    n = len(x) + len(y)
    c = np.fft.irfft(np.fft.rfft(x, n) * np.conj(np.fft.rfft(y, n)), n)
    k = int(np.argmax(c))
    return y, form, (k - n if k > len(x) else k) / R


def main(home):
    raw, voice = home / "raw", home / "voice"
    raw.mkdir(parents=True, exist_ok=True)
    print("the pieces")
    x = rng.normal(size=R * 130) * np.repeat(rng.uniform(.01, .3, 130), R)
    k = np.arange(0, len(x) - 960, 240)
    plain = 10 * np.log10(np.lib.stride_tricks.sliding_window_view(x, 960)[k][::97].astype(float).__pow__(2).mean(1) + 1e-12)
    ok("loudness read in pieces is the same as in one", np.abs(V.level(x)[:len(k)][::97] - plain).max() < 1e-6)
    y = np.concatenate([V.soft(hum(.5, hz, "a", .1), .01, .01) for hz in (110, 160, 230, 320)] * 12)                 # 24 seconds, over the border of the pieces
    t, f = V.pitch(y)
    want = np.repeat([110, 160, 230, 320] * 12, 50)[:len(f)]
    mid = (np.arange(len(want)) % 50 > 8) & (np.arange(len(want)) % 50 < 42)
    ok("the pitch of 110 to 320 Hz is found, no octave too high or low", (np.abs(12 * np.log2(np.maximum(f[:len(want)][mid], 1) / want[mid])) < 1).mean() > .98)
    api = {"audio": "x", "alignment": {"characters": list("[soft] So, go."), "character_start_times_seconds": [i / 10 for i in range(14)], "character_end_times_seconds": [i / 10 + .1 for i in range(14)]}}
    ok("word times out of a voice program's answer, directions in brackets left out", [[w, round(a, 3), round(b, 3)] for w, a, b in V.word_list(api)] == [["So,", .7, 1.], ["go.", 1.1, 1.4]], V.word_list(api))
    ok("word times out of a transcription's answer", V.word_list({"text": "a b", "words": [{"text": "[laughs", "start": 0, "end": .1}, {"text": "out]", "start": .1, "end": .2}, {"text": "Hi", "type": "word", "start": .2, "end": .4}, {"text": " ", "type": "spacing", "start": .4, "end": .5}]}) == [["Hi", .2, .4]])
    got, told = V.compare("I want to see him in nineteen forty-one.", [["I", 0, .1], ["wanna", .1, .4], ["see", .4, .6], ["in", .6, .7], ["in", .7, .8], ["1941.", .8, 1.6]])
    ok("a transcript beside the text: what was heard as something else. \"Wanna\" is no difference", told == ['"him" was heard as "in"', '"nineteen forty-one." was heard as "1941."'], told)
    ok("and a misheard word still gets its time", got[4][1:] == [.6, .7] and got[5][1:] == [.7, .8] and got[6][1] == .8 and got[7][2] == 1.6 and .1 < got[2][1] < got[2][2] == .4, got)
    _, told = V.compare("We found a very small mistake here.", [["We", 0, .1], ["sound", .1, .4], ["a", .4, .5], ["a", .5, .6], ["very", .6, .8], ["mistake", .8, 1.2], ["here.", 1.2, 1.4], ["Right?", 1.5, 1.7]])
    ok("a wrong word, a doubled one, a lost one and one too many are told", told == ['"found" was heard as "sound"', '"a" was heard, but is not in the text', '"small" was not heard', '"Right?" was heard, but is not in the text'], told)

    print("the takes")
    calm, sharp = dict(hz=160.), dict(hz=231., loud=.2)
    T = {}
    T["monday"] = record(raw, "monday", ("Well, look at that thing.", calm), .3, "breath", ("So, they made another one.", calm), .8, ("Some people simply never left.", dict(calm, late_t=True)), .8,
                         ("Some people simply never left.", dict(hz=150., late_t=True)), .5, times=lambda w: {"words": [dict(text=q[0], start=q[1], end=q[2]) for q in [["[relaxed]", 0, .1], *heard_as(w)]]})
    T["cross"] = record(raw, "cross", ("So, they made another one.", sharp), .5)
    T["easy-1"], T["easy-2"] = record(raw, "easy-1", ("Go on, do it again.", dict(hz=157.)), times=False), record(raw, "easy-2", ("Go on, do it again.", dict(hz=163.)), times=False)
    T["cross-1"] = record(raw, "cross-1", ("Go on, do it again.", sharp), times=False)
    T["tuesday"] = record(raw, "tuesday", ("Pat found a very small mistake.", dict(calm, hard=True)), .6, ("So, yeah, here we are.", calm), .6, ("So, yeah.", calm), .6, ("Come on, move it.", calm), .4)
    T["s2-03-a"] = record(raw, "s2-03-a", ("Nobody is looking, or are they.", dict(whisper=True)), times=False)
    before = {f.name: hashlib.md5(f.read_bytes()).hexdigest() for f in raw.iterdir()}
    sheet = {"raw": "raw", "out": "voice", "like": ["easy-1", "easy-2"], "not like": ["cross-1"], "lines": [
        {"id": "s1-01", "scene": 1, "text": "So, they made another one."}, {"id": "s1-02", "scene": 1, "text": "Some people simply never left.", "take": "monday#2", "after": 1.2},
        {"id": "s2-01", "scene": 2, "text": "Pat found a very small mistake.", "take": "tuesday"}, {"id": "s2-02", "scene": 2, "text": "So, yeah.", "take": "tuesday"},
        {"id": "s2-03", "scene": 2, "text": "Nobody is looking, or are they.", "take": "s2-03-a", "loud": -19}, {"id": "s2-04", "scene": 2, "text": "C'mon, move it.", "take": "tuesday"},
        {"id": "s2-05", "scene": 2, "text": "So, yeah, here we are.", "take": "tuesday"}]}
    S = home / "ann.json"
    save = lambda: S.write_text(json.dumps(sheet, indent=1), encoding="utf-8")
    save()
    code, text = run("measure", S)
    row = lambda name: next((q for q in text.splitlines() if q[5:].startswith(name + " ")), "")
    ok("the ruler comes from the takes the client judged", "pitch 15" in text and "231 Hz was not" in text or "pitch 16" in text and "Hz was not" in text, text.splitlines()[0])
    ok("the calm take is proposed, not the sharp one, and it asks for a decision", row("monday").startswith("  ?") and not row("cross").startswith("  ?") and code == 1, row("cross").strip())
    ok("a line that is said twice in one recording has two rows", bool(row("monday#2")))

    print("cutting")
    sheet["lines"][0]["take"] = "cross"
    save()
    code, text = run("cut", S)
    ok("the chosen take stays, though the ruler prefers another", "cross " in next(q for q in text.splitlines() if q.startswith("s1-01")))
    sheet["lines"][0]["take"] = "monday"
    save()
    (voice / "words.json").write_text(json.dumps({"bob-1": [["Hi.", .06, .3]], **json.loads((voice / "words.json").read_text())}), encoding="utf-8")
    code, text = run("cut", S)
    words = json.loads((voice / "words.json").read_text())
    ok("the lines of another voice in the same words.json stay", words.get("bob-1") == [["Hi.", .06, .3]] and len(words) == 8)
    of = {"s1-01": "monday", "s1-02": "monday", "s2-03": "s2-03-a"}
    come = T["tuesday"][13:17]
    true = dict([("s1-01", T["monday"][5:10]), ("s1-02", T["monday"][15:20]), ("s2-01", T["tuesday"][:6]), ("s2-05", T["tuesday"][6:11]), ("s2-02", T["tuesday"][11:13]), ("s2-04", [["C'mon,", come[0][1], come[1][2]], *come[2:]]), ("s2-03", T["s2-03-a"])])
    ends, forms, loud, high, start = [], [], [], [], {}
    for q in sheet["lines"]:
        y, form, a = finished(voice / f"{q['id']}.wav", raw / f"{of.get(q['id'], 'tuesday')}.wav")
        w = true[q["id"]]
        start[q["id"]] = a
        ends.append((q["id"], round(w[0][1] - a, 3), round(a + len(y) / R - w[-1][2], 3)))
        forms.append(form)
        loud.append(round(V.loudness(y) - q.get("loud", -16), 1))
        high.append(round(V.peak(y), 1))
    ok("48,000 a second, one channel, 16 bit", set(forms) == {(48000, 1, 2)}, set(forms))
    ok("60 ms before the first sound and 120 after the last; no breath, no run-up, the late t is there", all(abs(a - .06) < .025 and abs(b - .12) < .03 for _, a, b in ends), ends)
    ok("all lines equally loud, the whisper 3 dB less. One hard peak: that line stays softer, and it says so", max(abs(q) for q in loud[:2] + loud[3:]) <= .3 and loud[2] < -1 and "s2-01: " in text and "one peak is very high" in text, loud)
    ok("no peak over -1.7 dB, also between two samples", max(high) <= -1.7, high)
    e = V.level(V.sound(voice / "s2-01.wav"), 960, 240)
    vowel = [float(e[int((q[1] - start["s2-01"] + x) * 200)]) for q, x in ((true["s2-01"][0], .06), (true["s2-01"][2], .05))]      # the a of "Pat", behind the peak, and the a that stands alone
    ok("one hard peak does not hold down the vowel after it", abs(vowel[0] - vowel[1]) < 3, [round(q, 1) for q in vowel])
    sheet["lines"][2]["press"] = int(re.search(r's2-01: .*"press": (\d+)', text).group(1))
    save()
    run("cut", S, "s2-01")
    ok("with the \"press\" that it names, the line is as loud as the others", abs(V.loudness(V.sound(voice / "s2-01.wav").astype(float)) + 16) < 1 and V.peak(V.sound(voice / "s2-01.wav").astype(float)) <= -1.7)
    ok("a line that the transcript has as \"Come on\" is found, and it says so", "s2-04: the take does not have it word for word" in text)
    ok("a take without word times is cut too, and it says that its times are guessed", "s2-03: no word times" in text)
    look = sorted(voice.glob("look-*.png"))
    ok("there are pictures to look at", len(look) == 1 and look[0].stat().st_size > 20000)

    def off(ids):
        """How far the given and the finished times are from the truth, where a word begins after a pause or with a hiss. -> ms, ms, the worst word"""
        rows = [(abs(old[1] - p), abs(a + start[i] - p), i, w) for i in ids for (w, a, _), (_, p, _), old in zip(words[i], true[i], heard_as(true[i]))]
        worst = max(rows, key=lambda q: q[1])
        return max(q[0] for q in rows) * 1000, worst[1] * 1000, np.mean([q[1] < .02 for q in rows]), f"given: up to {max(q[0] for q in rows) * 1000:.0f} ms wrong, now {worst[1] * 1000:.0f} ({worst[2]} {worst[3]})"
    given, worst, good, say = off(["s1-01", "s1-02", "s2-01", "s2-02", "s2-05", "s2-04"])
    ok("words begin where their sound begins, also after a pause and with an s", worst < 45 and good > .8, say)

    print("the reel and the transcript")
    code, _ = run("reel", S, home / "reel")
    told = json.loads((home / "reel" / "reel.json").read_text())
    first = {k: V.sound(home / "reel" / q["file"]).astype(float) for k, q in told.items()}
    hit = []
    for name, q in told.items():
        for line in q["lines"]:                                # the line really lies where the list says
            a, b = V.level(V.sound(voice / f"{line['id']}.wav")), V.level(first[name][int(line["at"] * R):int(line["to"] * R)])
            n = min(len(a), len(b))
            hit.append(np.abs(a[:n] - b[:n])[a[:n] > -40].mean())
    ok("every line lies in the reel where the list says", code == 0 and len(hit) == 7 and max(hit) < 1, round(max(hit), 2))
    stamp = {k: (home / "reel" / q["file"]).stat().st_mtime_ns for k, q in told.items()}
    time.sleep(.05)
    run("reel", S, home / "reel")
    ok("the same reel once more: the files stay as they are", stamp == {k: (home / "reel" / q["file"]).stat().st_mtime_ns for k, q in told.items()})
    for name, q in told.items():
        lines = []
        for line in q["lines"]:
            w = heard_as([[t, a - start[line["id"]] + line["at"], b - start[line["id"]] + line["at"]] for t, a, b in true[line["id"]]])
            if line["id"] == "s2-01":
                w[1][0] = "sound"                              # "found" was misheard
            if line["id"] == "s2-03":
                del w[2]                                       # "looking," was not heard
            lines += w
        (home / "reel" / f"{name}.json").write_text(json.dumps({"words": [dict(text=t, start=a, end=b, type="word") for t, a, b in lines]}), encoding="utf-8")
    code, text = run("heard", S, home / "reel")
    say = [q.strip() for q in text.splitlines() if q.startswith("  ")]
    ok("it tells what is different, and only that", say == ['s2-01: "found" was heard as "sound"', 's2-03: "looking," was not heard'], say)
    words = json.loads((voice / "words.json").read_text())
    given, worst, good, say = off(["s1-01", "s1-02", "s2-01", "s2-02", "s2-05", "s2-04"])
    ok("the times of the transcript are put on the wave", worst < 45 and good > .8, say)
    a = json.dumps(words)
    run("cut", S)
    ok("cutting again keeps them", json.dumps(json.loads((voice / "words.json").read_text())) == a)
    at = round(words["s1-01"][4][1] + .02, 3)                  # "one." a little later
    sheet["lines"][1]["take"], sheet["lines"][0]["times"] = "monday", {"another": [None, at - .01], "one.": [at, None]}
    save()
    run("cut", S, "s1-01", "s1-02")
    words = json.loads((voice / "words.json").read_text())
    ok("a time set by hand wins", words["s1-01"][3][2] == round(at - .01, 3) and words["s1-01"][4][1] == at, words["s1-01"][3:])
    code, text = run("heard", S, home / "reel")
    ok("a line that was cut anew after the reel is told, not timed wrong", code == 1 and "s1-02 was cut again" in text)
    run("reel", S, home / "reel")
    old = time.time() - 60
    os.utime(home / "reel" / "scene-1.json", (old, old))
    code, text = run("heard", S, home / "reel")
    ok("a transcript older than its reel is not used", "changed since its transcript was made" in text)
    ok("the recordings are untouched", before == {f.name: hashlib.md5(f.read_bytes()).hexdigest() for f in raw.iterdir()})

    print("what it refuses")
    for what, change, want in (("a take that does not exist", lambda d: d["lines"][0].update(take="friday"), "no take friday"), ("a line that is not in its take", lambda d: d["lines"][0].update(take="tuesday"), "but in cross, monday"),
                               ("a word that ends before it begins", lambda d: d["lines"][0].update(times={"one.": [2., 1.]}), "but it begins at"),
                               ("a line that nobody has said", lambda d: d["lines"][0].update(take=None, text="Completely different words."), "no take has these words"), ("two lines with one id", lambda d: d["lines"][1].update(id="s1-01"), "id of its own"),
                               ("finished lines in the folder of the takes", lambda d: d.update(out="raw"), "same folder")):
        d = json.loads(S.read_text())
        change(d)
        (home / "wrong.json").write_text(json.dumps(d), encoding="utf-8")
        code, text = run("cut", home / "wrong.json", *(["s1-01"] if "two" not in what else []))
        ok(what, code == 2 and text.startswith("CANNOT RUN") and want in text, text.strip().splitlines()[-1][:110])
    ok("a line that is not on the sheet, and no sheet at all", run("cut", S, "s9-99")[0] == 2 and run("cut", home / "nothing.json")[0] == 2)
    ok("without anything it explains itself", run()[0] == 0 and "SHEET is a JSON file" in run()[1])
    print(f"\n{len(bad)} faults" if bad else "\nOK: recordings.py does what it says.")
    return 1 if bad else 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        raise SystemExit(main(Path(sys.argv[1])))
    with tempfile.TemporaryDirectory() as d:
        code = main(Path(d))
    raise SystemExit(code)
