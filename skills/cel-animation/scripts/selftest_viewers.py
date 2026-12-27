#!/usr/bin/env python3
"""Do the viewers with fresh eyes work, from the parts of the film to the order? A film of four minutes made of coloured squares, and viewers who are played by this program: do parts end where scenes end, is nobody asked twice, is a claim a
remark until somebody says yes, and gone after a no, is a broken answer asked for once more, does the second round count what both have named? And the readers of one face each: do they get a person of their own with the words beside it, and does nobody take them for viewers? Half a minute, costs nothing."""
if __name__ == "__main__":
    import right_python; right_python.go()
import contextlib
import csv
import io
import json
import shutil
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cards, line, material, swarm, viewers, who, worth

bad, work = 0, Path(tempfile.mkdtemp(prefix="viewers-")).resolve()


def ok(what, yes, more=""):
    global bad
    bad += not yes
    print(f"{'  good' if yes else '  BAD '}  {what}" + (f"   {more}" if not yes else ""))


def quiet(f, *a):
    with contextlib.redirect_stdout(io.StringIO()) as t:
        try:
            code = f(*a)
        except (material.Wrong, swarm.Wrong) as e:
            code = 2
            print(f"CANNOT RUN: {e}")
        except SystemExit as e:                                # how filmcheck.py stops
            code = e.code
    return code, t.getvalue()


# ---- the line with the stations and this one gate, so that the test does not change with the others
(work / "stations").mkdir(); (work / "forms").mkdir()
for f in "00-line.json", "70-viewers.json":
    shutil.copy(HERE.parent / "assets" / "stations" / f, work / "stations")
line.TABLES, cards.FORMS = work / "stations", work / "forms"

# ---- a film: five scenes, 60 shots of 4 seconds and among them four very short ones
FPS, film = 24, work / "film"
film.mkdir()
S, at = [], 0
for scene, many in ("1 hall", 20), ("2 yard", 14), ("3 lift", 6), ("4 roof", 12), ("5 bed", 8):
    for k in range(many):
        n = 5 if scene == "2 yard" and k in (3, 4, 5) or scene == "5 bed" and k == 7 else 96
        S.append((f"{len(S) + 1:03d}", at, at + n, scene, "ann", f"ann: This is line {len(S) + 1}." if len(S) != 3 else "ann: This is line 3. | ben: D\u00e9j\u00e0 vu \u2026 \u4f60\u597d", "a square"))
        at += n


def shoot(changed=()):
    """Every shot has a colour and a square of its own; a changed one has another."""
    out = cv2.VideoWriter(str(film / "film.mp4"), cv2.VideoWriter_fourcc(*"mp4v"), FPS, (320, 180))
    for i, (name, a, b, *_) in enumerate(S):
        im = np.full((180, 320, 3), (40 + 37 * i % 180, 60 + 71 * i % 170, 50 + 53 * i % 190), np.uint8)
        x = 20 + 47 * i % 240
        cv2.rectangle(im, (x, 60), (x + 50, 120), (255, 255, 255) if name not in changed else (0, 0, 0), -1)
        for k in range(a, b):
            if name == "013" and k == a + 60:                  # a head that goes elsewhere
                im = np.roll(im, 60, 1)
            out.write(im if name != "012" or k < b - 4 else im * 0)      # and a shot that ends in black
    out.release()


shoot()
with open(film / "shots.csv", "w", encoding="utf-8", newline="") as h:
    csv.writer(h).writerows([("shot", "first", "stop", "scene", "who", "says", "what"), *S])
(film / "about.json").write_text(json.dumps({"title": "Squares", "movie": "film.mp4", "about": "Ann looks for her square.", "special": ["All squares are white on purpose."], "checkers": {"viewer_model": "strong", "at_once": 2}}))
first = {n: a for n, a, *_ in S}

asked, plays = [], {}                                          # asked: (page, the words). plays: {first shot of a part: [answer, answer, ...]}, one for each time


