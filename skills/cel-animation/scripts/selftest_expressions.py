#!/usr/bin/env python3
"""Proves expressions.py on a small film of its own: that marks find their word, that a new face keeps nothing of the old one, that a board changes nowhere else, that a wrong row stops everything, and that lips beside the words are found. Four seconds, draws nothing.

    python3 scripts/selftest_expressions.py"""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import contextlib, io, json, sys, tempfile, types, wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import numpy as np
import board, expressions as F

BOARD = """{"scene": "Yard",   "fps": 24,
 "setups": {"A": {"place": "yard", "people": [{"who": "ann", "take": "ann-waits", "stands": [900, 1500]}, {"who": "ben", "take": "ben-sweeps"}]},
            "B": {"place": "yard", "people": []}},
 "lines": [{"who": "ann", "first": 40, "stop": 90, "file": "voice/line-1.wav", "text": "I know you can. You can."},
           {"who": "ben", "first": 160, "stop": 200, "file": "voice/line-2-phone.wav", "text": "Well."}],
 "shots": [
  {"first": 0, "stop": 150, "setup": "A", "people": [{"who": "ben", "take": "ben-sweeps"},  {"who": "ann", "take": "ann-nods", "changes": [[3, {"brow": "angry"}], [9, {"wet": 1}]]}], "note": "é stays é"},
  {"first": 150, "stop": 300,   "setup": "A"},
  {"first": 300, "stop": 320, "setup": "B", "people": [{"who": "ann", "take": "a"}, {"who": "ann", "take": "b", "enters": 9}]}]
}
"""
SAID = {"line-1": [["I", 0., .2], ["know", .25, .5], ["you", .5, .7], ["can.", .75, 1.], ["You", 1.25, 1.5], ["can.", 1.5, 2.]], "line-2-phone": [["Well.", .5, 1.]]}
WORDS = {"ann": {"rest": {"smile": -.4}, "numbers": {"corner": -.1}, "speaks": [.5, 0], "opens": {"up": .2, "one brow": .1},
                 "words": {"home": {}, "sly": {"smile": "corner", "brow": ["doubt", 1.], "lids": .5, "squint": .3}, "fright": {"lids": -.25, "mouth": "yell", "brow": "surprised"}}}, "ben": {"words": {"home": {}}}}
bad = []


def ok(what, good, more=""):
    print(f"  {'ok ' if good else 'BAD'}  {what}" + ("" if good else f": {str(more)[:300]}"))
    if not good: bad.append(what)


class Film:
    def __init__(self, folder, rows, words=WORDS):
        self.home = Path(folder); (self.home / "boards").mkdir(parents=True, exist_ok=True); (self.home / "faces").mkdir(exist_ok=True); (self.home / "sounds").mkdir(exist_ok=True)
        self.file = self.home / "boards" / "4-yard.json"; self.file.write_text(BOARD, encoding="utf-8")
        (self.home / "sounds" / "words.json").write_text(json.dumps(SAID)); (self.home / "faces" / "words.json").write_text(json.dumps(words)); self.say(rows)

    def say(self, rows): (self.home / "faces" / "4.json").write_text(json.dumps(rows))

    def run(self, *a):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            try: self.ends = F.main([a[0], str(self.home), *a[1:]])
            except board.Wrong as e: self.ends = 2; print("CANNOT RUN", e)
        self.told = out.getvalue(); return self.told

    text = property(lambda self: self.file.read_text(encoding="utf-8"))
    def person(self, shot, i): return json.loads(self.text)["shots"][shot - 1]["people"][i]


def look(film, changes, face="home", **more):
    """The changes and the face that come out for ann in the first shot."""
    film.file.write_text(BOARD, encoding="utf-8"); film.say([{"shot": "4.1", "who": "ann", "face": face, "changes": changes, **more}]); film.run("put")
    p = film.person(1, 1); return p.get("face"), dict((t, f) for t, f in p["changes"]) if film.ends < 2 else film.told


