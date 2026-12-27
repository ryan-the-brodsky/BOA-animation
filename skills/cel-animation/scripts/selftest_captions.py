#!/usr/bin/env python3
"""Tests captions.py on a small film with known words, and with planted faults: speech that nobody can read, two people at once, a wrong shot. One second, draws nothing."""
import contextlib, io, json, re, sys, tempfile, wave
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import captions as C
RESULT = []


def check(what, good, seen=""):
    RESULT.append(bool(good)); print(("ok     " if good else "FAILED ") + what + ("" if good else f"\n       {str(seen)[:900]}"))


def ask(*a):
    said = io.StringIO()
    with contextlib.redirect_stdout(said), contextlib.redirect_stderr(said):
        try: code = C.main([str(x) for x in a])
        except C.Wrong as e: code = 2; print("CANNOT RUN:", e)
        except SystemExit as e: code = e.code
    return code, said.getvalue()


def read(f):
    """[(from, to, [rows])] of an .srt or .vtt"""
    sec = lambda x: sum(float(v) * 60 ** i for i, v in enumerate(reversed(x.replace(",", ".").split(":"))))
    out = []
    for b in re.split(r"\n\n+", Path(f).read_text(encoding="utf-8").strip()):
        r = b.splitlines()
        if len(r) > 2 and "-->" in r[1]: a, z = r[1].split(" --> "); out.append((sec(a), sec(z), r[2:]))
    return out


def silence(f, seconds):
    f.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(f), "w") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000); w.writeframes(b"\0\0" * int(8000 * seconds))


def film(d, shots):
    d.mkdir(parents=True, exist_ok=True); (d / "film.json").write_text(json.dumps({"title": "t", "shots": shots})); return d


with tempfile.TemporaryDirectory() as t:
    t = Path(t); LONG = "I have 534 of them, and nobody has ever read them all. So I ask somebody who has never seen a single one of them, and that one says what is wrong at once."
    spoken = [w for w in LONG.replace("534", "five hundred thirty four").split()]; at, told = .5, []
    for w in spoken: told.append([w.strip(".,"), round(at, 3), round(at + .2, 3)]); at += .25 + .6 * w.endswith(".")
    d = film(t / "one", [{"shot": "1", "frames": 48, "says": []}, {"shot": "2", "frames": 360, "says": [{"who": "ann", "says": LONG, "file": "voice/a.wav", "at": 24}]},
                         {"shot": "3", "frames": 96, "says": [{"who": "ben", "says": "Where is the ferry? Gone.", "file": "voice/b.wav", "at": 12}]}, {"shot": "4", "frames": 72, "says": [{"who": "ben", "says": "Not again.", "at": 0}]}])
    silence(d / "sounds/voice/a.wav", at + .5); silence(d / "sounds/voice/b.wav", 2.); (d / "sounds/voice/words.json").write_text(json.dumps({"a": told}))
    (d / "sounds/voice/spare").mkdir(); (d / "sounds/voice/spare/words.json").write_text(json.dumps({"a": [["wrong", 9., 9.5]]}))
    c, s = ask(d, t / "one.srt"); Q = read(t / "one.srt"); text = " ".join(" ".join(r) for *_, r in Q)
    check("every word is there once, in its order, as it is written and not as it was spoken", c == 0 and text == f"{LONG} Where is the ferry? Gone. Not again.", (s, text))
    check("the first caption begins with the first word: two seconds of shot 1, one of shot 2, half a second into the recording", abs(Q[0][0] - 3.5) < .002, Q[0])
    check("none overlap, each stays at least a second, all inside the film", all(a[1] <= b[0] for a, b in zip(Q, Q[1:])) and all(z - a >= .99 for a, z, _ in Q) and Q[-1][1] <= 24, Q)
    check("at most two rows of 42 letters", all(len(r) <= 2 and max(map(len, r)) <= 42 for *_, r in Q), Q)
    check("it breaks behind the full stop, where the speaker breathes", any(" ".join(r).endswith("read them all.") for *_, r in Q), [r for *_, r in Q])
    ask(d, t / "one.csv"); W = [r.split(",", 2) for r in (t / "one.csv").read_text().splitlines()[1:]]; i = next(i for i, r in enumerate(W) if r[2] == "534")
    check("a number written in digits stands between its neighbours, although it was spoken in four words", int(W[i][0]) >= int(W[i - 1][1]) and int(W[i][1]) <= int(W[i + 1][0]) + 1 and 12 < int(W[i][1]) - int(W[i][0]) < 30, W[:5])
    ferry = next(int(r[0]) for r in W if r[2] == "Where"); again = next(r for r in W if r[2] == "again.")
    check("a line without measured words is spread over its recording, one without a recording over the usual time", ferry == 420 and int(again[1]) == 504 + round(10 / C.LETTERS * 24), W[-8:])
    c, s = ask(d, t / "three.srt", "--shots", 3, 4, "--names"); Q = read(t / "three.srt")
    check("a scene alone counts from its own first picture; the speaker's name comes once", c == 0 and abs(Q[0][0] - .5) < .002 and Q[0][2][0].startswith("BEN: Where") and sum("BEN" in " ".join(r) for *_, r in Q) == 1, (s, Q))
    ask(d, t / "one.vtt"); check("the form for web pages", (t / "one.vtt").read_text().startswith("WEBVTT\n\n1\n00:00:03.500 --> "), (t / "one.vtt").read_text()[:80])
    c, s = ask(d, t / "one.srt", "--shots", 7); check("a shot that does not exist is named, with those that do", c == 2 and "no shot 7" in s and "1, 2, 3, 4" in s, s)
    c, s = ask(d, t / "one.txt"); check("another ending is refused", c == 2 and ".srt" in s, s)
    d = film(t / "two", [{"shot": "1", "frames": 120, "says": [{"who": "ann", "says": "Nobody on this earth can read so many words in one single second of a film.", "file": "f.wav", "at": 0}]},
                         {"shot": "2", "frames": 120, "says": [{"who": "ann", "says": "Well, I thought that we could go there now.", "file": "g.wav", "at": 0}, {"who": "ben", "says": "No!", "at": 24}]}])
    silence(d / "sounds/f.wav", 1.); silence(d / "sounds/g.wav", 3.)
    c, s = ask(d, t / "two.srt"); Q = read(t / "two.srt")
    check("what nobody can read in time is named", c == 1 and "letters a second" in s and "Nobody on this" in s, s)
    check("two people at once are named, and the captions take turns", "ann and ben speak at once" in s and all(a[1] <= b[0] for a, b in zip(Q, Q[1:])), (s, Q))
    c, s = ask(film(t / "mute", [{"shot": "1", "frames": 24}]), t / "no.srt"); check("a film without a word is told", c == 2 and "nobody says anything" in s and not (t / "no.srt").exists(), s)
print("ALL GOOD" if all(RESULT) else f"{RESULT.count(False)} FAILED"); raise SystemExit(0 if all(RESULT) else 1)
