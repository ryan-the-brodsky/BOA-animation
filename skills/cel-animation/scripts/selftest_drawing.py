#!/usr/bin/env python3
"""The gates that look at one drawing of one person: do the programs find what was planted, does every question get its cards by itself, does a wrong pose stand among the answers? Half a minute, no checkers, no tokens.
How well the checkers answer is another test, and costs tokens: cards.py exam doing (or doinggrey, seam, twolegs, wholearms, armsseen, feeling)."""
if __name__ == "__main__":
    import right_python; right_python.go()
import gzip
import json
import shutil
import sys
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "gates")]
import cv2
import numpy as np
import armsseen, cards, cuff, doing, doinggrey, feeling, line, onedrawing, samelook, seam, tracedlook, twolegs, wholearms
from material import Material

bad = 0


def ok(what, yes, more=""):
    global bad
    bad += not yes
    print(f"{'  good' if yes else '  BAD '}  {what}" + (f"   {more}" if not yes else ""))


work = Path(tempfile.mkdtemp(prefix="drawing-"))
film = work / "film"
shutil.copytree(HERE.parent / "assets" / "example-film", film)
about = json.loads((film / "about.json").read_text())
(film / "about.json").write_text(json.dumps({**about, "mode": "normal", "checkers": {"level": "light", "tokens": 300000}}))


def change(name, how):
    f = film / "takes" / f"{name}.json.gz"
    t = onedrawing.opened(f)
    how(t)
    with gzip.open(f, "wb") as h:
        h.write(json.dumps(t).encode())


print("Where the hands are")
P = {"head": [0, -.1, .7], "left hand": [.27, -.05, -.05], "right hand": [-.27, -.05, -.05], "left foot": [.1, -.1, -.9], "right foot": [-.1, -.1, -.9]}
at = lambda **k: doing.zones({**P, **{a.replace("_", " "): v for a, v in k.items()}}, 1.75)
ok("somebody who stands with hanging arms", at() == ("stands", ["down", "down"]), at())
ok("a hand at the ear, on the hip, stretched out, over the head, in the air", [at(right_hand=v)[1][1] for v in ([-.25, -.1, .6], [-.22, 0, .15], [-.6, -.3, .45], [-.1, -.1, .9], [-.24, -.33, .45])] == ["ear", "hip", "out", "up", "air"])
ok("somebody who sits, and somebody who lies", (at(left_foot=[.1, -.5, -.5], right_foot=[-.1, -.5, -.5])[0], at(head=[0, .7, .1])[0]) == ("sits", "lies"))
A, right = doing.six(doing.BY["telephone"][1], "telephone", at(), "a")
ok("the words say telephone, both arms hang: what the body really does stands on the card", doing.BY["waits"][1] in A and right == 0 and len(A) == 6, A)
A, _ = doing.six(doing.BY["waits"][1], "waits", at(), "a")
ok("the words fit the body: nothing else on the card is true as well", not any(doing.fits(n, at()) and (doing.BY[n][3] or doing.BY[n][4]) for n in doing.BY if doing.BY[n][1] in A[1:]), A)
ok("a match that goes out is nobody who walks out of the room", doing.shelf("the first match goes out") != doing.shelf("he goes out of the room") == doing.shelf("he walks to the door"), [doing.shelf(q) for q in ("the first match goes out", "he goes out of the room", "he walks to the door")])
ok("a card names nobody", doing.plain("Ann looks at Ben's hand", {"ann", "ben"}) == "looks at somebody's hand", doing.plain("Ann looks at Ben's hand", {"ann", "ben"}))

print("The programs")
M = Material(film)
T = M.pieces("take")
R = samelook.look(M, T)
ok("every take of the example film has the look of its person", not any(r["weight"] for r in R.values()), R)
cast = json.loads((film / "cast" / "ann.json").read_text())
for what, new in (("another colour of hair", {**cast, "hair": {**cast["hair"], "colour": "d8b060"}}), ("another build", {**cast, "body": {"who": "old woman"}}), ("glasses, which she had not", {**cast, "glasses": {"style": "round", "colour": "222222"}})):
    (film / "cast" / "ann.json").write_text(json.dumps(new))
    R = samelook.look(M, T)
    ok(f"found: {what}", all((r["weight"] == 2) == k.startswith("ann") for k, r in R.items()), R)
(film / "cast" / "ann.json").write_text(json.dumps(cast))
S = [p for p in T if p.key == "ann-stands-up"]
ok("a person of the stage does not look traced", not tracedlook.look(M, S)["ann-stands-up"]["weight"])