def viewer(d, name, prompt, s):
    asked.append((name, prompt, s["viewer_model"]))
    shot = viewers.book(film)["views"][name]["shots"][0]
    L = plays.get((name.split("-")[0], shot)) or [json.dumps({"story": ["squares"], "bothers": [], "unclear": ["why squares"], "best": ["the end"]})]
    if (a := L.pop(0) if len(L) > 1 else L[0]) is not None:
        (d / "answers" / f"{name}.json").write_text(a)
    return {"usage": {"input_tokens": 40000, "output_tokens": 10000, "cache_read_input_tokens": 10 ** 6}, "result": "done"}


viewers.ask, which = viewer, shutil.which
shutil.which = lambda n, *a, **k: "claude" if n == "claude" else which(n, *a, **k)
claim = lambda shot, a, b, seen, much=2, sure=3: {"shot": shot, "pictures": f"{first[shot] + a}-{first[shot] + b}", "seen": seen, "why": "one laughs", "how_much": much, "sure": sure, "cure": "draw it again"}
says = lambda *c: json.dumps({"story": ["squares"], "unclear": [], "bothers": list(c), "weakest": [{"shot": "001", "why": "too square", "instead": "round"}], "best": []})
d = film / "out" / "line" / "viewers"

print("The parts")
M = material.Material(film)
Q = viewers.parts(M.shots(), M.fps)
ends = [q[-1]["scene"] != n[0]["scene"] for q, n in zip(Q, Q[1:])]
ok("parts end where scenes end", len(Q) == 2 and all(ends) and sum(map(len, Q)) == len(S), [(q[0]["shot"], q[-1]["shot"]) for q in Q])
one = [{**s, "scene": "film"} for s in M.shots()] * 5
long = [sum(s["n"] for s in q) / FPS for q in viewers.parts(one, FPS)]
ok("a long film without scenes is cut all the same, into two to three minutes each", all(110 < t < 190 for t in long), long)
R = viewers.rows(M.shots(), FPS)
ok("six pictures in every row at most, and none of a shot of four seconds has fewer than three", all(sum(len(F) for _, F, _ in r) <= 6 for r in R) and all(len(F) >= 3 for r in R for s, F, _ in r if s["n"] > 8))
ok("very short shots share a row", any(len(r) >= 3 for r in R) and {s["shot"] for r in R for s, _, _ in r} == {q[0] for q in S})
long = viewers.rows([{"shot": "1", "n": 480, "first": 0}], FPS)
ok("a new row for every four seconds", len(long) == 5 and long[0][0][2] and not long[1][0][2])

print("The pages")
G = line.table()[1]
ok("nobody has been there: there is no gate, and nothing waits for viewers", not [g for g in line.wanted(M, G, line.words([])[0]) if (g if isinstance(g, str) else g.get("id")) != "watched"] and "Nobody has watched" in viewers.state(M)[0])
code, said = quiet(viewers.make, film, [])
T = {f.stem: f.read_text(encoding="utf-8") for f in sorted((d / "tasks").glob("*.md"))}
ok("one page for each part, and it says how many tokens", code == 0 and len(T) == 2 and "tokens for 2 viewers" in said, said)
n1, n2 = T
ok("the page: the film, what is meant, all its sheets, and no list of faults", all("Ann looks for her square." in t and "All squares are white on purpose." in t for t in T.values()) and all(str(f) in T[f.stem.rsplit("-s", 1)[0]] for f in (d / "sheets").glob("*.jpg")), T[n1][:900])
old = (d / "before" / f"{n2}.md").read_text(encoding="utf-8")
ok("what was said before is there, and nothing of the part itself", "This is line 1." in old and f"This is line {int(Q[1][0]['shot'])}." not in old and "film begins with your part" in (d / "before" / f"{n1}.md").read_text(), old[-300:])
ok("words that the sheet cannot show stand in the page", "\u4f60\u597d" in T[n1])
im = cv2.imread(str(next((d / "sheets").glob(f"{n1}-s01.jpg"))))
ok("a sheet has six pictures across", im.shape[1] == 6 * (viewers.WIDE + 4), im.shape)