with tempfile.TemporaryDirectory() as d:
    row = {"shot": "4.1", "who": "ann", "face": "home", "changes": [["line-1:can-4", {"brow": "worried"}], ["line-1:can#2!+2", "sly"]], "blinks": [31, 101], "note": "why"}
    f = Film(d, [row])
    print("the board")
    f.run("check"); ok("check changes nothing", f.text == BOARD and "would change" in f.told, f.told)
    f.run("put"); new, was = json.loads(f.text), json.loads(BOARD); mine = new["shots"][0]["people"][1]
    for q in (new["shots"][0]["people"][1], was["shots"][0]["people"][1]):
        for k in F.OWN: q.pop(k, None)
    ok("only the face, its changes and its blinks are new", new == was and f.ends < 2, f.told)
    a, b = BOARD.splitlines(), f.text.splitlines(); same = [l for l in a if l in b]
    ok("every other line of the text stays, with its own spaces", len(same) == len(a) - 1 and '"stop": 300,   "setup"' in f.text and "é stays é" in f.text, len(a) - len(same))
    ok("it says that the old changes did something the new ones do not", "wet" in f.told, f.told)
    ok("the old board is kept", any(q.read_text(encoding="utf-8") == BOARD for q in (f.home / "faces" / "replaced").rglob("4-yard.json")))
    once = f.text; f.run("put"); ok("a second run finds nothing to do", f.text == once and "nothing to change" in f.told, f.told)
    f.say([{"shot": "4.2", "who": "ann", "face": "sly"}]); f.run("put"); b = json.loads(f.text); s = b["shots"][1]
    whole = board.rows_of(b["setups"]["A"], s, "people", "who")
    ok("a person who is only in the set-up gets a row that completes it", [q["who"] for q in whole] == ["ann", "ben"] and whole[0]["take"] == "ann-waits" and whole[0]["face"]["squint"] == .3, s)

    print("words and pictures")
    p = f.person(1, 1); t = [c[0] for c in p["changes"]]
    ok("four pictures before a word, two after the end of the second one of that name", 40 + 18 - 4 in t and 40 + 48 + 2 in t, t)
    ok("blinks begin on pictures that are drawn", p["blinks"] == [30, 100], p["blinks"])
    f.say([{"shot": "4.2", "who": "ben", "changes": [["line-2:Well", {"brow": "worried"}]]}]); f.run("put")
    ok("a line is found although another version of it is played", [c[0] for c in f.person(2, 1)["changes"]] == [160 + 12 - 150], f.told)

    print("faces")
    face, c = look(f, [[100, "sly"], [110, "home"], [120, {"brow": "worried"}]])
    ok("a face keeps nothing of the one before", c[110]["squint"] == 0 and c[110]["brow"] == "rest" and c[110]["smile"] == -.4, c)
    ok("but it keeps the look", all("look" not in q for q in (c[100], c[110])), c)
    ok("what is not a word of the vocabulary names only itself", set(c[120]) == {"brow"}, c)
    ok("the corners of the mouth come up while the person speaks, and go back", c[38]["smile"] == -.2 and c[90]["smile"] == -.4, c)
    said = lambda gap: F.speaks({"lines": [{"who": "ann", "first": 40, "stop": 200, "file": "line-1.wav"}]}, {"first": 0, "stop": 150}, "ann", types.SimpleNamespace(fps=24, said={"line-1": [["One.", 0, 1.], ["Two.", 1. + gap, 3.]]}))
    ok("a breath inside a line is speaking, a long pause is not", said(.25) == [(38, 114)] and said(1.) == [(38, 66), (86, 114)], (said(.25), said(1.)))
    face, c = look(f, [[100, {"look": [0, -1]}], [110, {"look": [0, .5]}], [120, {"brow": ["doubt", 2.]}]])
    ok("a look upwards and one raised brow do not open the eyes", c[100]["lids"] == round(.2 / 1.2, 3) and c[110]["lids"] == 0 and c[120]["lids"] == .2, c)
    pulled = {**WORDS, "ann": {**WORDS["ann"], "pulls": [.1, .02]}}; (f.home / "faces" / "words.json").write_text(json.dumps(pulled))
    face, c = look(f, [[60, {"brow": ["doubt", 1.]}], [70, {"brow": "rest"}], [100, {"brow": ["doubt", 1.]}], [110, {"smile": .3}], [120, {"brow": "rest", "smile": -.05}]])
    ok("one raised brow does not pull a straight mouth down, and less while the person speaks", [c[t]["smile"] for t in (60, 70, 100, 110, 120)] == [-.18, -.2, -.3, .3, -.05], c)
    (f.home / "faces" / "words.json").write_text(json.dumps(WORDS))
    face, c = look(f, [[120, {"smile": .3}]], lower=[[0, .1], ["line-1:you#2", 0]])
    ok("corners that lie lower from one side, until the head turns", face["smile"] == -.5 and c[38]["smile"] == -.25 and c[70]["smile"] == -.2 and c[90]["smile"] == -.4 and c[120]["smile"] == .3, (face, c))
    face, c = look(f, [[100, ["fright", {"look": [0, -1]}]]]); ok("a fright stays wide", c[100]["lids"] == -.25, c)

    print("what somebody should look at")
    for what, more, word in (("two changes on one drawing", dict(changes=[[100, {"brow": "worried"}], [101, {"brow": "rest"}]]), "only one of them"),
                             ("a whole face that lives too short", dict(changes=[[100, "sly"], [104, "home"]]), "lives only 4"), ("blinks like a clock", dict(changes=[], blinks=[20, 50, 80]), "same distance"),
                             ("blinks that flutter", dict(changes=[], blinks=[20, 30]), "close"), ("a stare", dict(changes=[], blinks=[4]), "no blink between 8 and 150")):
        look(f, more["changes"], blinks=more.get("blinks", [70])); ok(what, word in f.told and f.ends == 1, f.told)
    look(f, [[10, {"lids": 1}], [100, {"lids": 0}]], blinks=[]); ok("eyes that are shut are no stare", "no blink" not in f.told, f.told)
    look(f, [[100, {"look": [1, 0]}], [104, {"look": [0, 0]}]], blinks=[70]); ok("eyes that jump are no fault", "lives" not in f.told, f.told)

    print("what is refused, and then nothing at all is written")
    good = {"shot": "4.2", "who": "ben", "face": "home"}
    for what, q, word in (("a face that nobody has", {"face": "slly"}, "no face of ann is called 'slly'"), ("a word that no face knows", {"face": {"mouth": "grin"}}, "grin"), ("a number without a name", {"face": {"smile": "edge"}}, "edge"),
                          ("a word that is not said", {"changes": [["line-1:cannot", {}]]}, "no word"), ("a line that is not there", {"changes": [["line-9:I", {}]]}, "no line line-9"), ("a picture behind the cut", {"changes": [[150, {}]]}, "0 to 149"),
                          ("a blink across the cut", {"blinks": [147]}, "does not fit"), ("somebody who is not there", {"who": "eve"}, "eve"), ("a shot that is not there", {"shot": "4.9"}, "shots 1 to 3"), ("a scene without a board", {"shot": "5.1"}, "5-"),
                          ("a person with two rows, and none is named", {"shot": "4.3"}, "which one"), ("the row of somebody else", {"row": 0}, "not ann"), ("a field with a wrong name", {"blink": [3]}, "unknown: blink")):
        f.file.write_text(BOARD, encoding="utf-8"); f.say([good, {"shot": "4.1", "who": "ann", **q}]); f.run("put")
        ok(what, f.ends == 2 and word in f.told and f.text == BOARD, f.told)

