#!/usr/bin/env python3
"""How sharp are the eyes (sharp.py), and who was never asked (gate "unasked"). Draws small people, a program answers in the place of the checkers. Under a minute, calls no
model, costs nothing."""
if __name__ == "__main__":
    import right_python; right_python.go()
import contextlib
import csv
import io
import json
import re
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cards
import line
import selftest_swarm as people
import sharp
import swarm
from material import read

bad = []


def ok(what, yes, more=""):
    if not yes:
        bad.append(what)
    print(f"{'  good' if yes else '  BAD '}  {what}" + (f"   {str(more)[:900]}" if not yes else ""), flush=True)


def quiet(f, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()) as h:
        code = f(*a, **k)
    return code, h.getvalue()


def arms(d, many):
    """A folder of the swarm with so many people of two arms"""
    J, names = {}, [f"p{k}" for k in range(many)]
    d.mkdir()
    for n in names:
        k = 9 * len(J)                                         # each a drawing of its own: one that is the same is asked once
        J[n] = people.picture(d / f"{n}.png", ("ann", 450, (60, 60, 200), dict(right=((-70, 130), (-20 - k, 210), (30 - k, 240)), left=((70 + k, 130), (60, 235), (55, 285)))))
    f = d / "film"
    quiet(swarm.main, ["new", str(f), *(str(d / f"{n}.png") for n in names)])
    swarm.write_rows(f, [dict(zip(swarm.COLUMNS, [n, "ann", "somebody", 290, 20, 610, 560, "front", 24])) for n in names])
    (f / "joints.json").write_text(json.dumps(J))
    code, said = quiet(swarm.main, ["make", str(f)])
    return f, said


def answer(d, finds):
    """Answers every page: a planted arm gets the worst letter if this pair of eyes finds it"""
    C = {f"{c['key']}-arm": c["truth"] for c in sharp.controls(d)}
    for page in (d / "tasks").glob("r*.md"):
        A = {}
        for k in re.findall(r"^- (\S+): /", page.read_text(encoding="utf-8"), re.M):
            A[k] = ["seen"]
            for n, q in enumerate(swarm.FORM[k.rsplit("-", 1)[1]]["ask"]):
                heavy = [i for i, (_, w) in enumerate(q["answers"]) if w >= 2]
                fine = next((i for i, (x, w) in enumerate(q["answers"]) if w == 0 and x != "cannot tell"), 0)
                A[k].append(chr(65 + (heavy[0] if heavy and finds and C.get(k, "same") != "same" else fine)))
        (d / "answers").mkdir(exist_ok=True)
        (d / "answers" / f"{page.stem}.json").write_text(json.dumps(A))