print("The magnifying glass")
code, said = quiet(viewers.see, film, ["large", "../../../out", "100", "700:10,10,100,80"])
ok("large: whatever the name says, it writes only into its folder", code == 0 and "/looks/" in said and not (film / "out.jpg").exists() and Path(said.split("open ")[1].strip()).parent == d / "looks", said)
code, said = quiet(viewers.see, film, ["row", "b", "90", "110", "each=2", "box=0,0,160,90"])
ok("row", code == 0 and (d / "looks" / "b.jpg").exists(), said)
for W in ["large", "c", "999999"], ["large", "c", "one"], ["row", "c", "5"], ["row", "c", "1", "9", "box=1,1,900,900"], ["wide", "c", "5"]:
    ok(f"refused: {' '.join(W)}", quiet(viewers.see, film, W)[0] == 2)

print("The first round")
a, b = Q[0][2]["shot"], Q[1][1]["shot"]
plays["r1", Q[0][0]["shot"]] = [says(claim(a, 10, 40, "the square is not square", 3), claim(a, 60, 70, "the square has two mouths", 1), claim(Q[0][5]["shot"], 0, 9, "the wall is grey"))]
plays["r1", Q[1][0]["shot"]] = ['{"bothers": [{"shot": "' + b + '", "seen": "half an ans', "```json\n" + says({**claim(b, 0, 5, "the end comes too early"), "shot": b, "how_much": "3"}) + "\n```"]
code, said = quiet(viewers.run, film, [])
B = viewers.book(film)
ok("a broken answer is asked for once more, and only its form", code == 0 and [n for n, *_ in asked].count(n2) == 2 and [n for n, *_ in asked].count(n1) == 1 and any("only the form right" in p and n == n2 for n, p, _ in asked), (said, asked))
ok("the model of the viewers comes from about.json", {m for *_, m in asked} == {"strong"})
ok("every claim has a name of its own", list(B["claims"]) == [f"{a}-1", f"{a}-2", f"{Q[0][5]['shot']}-1", f"{b}-1"], list(B["claims"]))
asked.clear()
ok("nobody is asked twice", quiet(viewers.run, film, [])[0] == 0 and not asked)
code, said = quiet(viewers.make, film, [])
ok("and what was watched is not made again", code == 0 and "watched all of it" in said and len(viewers.book(film)["views"]) == 2, said)
code, said = quiet(viewers.show, film)
ok("the list: the worst first, and what they did not understand and liked", code == 1 and said.index(f"{b}-1 ") < said.index(f"{Q[0][5]['shot']}-1 ") < said.index(f"{a}-2 ") and "too square" in said, said)
ok("proof for whoever decides, five on a sheet", (d / "proof-01.jpg").exists() and not (d / "proof-02.jpg").exists() and all((d / "proof" / f"{k}.jpg").exists() for k in B["claims"]))

print("The line")
def stand():
    M = material.Material(film)
    St, G = line.table()
    G = line.wanted(M, G, line.words([])[0])
    rows, faults, open_ = line.standing(M, St, G)
    return {k: w for w, _, k, _ in faults}, [q for q in open_ if q[0] != "watched"], M, St, G      # the outside viewer has a test of its own (selftest_watch.py)


def orders():
    F, _, M, St, G = stand()
    shutil.rmtree(film / "out" / "line" / "orders", ignore_errors=True)
    quiet(line.orders, M, St, G)
    return "\n".join(f.read_text(encoding="utf-8") for f in (film / "out" / "line" / "orders").glob("*.md"))


k1, k2, k3, k4 = B["claims"]
F, open_, *_ = stand()
ok("a claim is only a remark, and nothing is open", F == dict.fromkeys((k1, k2, k3, k4), 1) and not open_, (F, open_))
ok("nobody gets an order for a remark, but each wants an answer before the end", not orders() and quiet(line.done, film)[0] == 1 and quiet(line.hints, film)[0] == 1)
quiet(line.verdict, film, ["viewers", k1, "yes"]), quiet(line.verdict, film, ["viewers", k2, "no", "that is its shadow"]), quiet(line.verdict, film, ["viewers", k4, "small"])
F, *_ = stand()
ok("yes makes a fault of it, no takes it away, small leaves a remark, and each claim of one shot has its own verdict", F == {k1: 2, k3: 1, k4: 1}, F)
t = orders()
ok("the order has what was seen, why it matters, the cure as a proposal and the picture", all(x in t for x in ("the square is not square", "Why it matters: one laughs", "only a proposal: draw it again", f"{k1}.jpg", f"[viewers {k1}]")) and "two mouths" not in t, t[:1500])
code, said = quiet(line.done, film)
t = (film / "out" / "line" / "report.md").read_text(encoding="utf-8")
ok("the report says who has watched, and when", code == 1 and "2 viewers in 1 round" in t and f"{len(S)} of {len(S)} shots were watched as they are now" in t, t[:1500])
A = json.loads((film / "accounts.json").read_text(encoding="utf-8"))["gates"]["viewers"]
ok("the accounts: four claims, two right, 150,000 tokens with the answer that was asked for again", [A[k] for k in ("looked", "named", "yes", "small", "no", "waits", "tokens")] == [len(S), 4, 1, 1, 1, 1, 150000] and worth.price(A) == 75000 and "1 claims wait" in worth.sentence(A), (A, worth.sentence(A)))
ok("and a row in the table", any(x.startswith("viewers") and "75,000" in x for x in worth.table({"viewers": A})))