with tempfile.TemporaryDirectory() as d:
    print("lips")
    from night import acting
    f = Film(d, [{"shot": "4.1", "who": "ann", "face": "home"}]); said = {"line-1": [["Bad", .2, .55], ["map.", .6, 1.], ["Go", 2., 2.4], ["up.", 2.4, 2.8]]}
    f.file.write_text(BOARD.replace("I know you can. You can.", "Bad map. Go up.").replace('"stop": 90', '"stop": 110').replace(', "file": "voice/line-2-phone.wav"', ""), encoding="utf-8")
    v = np.zeros(48000 * 3); v[:] = .002 * np.sin(np.arange(len(v)))
    for _, a, z in said["line-1"]:                             # every word is loudest in its middle, where its vowel is
        a, z = int(48000 * a), int(48000 * z); v[a:z] = .5 * np.sin(np.arange(z - a) * .03) * np.sin(np.linspace(0, np.pi, z - a))
    (f.home / "sounds" / "voice").mkdir()
    with wave.open(str(f.home / "sounds" / "voice" / "line-1.wav"), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000); w.writeframes((v * 32767).astype("<i2").tobytes())
    (f.home / "sounds" / "words.json").unlink(); f.run("lips"); ok("a line whose words nobody has measured", "nobody has measured" in f.told and f.ends == 1, f.told)
    (f.home / "sounds" / "words.json").write_text(json.dumps(said)); f.run("lips"); ok("shut for m and b, open where it is loud, still in the pause", f.ends == 0 and "p: 2 of 2" in f.told and "loudest: 4 of 4" in f.told, f.told)
    b = json.loads(f.text); b["shots"][0]["people"][1] = {"who": "ann", "take": "a", "face": {}, "changes": [[56, {"mouth": "teeth"}], [62, {"mouth": "rest"}], [130, {"mouth": "teeth"}]]}; f.file.write_text(json.dumps(b)); f.run("lips")
    ok("a mouth that nobody sees, for the person speaks", 'mouth "teeth" of picture 56' in f.told and "130" not in f.told, f.told)
    good, acting.mouths = acting.mouths, lambda text, parts, loud, n, words=None: {t: ("open", 1.) for t in range(0, n, 2)}
    f.run("lips"); acting.mouths = good; ok("lips that do not lie on the words are found", "no lips are shut" in f.told and "moves in the pause" in f.told and f.ends == 1, f.told)

print("OK  expressions.py" if not bad else f"FAULT  {len(bad)}: " + "; ".join(bad)); sys.exit(bool(bad))