def flat(t):
    for d in t["people"]["ann"]["drawings"]:
        d["ops"] = [o for o in d["ops"] if o[1] == "line" or o[2] is None or o[0] not in ("body", "armL", "armR", "face", "hair")]


change("ann-stands-up", flat)
ok("found: the same person without any shade", tracedlook.look(M, S)["ann-stands-up"]["weight"] == 1)
shutil.copy(HERE.parent / "assets" / "example-film" / "takes" / "ann-stands-up.json.gz", film / "takes")

print("The cards of the example film")
M = Material(film)
P, d = M.pieces("person"), work / "cuts"
for name, g, least in (("doing", doing, 6), ("seam", seam, 6), ("cuff", cuff, 5), ("twolegs", twolegs, 2), ("wholearms", wholearms, 4)):      # in the last shot he is far away: nobody sees his cuffs
    C = g.cards(M, P, d)
    ok(f"{name}: {len(C)} cards, each with its picture and its piece", len(C) >= least and all(Path(c["file"]).stat().st_size > 3000 and c["piece"] in {p.key for p in P} for c in C) and len({c["key"] for c in C}) == len(C))
    if name == "twolegs":
        ok("nobody is asked about legs that are outside the picture", not {c["shot"] for c in C} & {"102", "103"}, [c["key"] for c in C])
    if name == "doing":
        ok("he looks at his watch, says the card, because the storyboard says so", any(c["choices"]["doing"][0] == doing.BY["watch"][1] for c in C if c["shot"] == "102"), [c["choices"]["doing"][0] for c in C if c["shot"] == "102"])
stand = np.full((540, 960, 3), 200, np.uint8)
cv2.rectangle(stand, (440, 150), (520, 540), (60, 60, 160), -1)
cv2.rectangle(stand, (450, 60), (510, 150), (150, 180, 220), -1)
far, nods = stand.copy(), stand.copy()
cv2.rectangle(far, (520, 180), (640, 500), (60, 60, 160), -1)
cv2.circle(nods, (480, 120), 14, (0, 0, 0), -1)
who_ = {"box": [860, 120, 1060, 1080], "joints": {"chin": [960, 300], "hair_top": [960, 120]}}
ok("wholearms: the pose that stands longest, and the far end of a reach; a mouth that opens is no gesture", (wholearms.poses({0: stand, 9: stand, 18: far}, dict.fromkeys((0, 9, 18), who_)), wholearms.poses({0: stand, 9: stand, 18: nods}, dict.fromkeys((0, 9, 18), who_))) == ([0, 18], [0]))
ok("wholearms: the card goes as far as the arm that is stretched out", wholearms.reach(far, stand, who_["box"])[2] > 1200)
ok("wholearms: a face alone has no arms to judge", wholearms.arms_seen(who_) and not wholearms.arms_seen({**who_, "box": [860, 120, 1060, 340]}))
q = {"joints": {"hair_top": [960, 100], "chin": [960, 260], "left": {"elbow": [700, 700], "wrist": [700, 900]}, "right": {"elbow": [1200, 700], "wrist": [2000, 700]}}}
ok("cuff: the wrist and a little of the sleeve above it; no card of a hand outside the picture", [(s, round(m[0]), 860 < m[1] < 900, round(h)) for s, m, h in cuff.wrists(q)] == [("left", 700, True, 99)], cuff.wrists(q))
P = cuff.planted(work / "wrists")
ok("cuff: 6 closed cuffs or more among as many healthy ones", sum(len(t) for _, t in P) >= 6 and sum(len(c["say"]) > 0 for c, _ in P) == len(P) and all(Path(c["file"]).exists() for c, _ in P), [t for _, t in P])
real = work / "real"
real.mkdir()
for i in range(4):
    for n in ("old", "new"):
        cv2.imwrite(str(real / f"w{i}_{n}.png"), np.full((90, 90, 3), 40 * i + 20 * (n == "old"), np.uint8))
for name in "cuff", "doing":
    C = cards.real_ones(name, cards.forms([name])[name], real, work / f"real-{name}")
    ok(f"the exam on real pairs, {name}: every fault once, the repaired ones healthy, never both on one card", sum(len(t) for _, t in C) == 4 and all(len({w.rstrip("*") for w in c["key"].split()}) == len(c["key"].split()) for c, _ in C) and all(("*" in c["key"]) == bool(t) for c, t in C), [(c["key"], t) for c, t in C])
