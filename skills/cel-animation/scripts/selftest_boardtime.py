#!/usr/bin/env python3
"""Changes the time of the example storyboard and proves that everything goes along, that marks find their word, and that the list of movements tells the truth. Two seconds, draws nothing.

    python3 scripts/selftest_boardtime.py"""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import contextlib, copy, io, json, sys, tempfile, wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import board, boardtime as T

FILM = HERE.parent / "assets" / "example-film"
bad = []


def ok(what, good, more=""):
    print(f"  {'ok ' if good else 'BAD'}  {what}" + ("" if good else f": {str(more)[:300]}"))
    if not good: bad.append(what)


def refused(what, fn, word):
    try: got = fn()
    except board.Wrong as e: ok(what, word in str(e), e)
    else: ok(what, False, f"was accepted: {str(got)[:80]}")


def faults(b):
    """What board.py check says about a board, only the faults."""
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "b.json"; f.write_text(json.dumps(b), encoding="utf-8"); out = io.StringIO()
        with contextlib.redirect_stdout(out): board.check(f)
        return [l.strip() for l in out.getvalue().splitlines() if "FAULT" in l]


first = json.loads((FILM / "boards" / "1-stop.json").read_text(encoding="utf-8")); new = lambda: copy.deepcopy(first)
numbers = lambda b: [(s["first"], s["stop"]) for s in b["shots"]]
print("moving")
b = T.stretch(new(), [(0, 0), (640, 640)]); ok("pairs that change nothing change nothing", b == first)
b = T.stretch(new(), [(0, 0), (168, 148), (640, 620)])
ok("a shorter first shot: every cut behind it comes 20 earlier", numbers(b) == [(0, 148)] + [(a - 20, z - 20) for a, z in numbers(first)[1:]], numbers(b))
ok("lines behind it come earlier and keep their length", [(q["first"], q["stop"]) for q in b["lines"][1:]] == [(q["first"] - 20, q["stop"] - 20) for q in first["lines"][1:]], b["lines"])
ok("what a person does later in the scene stands on the same picture of the shot", all(x.get("people") == y.get("people") for x, y in zip(b["shots"][1:], first["shots"][1:])))
ok("states and noises go along", [q["at"] for q in b["states"]["changes"]] == [q["at"] - 20 for q in first["states"]["changes"]] and b["sounds"][-1]["at"] == first["sounds"][-1]["at"] - 20)
refused("pairs that run backwards are refused", lambda: T.stretch(new(), [(0, 0), (100, 90), (200, 80)]), "forward")

def moving(b):
    """The example with a door of its place, dust on a spot, a clip on a drawn screen, and noises and hits that hang on the clip."""
    b["shots"][0].update(effects=[{"effect": "door", "layer": "wall", "at": [[0, 0], [54, 0], [58, 1]]}, {"effect": "dust", "at": [900, 700], "from": 54}], clip={"clip": ["jump-1.mp4", "jump-2.mp4@60"], "start": 20, "until": 90, "look": "plain"})
    b["sounds"].append({"sound": "hit", "at": "touch of jump-2"}); b["music"] = [{"music": "sad", "from": 0, "to": 160, "hits": [54, [58, "hush"], ["touch of jump-2 + 1", "hush"], "touch of jump-2"]}]; return b
b = T.gap(moving(new()), 30, 10); s, q = b["shots"][0], b["music"][0]
ok("a door of the place opens later too, and dust stays on its spot", s["effects"] == [{"effect": "door", "layer": "wall", "at": [[0, 0], [64, 0], [68, 1]]}, {"effect": "dust", "at": [900, 700], "from": 64}], s["effects"])
ok("so does the clip on a drawn screen: the part after the gap", s["clip"] == {"clip": ["jump-1.mp4", "jump-2.mp4@70"], "start": 20, "until": 100, "look": "plain"}, s["clip"])
ok("what hangs on the moment of a clip keeps its words, numbers go along", q["hits"] == [64, [68, "hush"], ["touch of jump-2 + 1", "hush"], "touch of jump-2"] and b["sounds"][-1]["at"] == "touch of jump-2", (q["hits"], b["sounds"][-1]))

print("a shot more, a shot less")
b = T.gap(new(), 168, 48); ok("room at a cut: the shot before it stays, the next one waits", numbers(b)[:2] == [(0, 168), (216, 360)], numbers(b))
b["shots"].insert(1, {"first": 168, "stop": 216, "setup": b["shots"][0]["setup"], "reason": "LOOK", "because": "a trial", "alive": [[170, "something"]]}); b["lines"].append({"who": "ann", "first": 170, "stop": 190, "text": "Oh."})
c = T.drop(b, 2); c["lines"] = [q for q in c["lines"]]
ok("take it out again, with what is said in it, and the scene is as before", c == first, [k for k in first if c.get(k) != first[k]])
b = T.gap(new(), 60, 24); ok("room inside a shot makes that shot longer", numbers(b)[0] == (0, 192), numbers(b))
inner = lambda b: next(q["changes"] for q in b["shots"][0]["people"] if "changes" in q)
ok("and moves only what happens after that picture", inner(b) == [[n if n < 60 else n + 24, x] for n, x in inner(first)], inner(b))
refused("a shot that does not exist", lambda: T.drop(new(), 9), "no shot 9")
for call in ("gap F", "gap F 12", "gap F 12 x", "drop F", "stretch F", "stretch F 0-0"): refused(f"{call}: the call is told", lambda: T.main(call.replace("F", str(FILM / "boards" / "1-stop.json")).split()), "whole pictures")

