#!/usr/bin/env python3
"""The gates that hear, on a small film with planted faults: a line too soft, cut off, in a hall, whispered, without its first word, the voices of two people swapped, a landing without its sound, a step on the wrong picture,
music that hangs over the cut, a rattling file. And the questions for somebody who can hear: nothing leaves the computer without a yes. About a minute. Its voices are made by code; what real voices give stands in gates/voice.py."""
if __name__ == "__main__":
    import right_python; right_python.go()
import copy
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "gates")]
sys.dont_write_bytecode = True
import numpy as np

import _talk
import cards
import clearer
import ears
import heard
import line
import mix
import music_cues as music
import outside
import speaks
import voice
import words
from material import Material
from night import sound
from night.waves import RATE

bad = 0


def ok(what, yes, more=""):
    global bad
    bad += not yes
    print(f"  {'good' if yes else 'BAD '}  {what}" + (f"   {str(more)[:500]}" if not yes else ""), flush=True)


work = Path(tempfile.mkdtemp(prefix="ears-"))
home = work / "film"
shutil.copytree(HERE.parent / "assets" / "example-film", home, ignore=shutil.ignore_patterns("*.mp4", "strips"))
table = json.loads((home / "film.json").read_text())
SAYS = {"ann": ["Was that the last bus?", "Then I walk.", "I have been waiting since noon.", "Nobody told me about it."], "ben": ["The last bus was yesterday.", "You can sit down again.", "It is a long way home.", "I will wait here with you."]}
rows = []
for who, texts in SAYS.items():
    for i, text in enumerate(texts):
        rows.append(dict(who=who, says=text, file=f"{who}-{i}.wav"))


def film(change=None, sounds=None):
    """The example film with eight recorded lines, and what is planted in it. -> Material"""
    for q in rows:
        y = sound.mumble(q["says"], {"ann": 205, "ben": 120}[q["who"]]) * .5
        y = np.stack([y, y], 1)
        _talk.save(home / "sounds" / q["file"], sounds[q["file"]](y) if sounds and q["file"] in sounds else y)
    t = copy.deepcopy(table)
    for s, i in zip(t["shots"], (0, 4, 1, 5)):
        s["says"] = [dict(rows[i], at=48)]
    t["shots"][0]["says"] += [dict(q, at=0) for q in (rows[2], rows[3], rows[6], rows[7])]
    if change:
        change(t, {s["shot"]: s for s in t["shots"]})
    (home / "film.json").write_text(json.dumps(t))
    sound._loaded.clear()
    return Material(home)


def told(gate, per, m):
    return {k: r for k, r in gate.look(m, m.pieces(per)).items() if r.get("weight") or r.get("open")}


print("One line")
R = told(voice, "line", film())
ok("eight healthy lines: nothing is named", not R, R)
half = lambda y: np.clip(y, -.4 * np.abs(y).max(), .4 * np.abs(y).max())
for what, plant, word in (("a line 18 dB softer", lambda y: y * .126, "too quiet"), ("a line that is cut off at its peaks", half, "cut off"), ("a line in an empty hall", lambda y: _talk.hall(y), "empty hall"), ("a whisper in its place", _talk.whisper, "whispered"),
                          ("a line at double speed and a half", lambda y: y[np.arange(0, len(y), 2.6).astype(int)], "too fast"), ("a silent file", lambda y: y * 0, "of no use")):
    R = told(voice, "line", film(sounds={"ann-2.wav": plant}))
    ok(what, [k for k, r in R.items() if r["weight"] > 1] == ["101-ann-2"] and word in R["101-ann-2"]["say"], R)
raw = ears.load(home / "sounds" / "ann-0.wav").copy()
raw[100] = np.nan
ok("a number that is no number", "no numbers" in ears.measure(raw)["broken"])
swap = lambda t, s: [q.update(file=q["file"].replace("ann", "x").replace("ben", "ann").replace("x", "ben")) for q in [q for x in t["shots"] for q in x["says"]] if q["file"][4] in "01"]
R = told(voice, "line", film(swap))
ok("two voices swapped: the man speaks like a woman, or the woman like a man", any("woman or a child" in r["say"] or "that is a man" in r["say"] for r in R.values()), R)