C = armsseen.cards(M, M.pieces("shot"), d)
ok("armsseen: whole pictures of every shot with somebody in it, up to three of each, and nobody has to find the people first", {c["shot"] for c in C} == {s["shot"] for s in M.shots() if s["people"]} and max(Counter(c["shot"] for c in C).values()) <= 3 and all(cv2.imread(c["file"]).shape[1] == armsseen.WIDE for c in C), [c["key"] for c in C])
still, moved = [np.full(576, 90)] * 9, [np.full(576, 90)] * 5 + [np.r_[np.full(500, 90), np.full(76, 220)]] * 4
ok("armsseen: a pose that is held is shown once, a gesture with both its ends", (len(armsseen.choose(still)), armsseen.choose(moved)) == (1, [4, 5]), (armsseen.choose(still), armsseen.choose(moved)))
(work / "seen").mkdir()
C = armsseen.planted(work / "seen")
ok("armsseen: 6 faults or more, 10 sound pictures or more", sum(bool(t) for _, t in C) >= 6 and sum(not t for _, t in C) >= 10, [c["key"] for c, _ in C])
(work / "arms").mkdir()
C = wholearms.planted(work / "arms")
ok("wholearms: 8 faults or more, 10 healthy cards or more, and no name of a file gives the answer away", sum(bool(t) for _, t in C) >= 8 and sum(not t for _, t in C) >= 10 and len({c["file"] for c, _ in C}) == len(C) and all(Path(c["file"]).stem.rsplit("-", 1)[1].isdigit() for c, _ in C), [c["key"] for c, _ in C])
true, seen = cards.swarm.run, {}
cards.swarm.run = lambda d_, s: seen.update(s["readers"]["wholearms"]) or 0
cards.run(film)
ok("wholearms: is read by the reader with whom it was measured", seen == {"model": "opus", "effort": "low"}, seen)
seen.clear()
cards.run(film, ["model=haiku"])
ok("and by another one if somebody says so", seen == {"effort": "low"}, seen)
cards.swarm.run = true
ok("takes in ink are not asked about at the grey station", doinggrey.cards(M, M.pieces("take"), d) == [])
change("ben-waits", lambda t: t.update(rough=True))
M = Material(film)
C = doinggrey.cards(M, M.pieces("take"), d)
ok("a grey take is", [c["piece"] for c in C] == ["ben-waits"], C)
ok("and in the shot nobody asks about it before it is drawn", not any("ben" in c["key"] for c in doing.cards(M, [p for p in M.pieces("person") if p.key == "101-ben"], d)))

print("What a face says")
ok("words to feelings; two at once say nothing", [feeling.feeling(t) for t in ("she is afraid of him", "he grins", "she smiles and is angry", "he opens the door")] == ["afraid", "happy", None, None])
A, right = feeling.six("worried", "a")
ok("nothing that is nearly the same stands beside it", right == 0 and len(A) == 6 and not {"afraid", "sad", "calm, nothing special"} & set(A[1:4]), A)
H = {f: (960., 200., 600., None) for f in range(6)}
F = {f: np.full((540, 960, 3), 170, np.uint8) for f in H}
cv2.ellipse(F[3], (480, 265), (16, 11), 0, 0, 360, (20, 15, 40), -1)
O = feeling.openings(F, H)
ok("the picture on which the mouth is open is found", max(O, key=O.get) == 3 and O[3][0] > feeling.OPENS and not O[2][0], O)
C = feeling.cards(M, [p for p in M.pieces("person") if p.shots[0] in ("102", "103")], d)
ok("faces that speak or feel something get a card", {c["shot"] for c in C} >= {"103"}, [c["key"] for c in C])

print("What has nothing to ask about does not stay open")
S, G = line.table()
G = {"twolegs": G["twolegs"]}
cards.swarm.run = lambda d_, s: [(d_ / "answers" / f"{f.stem}.json").write_text(json.dumps({x.split(": ")[0][2:]: ["two legs", "A", "A"] for x in f.read_text().splitlines() if x.startswith("- twolegs-")})) for f in (d_ / "tasks").glob("*.md")] and 0
line.questions(M, G, [], [])
_, faults, open_ = line.standing(M, S, G)
ok("shots without legs have passed the question about legs", not faults and not open_, (faults, open_))
print("ALL GOOD" if not bad else f"{bad} BAD")
shutil.rmtree(work)
sys.exit(bool(bad))