print("words")
with tempfile.TemporaryDirectory() as d:
    d = Path(d); (d / "sounds" / "voice").mkdir(parents=True); (d / "boards").mkdir()
    said = {"a-1": [["Was", .05, .3], ["that", .3, .5], ["the", .5, .6], ["last", .6, .9], ["bus?", 1., 1.6]], "a-2": [["The", .1, .2], ["last", .2, .5], ["bus", .5, .9], ["was", .9, 1.], ["yesterday.", 1., 1.9]], "a-3": [["Then", 0, .2], ["I", .2, .3], ["walk.", .4, .8]]}
    (d / "sounds" / "voice" / "words.json").write_text(json.dumps(said), encoding="utf-8")
    for k, sec in (("a-1", 2.), ("a-2", 2.01), ("a-3", .875)):
        with wave.open(str(d / "sounds" / "voice" / f"{k}.wav"), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000); w.writeframes(b"\0\0" * int(sec * 8000))
    b = new()
    for q, k in zip(b["lines"], said): q["file"] = f"voice/{k}.wav"
    V = T.Voice(d); told = T.fit(b, V)
    ok("a line gets the length of its recording, a started picture counts", [q["stop"] - q["first"] for q in b["lines"]] == [48, 49, 21], [q["stop"] - q["first"] for q in b["lines"]])
    ok("and it says which lines have changed", len([t for t in told if "become" in t]) == 2, told)
    at = lambda m: V.at(m, T.begins(b)); n = b["lines"][0]["first"]
    ok("a word, its end, three pictures later", (at("a-1:bus"), at("a-1:BUS!"), at("a-1:bus+3")) == (n + 24, n + 38, n + 27), (at("a-1:bus"), at("a-1:BUS!"), at("a-1:bus+3")))
    refused("a word that nobody says", lambda: at("a-1:tram"), "tram"); refused("a word that is said once, asked for twice", lambda: at("a-1:bus#2"), "number 2")
    m = copy.deepcopy(b); m["shots"][1]["people"][0]["changes"] = [["a-2:yesterday", {"smile": 1}]]; m["sounds"].append({"sound": "cloth", "how": "sleeve", "at": ["a-2:bus", 300]})
    T.resolve(m, V); q = m["shots"][1]; w = b["lines"][1]["first"] + 24
    ok("a mark in the row of a person counts from the shot", q["people"][0]["changes"][0][0] == w - q["first"], q["people"][0]["changes"]); ok("a mark in the noises counts from the scene", m["sounds"][-1]["at"] == [b["lines"][1]["first"] + 12, 300], m["sounds"][-1])
    b["lines"][1]["first"] = 120; b["lines"][1]["stop"] = 169
    ok("two voices at once are reported", any("begins on 120" in t for t in T.fit(b, V)))

    print("the list for those who draw")
    b = new()
    for q, k in zip(b["lines"], said): q["file"] = f"voice/{k}.wav"
    T.fit(b, V); T.write(b, d / "boards" / "1-stop.json"); ok("a board that was written reads back the same", board.load(d / "boards" / "1-stop.json") == b)
    U = T.uses(b); name, u = next((n, u) for n, u in U.items() if u["who"] == "ann"); long = max(z - a for _, _, a, z in u["seen"])
    rows = [{"name": n, "kind": "gesture", "poses": "{0} she waits, {0-10} breathes", "hits": " ".join("{" + k + "}" for k, q in zip(said, b["lines"]) if q["who"] == v["who"]), "drawings": 5} for n, v in U.items()]
    own = {"setups": {"a": {"people": [{"who": "ann", "take": "x", "then": [[50, "z"], [20, "y", {"stands": [1, 2]}]]}]}}, "shots": [{"setup": "a", "first": 0, "stop": 90}]}; ok("takes that follow each other, one with a place of its own", {k: v["seen"][0][2:] for k, v in T.uses(own).items()} == {"x": (0, 20), "y": (20, 50), "z": (50, 90)}, T.uses(own))
    text, told = T.moves(d, rows); line = next(l for l in text.splitlines() if l.startswith(f"| `{name}`"))
    ok("start and length come from the board", f"; {u['seen'][0][2]} | {long} | ann" in line, line); ok("a picture of the take says where it lies in the scene", f"0 ({u['at']}) she waits" in line, line)
    ok("a line stands there with its words", "Was that the last bus?" in text and "bus" in text and f"{b['lines'][0]['first']} to {b['lines'][0]['stop']}" in text); ok("nothing to object to", told == [], told)
    _, told = T.moves(d, rows[1:] + [{"name": "nobody-dances", "poses": ""}]); ok("a take without a row and a row without a take are found", any(rows[0]["name"] in t for t in told) and any("nobody-dances" in t for t in told), told)
    mute = [{**r, "hits": ""} for r in rows]; _, told = T.moves(d, mute); ok("whoever speaks in a movement must read it in the row", any("speaks a-" in t for t in told), told)

print("the board is still a board")
same = faults(first); b = T.stretch(new(), [(0, 0), (456, 456), (640, 652)]); ok("board.py check finds no new fault after a small stretch", faults(b) == same, faults(b))
print("ALL GOOD" if not bad else f"{len(bad)} BAD: " + "; ".join(bad)); sys.exit(1 if bad else 0)