print("The words")
ok("the same words, written in another way, are the same", not any(any(words.compare(a, b)) for a, b in (("I've gotta go - 3 miles!", "I've got to go, three miles."), ("The shock wave.", "The shockwave"), ("Aaargh! Stop.", "Stop"), ("[laughs] Yes.", "Yes."))))
ok("the first word is missing", words.compare("Close the window before the rain comes", "the window before the rain comes")[0] == ["close"])
m = film()
ears.wrote = lambda command, files: {f: {"ann-0.wav": "that the last bus?", "ann-1.wav": "Then I talk."}.get(Path(f).name, next(q["says"] for q in rows if q["file"] == Path(f).name)) for f in files}
ears.listener = lambda about: ["played"]
R = told(words, "line", m)
ok("a cut first word is a fault, one other word something to look at", {k: r["weight"] for k, r in R.items()} == {"101-ann-1": 2, "103-ann-1": 1}, R)
ears.listener = lambda about: None
R = told(words, "line", m)
ok("nobody can write down speech: the gate stays open and says why", len(R) == 8 and all("nobody has compared" in r["open"] for r in R.values()), R)

print("The mix")
quiet = lambda t, s: (s["101"].update(says=s["101"]["says"][:1]), s["102"].update(sounds=[dict(sound="cloth", how="sleeve", at=12)]), s["103"].update(sounds=[dict(sound="cloth", how="coat", at=134)]))
R = told(heard, "heard", film(quiet))
ok("a film without a fault", not any(r["weight"] > 1 for r in R.values()), R)
R = told(heard, "heard", film(lambda t, s: (quiet(t, s), t.update(rooms={k: "none" for k in t["rooms"]}, beds=[]))))
ok("dead pauses", any("dead silence" in r["say"] and r["weight"] == 2 for r in R.values()), R)
R = told(heard, "heard", film(lambda t, s: (quiet(t, s), s["102"]["says"][0].update(loud=.05))))
ok("words that drown", R.get("102", {}).get("weight") == 2, R)
import gzip
from night import takes
f = home / "takes" / "ann-stands-up.json.gz"
was, t = f.read_bytes(), json.loads(gzip.open(f).read())
t["lands"] = {"ann": [60]}
with gzip.open(f, "wb") as h:
    h.write(json.dumps(t).encode())
forget = lambda: [c.cache_clear() if hasattr(c, "cache_clear") else c.clear() for n, c in vars(takes).items() if hasattr(c, "cache_clear") or isinstance(c, dict) and n[:1] == "_" and n[:2] != "__"]
forget()
R = told(heard, "heard", film(quiet))
ok("a landing that nobody hears", R.get("104", {}).get("weight") == 2 and "a step of ann" in R["104"]["say"], R)
R = told(heard, "heard", film(lambda t, s: (quiet(t, s), s["104"]["sounds"].append(dict(sound="step", at=58)))))
R1 = told(heard, "heard", film(lambda t, s: (quiet(t, s), s["104"]["sounds"].append(dict(sound="step", at=48)))))
ok("a landing with its sound is good, a sound ten pictures beside it is not", "104" in R and "104" not in {k for k, r in R1.items() if r["weight"] > 1}, (R, R1))
f.write_bytes(was)
forget()
R = told(heard, "heard", film(lambda t, s: (quiet(t, s), s["102"]["sounds"].append(dict(sound="chair", at=90)))))
ok("a chair that nobody moves is asked about", "one hears chair" in R.get("102", {}).get("say", ""), R)

print("Music")
piece = lambda at, long, **k: lambda t, s: (quiet(t, s), s["102"].update(music=[dict(music="sad", at=at, **{"for": long}, **k)]))
R = told(music, "sound", film(piece(0, 144 + 144 + 184)))
ok("from a cut to the end of the film: good", not R, R)
R = told(music, "sound", film(piece(27, 144 + 144)))
ok("it comes in where nothing happens", any("comes in on picture 27" in r["say"] for r in R.values()), R)
m = film(piece(0, 160))
m.shots()
for s in m._shots[2:]:
    s["scene"] = "two"