with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp).resolve()
    print("Arms, hands and necks")
    d, said = arms(tmp / "many", 6)
    C = sharp.controls(d)
    pages = "\n".join(p.read_text(encoding="utf-8") for p in (d / "tasks").glob("r*.md"))
    ok("a round of twelve arms holds one of them twice and three with a planted fault", sorted(c["truth"] for c in C) == ["cuff", "same", "sleeve", "sleeve"], [c["truth"] for c in C])
    ok("  they lie on the pages, and no page says which they are", all(f"{c['key']}-arm" in pages for c in C) and not re.search(r"plant|twin|truth|sleeve lost|control", pages.partition("## Pictures")[2].replace(str(d), ""), re.I))
    ok("  and they are not in the book of the film", not {c["key"] for c in C} & {b["key"] for b in read(d / "asked.json")})
    good = next(c for c in C if c["truth"] == "same")
    ok("  the twin is the same picture", (cv2.imread(str(d / "cuts" / good["file"])) == cv2.imread(str(d / "cuts" / f"r1-{good['of']}-arm.jpg"))).mean() > .8 if (d / "cuts" / f"r1-{good['of']}-arm.jpg").exists() else True)
    im = cv2.imread(str(tmp / "many" / "p0.png"))
    a = people.person(im.copy(), 450, (60, 60, 200))
    s, w = (np.array(a["left"][k], int) for k in ("elbow", "wrist"))
    red = lambda i, p: int(i[p[1] - 4:p[1] + 5, p[0] - 4:p[0] + 5].reshape(-1, 3).mean(0) @ [-1, 0, 1])
    lost, off = sharp.plant(im, a, "left", "sleeve"), sharp.plant(im, a, "left", "cuff")
    hand = (np.array(a["left"]["wrist"]) + a["left"]["tips"]) // 2
    ok("  planted: the sleeve is gone at the elbow, the hand is still there", red(im, s) > 60 and red(lost, s) < 40 and np.abs(lost[hand[1] + 10, hand[0]].astype(int) - im[hand[1] + 10, hand[0]]).max() < 40, (red(im, s), red(lost, s)))
    ok("  planted: the hand has left its cuff, the sleeve stays", np.abs(off[hand[1], hand[0]].astype(int) - im[hand[1], hand[0]]).max() > 20 and red(off, s) > 60)
    answer(d, True)
    code, said = quiet(swarm.main, ["judge", str(d)])
    ok("eyes that find them all: the judge says 3 of 3, and that the twins were judged alike", "3 of 3 planted faults found" in said and "1 of 1 identical pictures judged alike" in said and "LOOK How sharp" not in said, said)
    rows = list(csv.DictReader(open(d / "faults.csv", encoding="utf-8")))
    ok("  not one planted fault is in the list of the film", not any(r.get("verdict", "").startswith("FAULT") for r in rows) and not {c["picture"] + "x" for c in C} & {r["picture"] for r in rows} and "FAULT" not in " ".join(str(v) for r in rows for v in r.values()), rows[:3])
    answer(d, False)
    code, said = quiet(swarm.main, ["judge", str(d)])
    ok("eyes that find none: LOOK, \"nothing found\" says little", "LOOK How sharp these eyes are: 0 of 3" in said and "says little" in said, said)
    few, _ = arms(tmp / "few", 3)
    ok("a round of six arms is a repair and holds none", sharp.controls(few) == [])

    print("Narrow questions")
    d = tmp / "ask"
    (d / "cuts").mkdir(parents=True)

    def one(k, value):
        f = d / "cuts" / f"{k}.png"
        cv2.imwrite(str(f), np.full((90, 120, 3), value, np.uint8))
        return {"key": k, "id": f"q-{k}", "piece": k, "file": str(f), "pages": [], "print": k}
    exam = SimpleNamespace(planted=lambda there: [(one("bad1", 9), {"q": "B"}), (one("bad2", 9), {"q": "B"}), (one("bad3", 9), {"q": "B"}), (one("fine", 200), {"q": ""})])
    was, cards.program = cards.program, lambda n: exam
    mine, F = [one(f"c{k}", 90 + k) for k in range(9)], {"q": {"ask": [{"id": "q", "answers": [["well", 0, ""], ["wrong", 2, "wrong"]]}]}}
    names = cards.with_controls(d, F, [("q", "q-r1-a1", list(mine))], 1)
    got = [c for c in names[0][2] if "truth" in c]
    ok("nine new cards of a question get two planted ones out of its exam and one twin", len(names[0][2]) == 12 and sorted(str(c["truth"]) for c in got) == ["same"] + ["{'q': 'B'}"] * 2 and not any(c["key"] == "fine" for c in got), got)
    ok("  under names of their own that say nothing", len({c["id"] for c in names[0][2]}) == 12 and all(re.fullmatch(r"q-\w{6}", c["id"]) for c in got), [c["id"] for c in got])
    ok("few cards, a question for the ears, or one that has to be asked again: none", all(len(cards.with_controls(d, G, [("q", n, list(mine[:k]))], 1)[0][2]) == k for G, n, k in ((F, "q-r1-a1", 7), ({"q": {**F["q"], "ear": True}}, "q-r1-a1", 9), (F, "q-r2-x1", 9))))
    exam.planted = lambda there: 1 / 0
    ok("an exam that cannot be made costs the question nothing", len(quiet(cards.with_controls, tmp / "few", F, [("q", "q-r1-a1", list(mine))], 1)[0][0][2]) == 9)
    cards.program = was
    for c in got:
        c["pages"] = ["q-r1-a1"]
    sharp.keep(d, got)
    (d / "answers").mkdir()
    (d / "answers" / "q-r1-a1.json").write_text(json.dumps({c["id"]: ["x", "B" if c.get("truth", "same") != "same" and c is not got[0] else "A"] for c in names[0][2]}))
    book = {"q": {c["key"]: c for c in mine}}
    q = cards.sharpness(d, F, book)
    ok("  what was found of them is counted", q["planted"] == 2 and q["found"] == sum(c["truth"] != "same" and c is not got[0] for c in got) and (q["twins"], q["same"]) == (1, 1), q)

    exam.planted = lambda there: [(one(f"hint{k}", 9), {"q": [1]}) for k in range(3)]
    soft, d2 = {"q": {"ask": [{"id": "q", "answers": [["well", 0, ""], ["too much", 1, "a hint"]]}]}}, tmp / "soft"
    (d2 / "cuts").mkdir(parents=True)
    (d2 / "answers").mkdir()
    cards.program = lambda n: exam
    names = quiet(cards.with_controls, d2, soft, [("q", "q-r1-a1", list(mine))], 1)[0]
    cards.program = was
    held = [c for c in names[0][2] if "truth" in c]
    for c in held:
        c["pages"] = ["q-r1-a1"]
    sharp.keep(d2, held)
    (d2 / "answers" / "q-r1-a1.json").write_text(json.dumps({c["id"]: ["x", "AB"[c.get("truth", "same") != "same"]] for c in names[0][2]}))
    q = cards.sharpness(d2, soft, book)
    ok("  a question whose fault is only a hint: whoever gives the right answer of its exam has found it", (q["planted"], q["found"]) == (2, 2), q)

    print("The three numbers")
    t = sharp.sentence(200, 3, dict(planted=12, found=9, twins=4, same=4), 5, 40, ["007"])
    ok("always all three together", all(x in t for x in ("1.5 per 100", "planted faults found: 9 of 12", "nobody was asked about: 5 of 40", "not one question: shot 007")), t)
    t = sharp.sentence(0, 0, sharp.sums([]), 2, 2)
    ok("  also when nobody has looked: \"not known\" and not nothing", t.count("not known") == 2 and "2 of 2" in t, t)

    print("Nobody was asked")
    import gates.unasked as unasked
    P = {s: SimpleNamespace(key=s, shots=[s]) for s in ("001", "002", "003")}
    M = SimpleNamespace(pieces=lambda per, shots=(): [SimpleNamespace(key=f"{s}-ann", shots=[s], about={"who": "ann"}) for s in ("001", "002") if not shots or s in shots])
    was = line.asked_in, line.asks_arms
    line.asks_arms = lambda M: True
    line.asked_in = lambda M: {"been": {"001-ann", "002-ann"}, "asked": {"001-ann"}, "shots": {"001"}, "any": True}
    R = unasked.look(M, list(P.values()))
    ok("a shot with somebody in it and not one question is named, as a hint; one that was asked about, or without people, is not", list(R) == ["002"] and R["002"]["weight"] == 1 and "not a pass" in R["002"]["say"], R)
    line.asked_in = lambda M: {"been": set(), "asked": set(), "shots": set(), "any": False}
    ok("  as long as the checkers have not been there it waits: their own gate is open", unasked.look(M, list(P.values())) == {})
    line.asked_in, line.asks_arms = was

print("ALL GOOD" if not bad else f"{len(bad)} BAD: {'; '.join(bad)}")
sys.exit(bool(bad))