# a shot that came in later is called 017b, and the accounts of all gates are asked for, also of those that look at storyboards
ours, t = (line.TABLES, cards.FORMS), (film / "shots.csv").read_text(encoding="utf-8")
line.TABLES, cards.FORMS = HERE.parent / "assets" / "stations", HERE.parent / "assets" / "forms"
(film / "shots.csv").write_text(t.replace("\n018,", "\n017b,"), encoding="utf-8")
code, said = quiet(line.worth_, [film])
ok("a shot called 017b stops nobody, and gates that need a storyboard are not asked about a film of which there is only the file", code == 0 and "viewers" in said and "\nparts " not in said, said[-600:])
(film / "shots.csv").write_text(t, encoding="utf-8")
line.TABLES, cards.FORMS = ours

Mm = material.Material(film)
Mm.shots()[0]["shot"], Mm.shots()[1]["shot"], Mm.shots()[2]["shot"] = "1-1", "1-2", "1-3"
got = []
quiet(lambda: got.extend(s["shot"] for s in viewers.chosen(Mm, ["1-1-1-2"])))
ok("a stretch of shots whose names have a dash", got == ["1-1", "1-2"], got)

print("The readers of faces")
code, said = quiet(viewers.make, film, ["faces"])
ok("nobody knows where the people are: it says what to do, and starts nothing", code == 2 and "who.py make" in said, said)
J, N = {}, {}
for i, (name, _, _, *_) in enumerate(S):                       # who.py has read it: ann everywhere, beside her in some shots somebody else
    x = 6 * (20 + 47 * i % 240) + 150
    J[f"{name}_048" if S[i][2] - S[i][1] > 48 else f"{name}_002"] = P = {"p1": {"box": [x - 220, 300, x + 220, 780], "hair_top": [x, 360], "chin": [x, 720], "wears": "a square", "seen": "front"}}
    if 10 <= i < 15 or 20 <= i < 23:
        P["p2"] = {**P["p1"], "wears": "ben's hat" if i < 15 else "cat's hat"}