R = told(music, "sound", m)
ok("it hangs over into the next scene", any(r["weight"] == 2 and "after the scene is over" in r["say"] for r in R.values()), R)

print("The finished file")
y = np.concatenate([_talk.level(ears.load(home / "sounds" / q["file"]), -20) for q in rows]).astype("f4")
y = np.resize(y, (sum(s["frames"] for s in table["shots"]) * RATE // 24, 2))      # as long as the film: a shorter file is not taken for its print


def finished(v):
    (home / "out").mkdir(exist_ok=True)
    sound.write(work / "s.wav", v)
    subprocess.run([sound.tool("ffmpeg"), "-v", "error", "-y", "-f", "lavfi", "-i", f"color=gray:s=64x36:r=24:d={len(y) / RATE:.3f}", "-i", str(work / "s.wav"), "-c:a", "pcm_s16le", "-f", "mov", str(home / "out" / "f.mp4")], check=True)
    return told(mix, "mix", film()).get("film", {"say": "", "weight": 0})


ok("a healthy file", finished(y)["weight"] == 0, finished(y))
for what, v, word in (("too loud and cut off", np.clip(y * 12, -1, 1), "peak"), ("one ear only", y * np.array([1, .1]), "one ear"), ("left against right", y * np.array([1, -1]), "opposite"), ("the sound ends early", y[:len(y) // 2], "the picture lasts")):
    r = finished(v)
    ok(what, r["weight"] > 1 and word in r["say"], r)

print("Somebody who can hear")
for f in (home / "out").glob("*.mp4"):
    f.unlink()
m = film()
about = json.loads((home / "about.json").read_text())
sent, deaf = [], [0]


def listener_(c, page, files, folder, out, seconds):
    """Plays the listener: hears the signal in front of every sound, but in its first `deaf` answers it got only a transcript."""
    import re
    sent.append((c["name"], page.read_text(), [Path(f).name for f in files]))
    hears = deaf[0] <= 0
    deaf[0] -= 1
    return json.dumps({i: [(outside.signal(f[:-4])[0] if hears else "nothing") + ": a voice", "A"] for i, f in re.findall(r"^- (\S+): (\S+\.mp4)", page.read_text(), re.M)}), ""


outside.cr.call = listener_
cards.make(home, ["only=speaks"])
code = cards.run(home, [])
ok("nothing is sent without a yes, and a page for a person is written", code == 1 and not sent and (home / "out/line/ask/listen.html").exists() and "ears" not in about)
P = {n: [c["id"] for c in q] for n, q in cards.ears(home)}
text = "".join(f.read_text() for f in (home / "out/line/ask/ears").glob("*.md"))
ok("nobody tells the listener who speaks", not __import__("re").search(r"\b(ann|ben|should|right)\b", text), text[-500:])
b = json.loads((home / "boards" / "1-stop.json").read_text())
b["lines"] = [{"who": "ben", "first": 216, "stop": 264, "text": "You can sit down again.", "file": "ben-1.wav", "wants": "comfort"}]
(home / "boards" / "1-stop.json").write_text(json.dumps(b))
m = Material(home)
import stands_where
import wants
C = wants.cards(m, m.pieces("line"), work)
ok("what a voice wants is asked where the storyboard says it", len(C) == 1 and C[0]["choices"]["want"][0] == "comforts somebody" and len(C[0]["choices"]["want"]) == 5, C)
C = {c["key"]: c for c in stands_where.cards(m, m.pieces("line"), work)}
y = ears.load(C["103-ann-1"]["file"])
ok("where somebody stands: the street at night is outdoors, and one hears it round the line", all(c["choices"]["where"][0].startswith("outdoors") for c in C.values()) and -60 < sound.lufs(ears.energy(y[:RATE // 2], RATE // 2)) < -28, C)
ok("no name in the name of a file", not any(w in Path(c["file"]).name for c in C.values() for w in ("ann", "ben", "stand")))
by, form = {c["id"]: c for c in json.loads((home / "out/line/ask/book.json").read_text())["speaks"].values()}, cards.forms()["speaks"]
true = lambda i: next(chr(65 + n) for n, a in enumerate(cards.answers_of(form, by[i], form["ask"][0])) if a[1] == 0)      # a person who is right for every second sound, and hears a child in the others
(work / "a.json").write_text(json.dumps({n: {i: ["", true(i) if k % 2 else next(chr(65 + m) for m, a in enumerate(cards.answers_of(form, by[i], form["ask"][0])) if a[0].startswith("a boy"))] for k, i in enumerate(q)} for n, q in P.items()}))
cards.listened(home, work / "a.json")
R = cards.judge(home, quiet=True)["speaks"]
ok("the answers of a person are taken and judged", len(R) == 8 and any(r["ok"] for r in R.values()) and any(r["ok"] is None or r["weight"] for r in R.values()), R)
crit = json.loads((HERE.parent / "assets/templates/critics.json").read_text())
for c in crit["critics"]:
    c["on"] = c["name"] == "gemini"
(home / "critics.json").write_text(json.dumps(crit))
(home / "about.json").write_text(json.dumps({**about, "ears": {"who": "gemini", "yes": "the client, on Monday"}}))
(home / "sounds" / "takes").mkdir()
shutil.copy(home / "sounds" / "ann-0.wav", home / "sounds" / "takes" / "ann-0.b.wav")
cards.make(home, ["only=clearer"])
cards.run(home, [])
ok("with a yes it goes to the one who is named, with its sounds", bool(sent) and all(q[0] == "gemini" for q in sent) and all(str(f).endswith(".mp4") for q in sent for f in q[2]), sent)       # as clips: of a .wav a model may read only a transcript
ok("the signal is told to the listener, and it is taken out of what he heard", "whistle, knocking, hum or hiss" in sent[-1][1] and all(v["sees"] == "a voice" for c in json.loads((home / "out/line/ask/book.json").read_text())["clearer"].values() for v in c["seen"]), sent[-1][1][:600])
B = json.loads((home / "out/line/ask/book.json").read_text())["clearer"]
for c in B.values():                                           # one who always takes the first
    A = [a[0] for a in cards.answers_of(cards.forms()["clearer"], c, cards.forms()["clearer"]["ask"][0])]
    c["pages"], c["asked"], c["seen"], c["twin way"] = [], False, [{"by": x, "sees": "", "said": [chr(65 + A.index("the first"))]} for x in "ab"], 0
(home / "out/line/ask/book.json").write_text(json.dumps({"clearer": B}))
R = cards.judge(home, quiet=True)["clearer"]
ok("somebody who always says \"the first\" has said nothing", len(R) == 2 and not any(r["weight"] for r in R.values()), R)
for c in B.values():                                           # one who always takes the other take
    A = [a[0] for a in cards.answers_of(cards.forms()["clearer"], c, cards.forms()["clearer"]["ask"][0])]
    c["seen"] = [{"by": x, "sees": "", "said": [chr(65 + A.index(clearer.NAMES[1 - c["right"]["which"]]))]} for x in "ab"]
(home / "out/line/ask/book.json").write_text(json.dumps({"clearer": B}))
R = cards.judge(home, quiet=True)["clearer"]
ok("the other take in both orders: a fault, and it says which take", len(R) == 2 and all(r["weight"] == 2 and "ann-0.b" in r["say"] for r in R.values()), R)

# in a whole round another gate has loaded the stage before: then "stage" is a file, and the question who speaks broke a round of thirteen minutes
import subprocess
r = subprocess.run([sys.executable, "-B", "-c", "import sys; sys.path[:0] = sys.argv[1:3]; import stage, ears; print(sorted(ears.person(sys.argv[3], 'ann')))", str(HERE), str(HERE / "stage"), str(home)], capture_output=True, text=True)
ok("who speaks is known also after somebody has loaded the stage", r.returncode == 0 and "sex" in r.stdout, r.stderr[-300:] + r.stdout)

shutil.rmtree(work)
print("ALL GOOD" if not bad else f"{bad} BAD")
sys.exit(bool(bad))
