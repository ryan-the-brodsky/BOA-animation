#!/usr/bin/env python3
"""The gates that look at one drawing of one person: do the programs find what was planted, does every question get its cards by itself, does a wrong pose stand among the answers? Half a minute, no checkers, no tokens.
How well the checkers answer is another test, and costs tokens: cards.py exam doing (or doinggrey, seam, twolegs, samehand, feeling)."""
if __name__ == "__main__":
    import right_python; right_python.go()
import gzip
import json
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "gates")]
import cv2
import numpy as np
import cards, doing, doinggrey, feeling, line, onedrawing, samehand, samelook, seam, tracedlook, twolegs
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
for name, g, least in (("doing", doing, 6), ("seam", seam, 6), ("twolegs", twolegs, 2)):
    C = g.cards(M, P, d)
    ok(f"{name}: {len(C)} cards, each with its picture and its piece", len(C) >= least and all(Path(c["file"]).stat().st_size > 3000 and c["piece"] in {p.key for p in P} for c in C) and len({c["key"] for c in C}) == len(C))
    if name == "twolegs":
        ok("nobody is asked about legs that are outside the picture", not {c["shot"] for c in C} & {"102", "103"}, [c["key"] for c in C])
    if name == "doing":
        ok("he looks at his watch, says the card, because the storyboard says so", any(c["choices"]["doing"][0] == doing.BY["watch"][1] for c in C if c["shot"] == "102"), [c["choices"]["doing"][0] for c in C if c["shot"] == "102"])
ok("takes in ink are not asked about at the grey station", doinggrey.cards(M, M.pieces("take"), d) == [])
change("ben-waits", lambda t: t.update(rough=True))
M = Material(film)
C = doinggrey.cards(M, M.pieces("take"), d)
ok("a grey take is", [c["piece"] for c in C] == ["ben-waits"], C)
ok("and in the shot nobody asks about it before it is drawn", not any("ben" in c["key"] for c in doing.cards(M, [p for p in M.pieces("person") if p.key == "101-ben"], d)))

print("Which one was drawn by another hand")
d2 = work / "hand"
d2.mkdir()
pool = []
for i in range(23):
    cv2.imwrite(str(d2 / f"{i}.png"), np.full((90, 60, 3), 40 + 8 * i, np.uint8))
    pool.append(dict(id=f"s{i} figure", shot=f"s{i}", kind="figure", file=str(d2 / f"{i}.png"), print="p"))
C = samehand.deal(pool, pool, d2)
on = {c["id"]: [x for x in C if c["id"] in {q["id"] for q in x["of"]}] for c in pool}
ok("every crop lies on three cards or more, five different shots on each", min(map(len, on.values())) >= 3 and all(len({q["shot"] for q in c["of"]}) == 5 for c in C), {k: len(v) for k, v in on.items()})
ok("and cards that fill up are few", len(C) <= 1.3 * 3 * len(pool) / 5, len(C))


def answered(who_is_picked):
    return {c["key"]: {**c, "seen": [{"by": "x", "sees": "no line", "said": [next(("ABCDE"[j] for j, q in enumerate(c["of"]) if q["id"] in who_is_picked), "F"), "F"]}]} for c in C}


R = samehand.tally(answered({"s4 figure"}))
ok("what is picked on all of its cards is a fault, and nothing else is", [k for k, r in R.items() if r["weight"]] == ["s4 figure"] and R["s4 figure"]["weight"] == 2, R)
B = answered({"s4 figure"})
first = next(k for k, c in B.items() if "s4 figure" in {q["id"] for q in c["of"]})
for k, c in B.items():
    c["seen"][0]["said"] = c["seen"][0]["said"] if k == first else ["F", "F"]
ok("picked once: chance", not any(r["weight"] for r in samehand.tally(B).values()))
ok("one new shot: only its own crop is dealt again", len(samehand.deal(pool[:1], pool, d2)) == 3)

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