(film / "joints.json").write_text(json.dumps(J))
code, said = quiet(viewers.make, film, ["faces"])
ok("nobody knows who is who: the same", code == 2 and "who.py names" in said, said)
N = {f"{k}-{p}: {q['wears']}": {"a": "ann", "b": "ben", "c": "cat"}[q["wears"][0]] for k, P in J.items() for p, q in P.items()}
(film / "names.json").write_text(json.dumps({"people": {"ann": "a square who looks for herself"}, "who": N}))
viewers.SHEET = 3, 6, 40                                       # so many shots for one reader
before_ = (film / "out" / "line" / "gates" / "viewers.json").read_text(), viewers.state(material.Material(film))
code, said = quiet(viewers.make, film, ["faces"])
V = {n: v for n, v in viewers.book(film)["views"].items() if not v["answered"]}
ok("pages for each person: two for ann, one for ben, and none for cat, who is there three times", code == 0 and [(v["who"], len(v["shots"])) for v in V.values()] == [("ann", 30), ("ann", 30), ("ben", 5)] and "fewer than 4 shots: cat" in said and "tokens for 3 readers" in said, (said, list(V)))
T = {n: (d / "tasks" / f"{n}.md").read_text(encoding="utf-8") for n in V}
ok("the words stand beside the faces, and who it is, and what is meant", all(x in T["faces-ann"] for x in ("- 001 (4.0 s). a square Said: ann: This is line 1.", "a square who looks for herself", "All squares are white on purpose.", "faces-ann-s02.jpg")) and "- 011 " in T["faces-ben"] and "- 010 " not in T["faces-ben"], T["faces-ben"][:1500])
F = {s["shot"]: a for s, a in viewers.portraits(material.Material(film), film / "film.mp4", [s for s in material.Material(film).shots() if s["shot"] in ("011", "012", "013")], who.faces(material.Material(film)))["ann"]}
light = lambda a: [float(a[70:100, k * viewers.SIDE + 70:k * viewers.SIDE + 98].mean()) for k in range(3)]
ok("the third moment is the last held picture, not the black after it", min(light(F["012"])) > 230, light(F["012"]))
ok("a head that has gone elsewhere is found again", min(light(F["013"])) > 230, light(F["013"]))
asked.clear()
plays["faces", "001"] = [says(claim("004", 95, 95, "a smile at bad news", 3))]
plays["faces", "011"] = [says(claim("012", 80, 90, "the same face as before"))]
quiet(viewers.run, film, ["face_model=calm"])
B = viewers.book(film)
ok("they are read by a model of their own, and each claim says whose face it is", {m for *_, m in asked} == {"calm"} and [B["claims"][k]["seen"] for k in ("004-1", "012-1")] == ["ann: a smile at bad news", "ben: the same face as before"], (asked, list(B["claims"])))
ok("the proof of a face does not show what comes behind the cut", viewers.moments(B["claims"]["004-1"]) == [first["004"] + k for k in (83, 87, 91, 95)], viewers.moments(B["claims"]["004-1"]))
code, said = quiet(viewers.make, film, ["faces"])
ok("no face is asked twice", code == 0 and "read all these faces" in said and all(v["answered"] for v in viewers.book(film)["views"].values()), said)
ok("nobody has watched the film because of that", (film / "out" / "line" / "gates" / "viewers.json").read_text() == before_[0] and viewers.state(material.Material(film))[:-1] == before_[1] and "faces of ann, ben" in viewers.state(material.Material(film))[-1], viewers.state(material.Material(film)))
code, said = quiet(viewers.show, film)
ok("they stand on the same list, with their proof", "004-1" in said and "oneface KEY" in said and (d / "proof" / "012-1.jpg").exists(), said[-600:])
code, more = quiet(line.verdict, film, ["oneface", "004-1", "yes"])
ok("a yes makes a fault of it", code == 0 and stand()[0].get("004-1") == 2 and stand()[0].get("012-1") == 1, (more, stand()[0]))
quiet(line.done, film)
A = json.loads((film / "accounts.json").read_text(encoding="utf-8"))["gates"]
ok("the accounts have a row for each of the two", [A["oneface"][k] for k in ("looked", "named", "yes", "waits", "tokens")] == [len(S) + 5, 2, 1, 1, 150000] and [A["viewers"][k] for k in ("looked", "named", "tokens")] == [len(S), 4, 150000], A)
asked.clear()

