#!/usr/bin/env python3
"""Tests the fault library: are the cards whole, does the search find them, and does every answer stay small when the library grows?

  selftest_faults.py          about 40 seconds. Needs numpy and opencv, like filmcheck.py, and what the drawing kit needs to measure the pictures. Nothing stays behind."""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import csv
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
sys.path.insert(0, str(HERE))
import faults as F
import cv2
import numpy as np

CARD, PICTURE, SIDES, PAGE = 2500, 200_000, (1100, 800), 20_000   # the limits: characters, bytes, pixels, characters
bad = []

# What people really say, and the cards that are right. Written down before the search was built.
SAID = """
find | her hand looks like a bear paw | hand-paw
before | he gets up from the sofa | body-lift
before | two people shake hands | hand-thumb-wrong-side hand-palm-or-back hand-wrong-hand
before | the guard walks past | body-no-steps body-feet-slide
before | she drinks | face-drinks-closed
before | typing on a keyboard | hand-stiff-press
find | arm comes out of nowhere | hand-from-nowhere
before | the waiter glides in | body-no-steps body-stiff-slide
find | the thumb has a line | hand-thumb-stuck-on
find | the shoulder seems tacked on, like the socket got taped on | shoulder-two-humps
find | he is turned but his shoulders are too wide | far-shoulder-too-far
find | the hand suddenly shows its other side | hand-swapped
find | her wrist is much too thick | heavy-wrist
find | she blinks but the mirror does not | mirror-does-not-blink
before | she looks at herself in the mirror | mirror-does-not-blink
before | he turns three quarters to his neighbour | far-shoulder-too-far
find | table too high | body-shelf
before | man on a horse | body-stiff-rider
find | a hand holds a glass, it looks odd | hand-no-thumb hand-lies-not-holds hand-through-things hand-paw
before | I am about to draw somebody getting up from a chair | body-lift
find | elbow bends the wrong way | arm-elbow-backwards
find | her fingers look like sausages | hand-sausages
find | he's sitting like a little kid behind the desk | body-shelf
find | whole figure slides over like cardboard | body-stiff-slide
find | they just get larger when they come nearer | body-only-bigger
before | she takes the glass from his hand | thing-in-air hand-through-things hand-lies-not-holds
find | voices sound whispery and too close | voice-whisper
find | hand floating next to the cup, not touching | hand-hovers
find | finger pushes the button but stays straight | hand-stiff-press
before | he presses the elevator button | hand-stiff-press
find | the arm gets longer halfway | arm-grows
find | arm like a rubber hose, no elbow | arm-hose
find | his head flips to the other side | face-flips
before | she turns her head to look at the door | face-flips
find | flickering picture | light-flicker
before | he sits down at the table with a glass | body-lift
find | nobody else at the table moves while he talks | body-frozen body-no-reaction
find | he pats her shoulder and she doesnt notice | body-no-reaction
find | the cup is gone after the cut | cut-thing-changes thing-vanishes
find | after the cut they have swapped sides | cut-sides-swap
find | the wrist is twistd too far | hand-wrist-twist
find | she has three arms | arm-third
find | hand goes right through the window pane | hand-through-things
find | the hand covers the title on the letter | hand-covers
find | his feet are skating on the floor | body-feet-slide
find | looks like a sticker on the background | look-sticker
find | lines are wobbling although nothing moves | look-shimmer
find | the checker said ok but it had crashed | check-read-nothing
before | a woman in a car waves | arm-poles body-stiff-rider
before | he puts his arm around her | arm-round-shoulder
before | a guy throws a punch | move-no-weight move-shake-strobes
find | eyes dont look at the same thing | face-eyes-miss
find | lips keep moving when noone talks | face-lips-loop
find | one thing appears for a single frame | thing-one-drawing
before | an octopus waves its tentacle | arm-tentacle-folds
find | the artist says its on purpose | check-called-intended
find | the clock strikes too early, before the picture | sound-too-early
"""


def check(ok, text):
    if not ok:
        bad.append(text)
        print("  FAILED: " + text)


def run(*args, home=None, code=None):
    """One command, as somebody would type it: (what it printed, its exit code, seconds of work). Work, not waiting: other programs on this computer do not count."""
    spent = lambda: sum(os.times()[2:4])
    t = spent()
    r = subprocess.run([sys.executable, "-B", str(HERE / "faults.py"), *map(str, args)], capture_output=True, text=True, env=dict(os.environ, FAULTS_DIR=str(home or F.HOME)))
    if r.stderr or code is not None and r.returncode != code:
        check(False, f"{' '.join(map(str, args))[:90]}: ends with {r.returncode}. {(r.stderr or r.stdout)[-300:]}")
    return r.stdout, r.returncode, spent() - t


def small(out, lines, wide=F.WIDE, name=""):
    """An answer within its limits, whose last line says what it cost."""
    rows = out.rstrip("\n").split("\n")
    check(len(rows) <= lines + 1, f"{name}: {len(rows)} lines, not more than {lines} and the last one are allowed")
    check(max(map(len, rows[:-1] or [""])) <= wide, f"{name}: a line of {max(map(len, rows))} characters")
    check(re.match(r"\(about \d+ tokens\. ", rows[-1]) and len(rows[-1]) < 420, f"{name}: the last line does not say what it cost and what comes next")


def look_at_cards():
    ids = set()
    commands = set(re.findall(r"^  filmcheck\.py (\w+)", (HERE / "filmcheck.py").read_text(), re.M))
    for p in sorted((F.HOME / "cards").glob("*.md")):
        t, c = p.read_text(encoding="utf-8"), F.read_card(p)
        ids.add(c["id"])
        check(t.startswith(f"# {p.stem} | "), f"{p.name}: the first line has to be '# {p.stem} | short name'")
        check(re.fullmatch(r"[a-z]+(-[a-z]+)+", p.stem) and c["group"] in F.GROUPS, f"{p.name}: id or group is not in the pattern")
        check(all(c[f].strip() for f in F.FIELDS), f"{p.name}: empty or missing: {', '.join(f for f in F.FIELDS if not c[f].strip())}")
        check(len(t) <= CARD, f"{p.name}: {len(t)} characters, at most {CARD}")
        check(len(c["title"]) <= 70, f"{p.name}: the short name is too long for a list")
        check(all(q.rstrip().endswith("?") for q in c["asks"]), f"{p.name}: 'ask' is not a question")
        check(not F.gist(c["do"]).endswith("...") and not F.short(c["looks"], F.WIDE - 10).endswith("..."), f"{p.name}: the first sentence of 'do' or 'looks' does not fit into one line")
        check(not re.search(r"/Users/|/home/|[A-Z]:\\|[\u2013\u2014]", t), f"{p.name}: a path of one computer, or a long dash")
        for w in re.findall(r"filmcheck\.py (\w+)", t):
            check(w in commands, f"{p.name}: there is no 'filmcheck.py {w}'")
    texts = {q.name: q.read_text(encoding="utf-8") for q in [*(F.HOME / "cards").glob("*.md"), *(SKILL / "references").glob("*.md"), *(SKILL / "references" / "archive").glob("*.md"), *(SKILL / "systems").glob("*.md"), SKILL / "SKILL.md"] if q.is_file()}
    heads = "|".join(sorted({i.split("-")[0] for i in ids}))
    for name, t in texts.items():
        for i in re.findall(rf"(?:show |\(|\d )((?:{heads})-[a-z]+(?:-[a-z]+)*)(?=[`) ,.\n])", t):
            check(i in ids or i in ("hand-drawn",), f"{name}: names the card '{i}', which does not exist")
        for f in re.findall(r"\b((?:references|assets)/[\w/.-]+\.(?:md|py|png|jpg))", t):
            check((SKILL / f).exists() or "ID" in f, f"{name}: names the file '{f}', which does not exist")
    for name in ("faults.md", "arms-and-hands.md"):
        check(len(texts[name]) <= PAGE, f"{name}: {len(texts[name])} characters, at most {PAGE}")
    order = (F.HOME / "cards" / "_order.txt").read_text().split()
    check(set(order) <= ids and len(order) == len(set(order)), f"_order.txt names cards twice, or cards that do not exist: {sorted(set(order) - ids)}")
    pics = [p for p in (F.HOME / "pictures").glob("*") if not p.name.startswith(".")]
    for p in pics:
        w, h = F.jpeg_size(p)
        check(p.stem in ids and p.suffix == ".jpg", f"{p.name}: a picture without a card")
        check(0 < w <= SIDES[0] and 0 < h <= SIDES[1] and p.stat().st_size <= PICTURE, f"{p.name}: {w} x {h}, {p.stat().st_size} bytes is over the limit")
        check(F.halves(p, cv2, np) is not None, f"{p.name}: the exam cannot find the red and the green corner mark")
    return ids, len(pics)