print("The second round")
code, said = quiet(viewers.make, film, ["again"])
V = viewers.book(film)["views"]
two = [n for n, v in V.items() if v["round"] == 2]
ok("no reader of faces is taken for a viewer", not any(n.startswith("faces") for n in two), two)
ok("the same parts for other viewers, who hear nothing of the first", code == 0 and [V[n]["shots"] for n in two] == [V[n]["shots"] for n in (n1, n2)] and not any("not square" in (d / "tasks" / f"{n}.md").read_text() or "second round" in (d / "tasks" / f"{n}.md").read_text() for n in two), said)
plays["r2", Q[0][0]["shot"]] = [says(claim(a, 30, 50, "this square leans"), claim(Q[0][9]["shot"], 5, 9, "a crooked door"))]
plays["r2", Q[1][0]["shot"]] = [None]
code, said = quiet(viewers.run, film, [])
ok("a viewer who writes nothing is named and not asked again by itself", code == 1 and "NO ANSWER" in said and [n for n, *_ in asked].count(two[1]) == 1, said)
plays["r2", Q[1][0]["shot"]] = [says()]
quiet(viewers.run, film, [])
code, said = quiet(viewers.show, film)
# the first round: four claims, one turned down. The second: two, one of them on the same pictures. 3 x 2 / 1 = 6, and 4 of them are known
ok("the list counts what both have named, and what is still unseen", "1 of the 2 claims of the last round are the same as one of the 3 from before" in said and "about 6 faults" in said and "about 2 are still unseen" in said and f"(the same as {k1}?)" in said, said[-900:])
F, *_ = stand()
ok("both stay on the list until you say that they are the same", f"{a}-3" in F)
quiet(viewers.same, film, f"{a}-3", k1)
F, *_ = stand()
ok("then one stands for both", f"{a}-3" not in F and F[k1] == 2, F)
quiet(viewers.same, film, f"{a}-3", k1, True)
ok("or they are two", f"{a}-3" in stand()[0] and "none of the 3 from before" in quiet(viewers.show, film)[1])
k5 = f"{Q[0][9]['shot']}-1"
quiet(line.verdict, film, ["viewers", k5, "yes"]), quiet(viewers.same, film, k5, k3)
ok("a yes about the one that goes holds for the one that stays", stand()[0].get(k3) == 2, stand()[0])
code, said = quiet(viewers.same, film, k3, k2)
ok("a yes and a no are not the same", code == 2 and "First the same verdict" in said, said)

print("Two at once")
said = []


def watched(d, name, prompt, s):
    if len(said) < 2:
        said.append(())
        said[-1] = quiet(viewers.make, film, ["again"]), quiet(viewers.run, film, [])
    return viewer(d, name, prompt, s)


viewers.ask = watched
quiet(viewers.make, film, ["again"])
code, more = quiet(viewers.run, film, [])
ok("while viewers watch, nobody makes other pages and nobody sends a second viewer", code == 0 and said and all(x[0] == 2 for q in said for x in q) and all(v["answered"] for v in viewers.book(film)["views"].values()), (more, said))
viewers.ask = viewer

print("A shot is repaired")
shoot({a})
F, open_, M, *_ = stand()
ok("its claims are gone, the others stay, and nothing is open", not any(k.startswith(a) for k in F) and k3 in F and not open_, (F, open_))
ok("the report names it", f"Changed since somebody watched them: 1: {a}" in "\n".join(viewers.state(M)), viewers.state(M))
code, said = quiet(viewers.make, film, [])
new = [n for n, v in viewers.book(film)["views"].items() if not v["answered"]]
ok("only the part with this shot is made for a new viewer", len(new) == 1 and a in viewers.book(film)["views"][new[0]]["shots"], (new, said))
code, said = quiet(viewers.make, film, ["faces"])
again = {n: v for n, v in viewers.book(film)["views"].items() if not v["answered"] and "who" in v}
ok("and of the faces only the one in this shot, beside the page that waits for its viewer", [v["shots"] for v in again.values()] == [[a]] and new[0] in viewers.book(film)["views"], (said, again))
shutil.which = lambda n, *a, **k: None if n == "claude" else which(n, *a, **k)
code, said = quiet(viewers.run, film, [])
ok("without the program claude the pages are printed for helpers of your own", code == 2 and str(d / "tasks" / f"{new[0]}.md") in said, said)

print("A film of this skill")
own = work / "own"
shutil.copytree(HERE.parent / "assets" / "example-film", own)
code, said = quiet(viewers.make, own, [])
V = list(viewers.book(own)["views"].values())
ok("its print is watched", code == 0 and len(V) == 1 and ".mp4" in viewers.book(own)["movie"], said)
old = {s["shot"] for s in material.Material(own).shots() if not line.shown(material.Material(own), s["shot"])}
ok("what the print shows otherwise than the drawings is named, and does not count as watched", {s for s, p in V[0]["prints"].items() if p == "an older drawing"} == old and all(s in said for s in old), (old, said))
for f in (own / "out").glob("*.mp4"):
    f.unlink()
code, said = quiet(viewers.make, own, [])
ok("no print: it says so and stops", code == 2 and "no print" in said, said)
print("ALL GOOD" if not bad else f"{bad} BAD")
shutil.rmtree(work)
sys.exit(bool(bad))