def search_well(ids):
    hits, rows = 0, [r.split(" | ") for r in SAID.strip().split("\n")]
    for how, text, want in rows:
        got = [c["id"] for _, c in F.search(text, F.cards(), getattr(F, how.upper()))][:3]
        hits += bool(set(got) & set(want.split()))
        check(set(want.split()) <= ids, f"the test names a card that does not exist: {want}")
    check(hits >= .94 * len(rows), f"only {hits} of {len(rows)} sentences find their card among the first three")
    for c in F.cards():                                        # the shortcut in words() must never change what comes out
        for line in (c["title"], c["looks"], c["when"], c["words"], c["do"]):
            slow = " " + line.lower() + " "
            for _, pattern, new in F.PHRASES:
                slow = pattern.sub(new, slow)
            check(re.findall(r"[a-z]+|\d+", slow) == F.words(line), f"{c['id']}: a pattern of PHRASES is skipped where it fits: {line[:60]}")
    lost = [c["id"] for c in F.cards() if c["id"] not in [x["id"] for _, x in F.search(c["title"], F.cards(), F.FIND)][:3]]
    check(not lost, f"cards that are not found by their own short name: {lost}")
    return hits, len(rows)


def invent(home, n=1000):
    """The library, and n cards of nonsense that look like cards."""
    rng = random.Random(5)
    syllables = "ba ko li mu re sa ti vo ne du fi go ha je pla sto kri bru gle".split()
    word = lambda: "".join(rng.choice(syllables) for _ in range(rng.randint(2, 3)))
    real = [w for c in F.cards() for w in c["looks"].split()]
    text = lambda k: " ".join(rng.choice(real) if rng.random() < .25 else word() for _ in range(k))
    shutil.copytree(F.HOME / "cards", home / "cards")
    (home / "pictures").mkdir()
    for i in range(n):
        g = ["hands", "bodies", "things", f"group{i % 60}"][i % 4]
        name = f"zz-{word()}-{word()}{'x' * (i % 7)}-{''.join(chr(97 + int(d)) for d in str(i))}"
        (home / "cards" / f"{name}.md").write_text(f"# {name} | {text(9)}\ngroup: {g}\nlooks: {text(60)}\nwhen: {text(30)}\nwords: {text(20)}\nwhy: {text(30)}\ndo: {text(12)}. {text(120)}\nask: {text(50)}?\nask: {text(9)}?\ncheck: eyes only\n")


def grow(home):
    slow = 0
    limits = [(("before", "she takes the glass from his hand"), 12), (("find", "her hand looks like a bear paw"), 12), (("find", "hte thmub is stcuk on, wierd lnie across it and sombody elses arm in front of the whole pictuer"), 12),
              (("list",), 24), (("list", "hands"), 24), (("list", "bodies", "page=3"), 24), (("ask", "hands", "bodies", "n=20"), 20), (("ask", "arms"), 8), ((), 12), (("show", "hand-pow"), 1)]
    for args, lines in limits:
        runs = [run(*args, home=home)]
        while runs[-1][2] > 1 and len(runs) < 4:               # a busy machine gets another chance
            runs.append(run(*args, home=home))
        slow = max(slow, min(r[2] for r in runs))
        check(min(r[2] for r in runs) <= 1, f"{' '.join(args)[:50]}: {min(r[2] for r in runs):.1f} seconds with 1,000 more cards")
        small(runs[0][0], lines, 200 if args else 999, " ".join(args)[:50] or "no command") if args else check(runs[0][0].count("\n") <= 12, "the help is longer than 12 lines")
    hand = run("find", "her hand looks like a bear paw", home=home)[0]
    check(hand.startswith("hand-paw"), "with 1,000 more cards the right one is not the first any more")
    return slow


def plates(home, ids):
    """Plates as the artist draws them. Bad has a disc, good has a square, so that the test can see which half it got."""
    for k, i in enumerate(ids):
        a = np.full((400, 700, 3), 225, np.uint8)
        below = k % 3 == 2
        B, G = (a[:200], a[200:]) if below else (a[:, :350], a[:, 350:])
        cv2.circle(B, (B.shape[1] // 2, B.shape[0] // 2), 50, (60, 60, 60), -1)
        cv2.rectangle(G, (G.shape[1] // 2 - 50, G.shape[0] // 2 - 50), (G.shape[1] // 2 + 50, G.shape[0] // 2 + 50), (60, 60, 60), -1)
        B[4:18, 4:18], G[4:18, slice(4, 18) if k % 2 else slice(-18, -4)] = (40, 40, 210), (70, 160, 40)      # the same corner, or the outer ones
        cv2.imwrite(str(home / "pictures" / f"{i}.jpg"), a, [cv2.IMWRITE_JPEG_QUALITY, 85])


def good_halves():
    """The right half of each picture must not teach a fault itself: arms with a stub for a forearm, wrists bent by 90 degrees, feet that hang in the air. It was needed: twelve of them did."""
    r = subprocess.run([sys.executable, "-B", str(F.HOME / "draw" / "plates.py"), "measure"], capture_output=True, text=True)
    if "ModuleNotFoundError" in r.stderr:
        return "not measured: " + r.stderr.strip().split("\n")[-1].split(": ", 1)[-1] + " (the drawing kit needs it)"
    said = r.stdout.strip().split("\n")
    check(r.returncode == 0, "a good half shows a fault: " + ("; ".join(said[:-1]) or r.stderr[-300:]))
    return said[-1]


def film(path):
    out = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 24, (320, 180))
    for f in range(48):
        a = np.full((180, 320, 3), 200, np.uint8)
        cv2.circle(a, (40 + 5 * f, 90), 25, (60, 60, 170), -1)
        out.write(a)
    out.release()


def exams(tmp, home):
    ids = ["hand-paw", "hand-no-thumb", "hand-hovers", "arm-hose", "arm-grows", "body-lift", "body-shelf", "body-no-steps"]
    plates(home, ids)
    out, _, _ = run("show", "hand-paw", home=home, code=0)
    check("700 x 400" in out and str(home / "pictures" / "hand-paw.jpg") in out, "show does not name the picture and its size")
    out, _, _ = run("exam", tmp / "ex", "n=8", "seed=3", home=home, code=0)
    small(out, 6, 900, "exam")
    key = list(csv.DictReader(open(tmp / "ex-key" / "key.csv")))
    check(len(key) == 8 and sum(r["fault"] == "yes" for r in key) == 4, f"the exam is not half and half: {len(key)}")
    check(len({r["kind"] for r in key}) == len(key), "both halves of one plate are in the same exam")
    check(not any("key" in p.name for p in (tmp / "ex").iterdir()), "the key lies beside the pictures")
    for r in key:
        a = cv2.imread(str(tmp / "ex" / f"{int(r['number']):03d}.jpg"))
        dark = (a.max(2) < 95).sum()                            # a square is larger than a disc
        check((dark > 8900) == (r["fault"] == "no"), f"the key says {r['fault']} for a picture that shows the other half")
        s = cv2.cvtColor(a, cv2.COLOR_BGR2HSV)[..., 1]
        check((s > 90).sum() < 5, "a coloured mark is still in the picture and gives the answer away")
    for name, said, want in (("right", lambda r: r["fault"], "Found 4 of 4 faults. 0 false alarms on 4"), ("all yes", lambda r: "yes", "Found 4 of 4 faults. 4 false alarms on 4"), ("all no", lambda r: "no", "Found 0 of 4 faults. 0 false alarms on 4")):
        (tmp / "a.csv").write_text("number,wrong?,what\n" + "".join(f"{r['number']},{said(r)},because\n" for r in key))
        out, _, _ = run("mark", tmp / "ex", tmp / "a.csv", home=home, code=0)
        small(out, 12, 600, "mark")
        check(out.startswith(want), f"mark, {name}: {out[:80]}")
    check("not empty" in run("exam", tmp / "ex", home=home, code=2)[0], "an old exam is overwritten")
    check("Afterwards" in run("exam", tmp / "ex2", "group=arms", home=home, code=0)[0], "an exam of one group does not work")


def library(tmp, home):
    film(tmp / "film.mp4")
    lib = tmp / "lib"
    check("no cases.csv" in run("stats", f"lib={lib}", code=2)[0], "stats: a wrong path is not named")
    check("no cases.csv" in run("find", "paw", f"lib={lib}", code=2)[0], "find: a wrong path is not named")
    lib.mkdir()
    (lib / "cases.csv").write_text(",".join(F.COLUMNS) + "\n")
    check("is empty" in run("stats", f"lib={lib}", code=2)[0], "stats: an empty library is not named")
    out, _, _ = run("add", f"lib={lib}", tmp / "film.mp4", "4-30", "body-stiff-slide", "the postman, with a comma, floats past the zeppelin", "walk", "by=client", "grade=3", code=0)
    small(out, 1, 900, "add")
    run("add", f"lib={lib}", tmp / "film.mp4", "12", "hand-paw", "a paw", "a fist", "by=reader", "box=40,40,160,90", code=0)
    run("add", f"lib={lib}", tmp / "film.mp4", "20", "fine", "nothing", "", "by=reader", code=0)
    rows = list(csv.DictReader(open(lib / "cases.csv")))
    check([r["id"] for r in rows] == ["c0001", "c0002", "c0003"] and list(rows[0]) == F.COLUMNS and rows[0]["what is wrong"].startswith("the postman, with") and rows[0]["last"] == "30", f"add wrote something else: {rows[:1]}")
    a = cv2.imread(str(lib / "pictures" / "c0001.jpg"))
    disc = cv2.connectedComponents(((a[..., 2].astype(int) - a[..., 0]) > 60).astype(np.uint8))[0] - 1
    check(disc == 4, f"the picture of a case should show 4 moments, it shows {disc}")
    for args, why in (((tmp / "film.mp4", "40-90", "hand-paw", "x", "y", "by=me"), "frames"), ((tmp / "film.mp4", "4", "hand-pow", "x", "y", "by=me"), "hand-paw"), ((tmp / "nofilm.mp4", "4", "hand-paw", "x", "y", "by=me"), "no file"), ((tmp / "film.mp4", "4", "hand-paw", "x", "y"), "who found it")):
        check(why in run("add", f"lib={lib}", *args, code=2)[0], f"add does not say what is wrong: {why}")
    check(len(list(csv.DictReader(open(lib / "cases.csv")))) == 3, "a refused case was written all the same")
    check("c0001" in run("find", "a zeppelin and a postman", f"lib={lib}", code=0)[0], "find does not look into lib=")
    out = run("show", "c0001", f"lib={lib}", code=0)[0]
    check("zeppelin" in out and "c0001.jpg" in out and "show body-stiff-slide" in out, "show does not work for a case")
    out = run("stats", f"lib={lib}", code=0)[0]
    check("2 cases, 2 kinds" in out and "Only the client found: body-stiff-slide." in out, f"stats: {out}")
    with open(lib / "cases.csv", "a", newline="") as fh:
        w = csv.writer(fh)
        for i in range(3000):
            w.writerow([f"x{i}", 1, 2, "1-2", f"kind-{i % 200}", "", "", "a long story " * 40, "do it " * 40, 3, f"finder{i % 40}", "", "", ""])
    for args, lines in ((("stats",), 20), (("find", "a long story about a zeppelin"), 12), (("before", "the postman walks"), 12)):
        out, _, t = min((run(*args, f"lib={lib}", home=home) for _ in range(3)), key=lambda r: r[2])
        small(out, lines, 420, args[0] + " with 3,000 cases")
        check(t < 1.5, f"{args[0]} takes {t:.1f} seconds with 3,000 cases")


def main():
    t0 = time.time()
    with tempfile.TemporaryDirectory(prefix="faults-") as d:
        tmp = Path(d)
        ids, pics = look_at_cards()
        print(f"cards      {len(ids)} cards, {pics} pictures")
        print(f"pictures   {good_halves()}")
        hits, n = search_well(ids)
        print(f"search     {hits} of {n} sentences find their card among the first three")
        for i in sorted(ids)[::9]:
            out = run("show", i, code=0)[0]
            check(("no picture yet" in out) != (F.HOME / "pictures" / f"{i}.jpg").is_file() and re.search(r"\(about \d+ tokens", out), f"show {i}: says nothing about its picture or its cost")
        out, _, _ = run("show", "hand-pow", code=1)
        check("hand-paw" in out, "show of a wrong id does not name the nearest one")
        check("list" in run("find", "xylqzt", code=1)[0], "find has nothing, and does not say what to try")
        for args in (("paint",), ("find",), ("ask", "elephants"), ("list", "elephants"), ("find", "paw", "colour=red"), ("mark", tmp / "no", tmp / "no.csv")):
            check(run(*args, code=2)[0].startswith("CANNOT RUN: "), f"{args[0]}: a wrong command is not named")
        (tmp / "empty").mkdir()
        check("no cards" in run("find", "paw", home=tmp / "empty", code=2)[0], "an empty library is not named")
        print("answers    ok" if not bad else "answers    see above")
        home = tmp / "many"
        home.mkdir()
        invent(home)
        print(f"1,000 more the slowest answer took {grow(home):.2f} seconds")
        exams(tmp, home)
        print("exam, mark done")
        library(tmp, home)
        print("add, stats done")
    print(f"{'FAILED: ' + str(len(bad)) + ' things' if bad else 'ALL GOOD'}, {time.time() - t0:.0f} seconds")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
