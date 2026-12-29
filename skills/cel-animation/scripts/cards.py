#!/usr/bin/env python3
"""One narrow question, many small cards, small checkers who know nothing else. swarm.py does this for arms, hands and necks; this is for every other question. line.py calls it by itself.

  cards.py list                        the questions there are, what each one finds, how well it was found, and which run only on films of this skill (own films) or only on others (foreign films)
  cards.py make  FILM [SHOT ...] [WORDS]   makes the cards that were never asked or have changed since, writes the pages, says what they cost
  cards.py run   FILM [WORDS]          starts the checkers. No Claude Code? Give each page in FILM/out/line/ask/tasks to a helper of your own with nothing but "Read PAGE and do exactly what it says."
  cards.py judge FILM                  what they found. What only one of them named goes to another one, among healthy cards, before anybody has to repair it
  cards.py listened FILM FILE.json     a person has answered on the page out/line/ask/listen.html: takes the file that the page has saved
  cards.py exam  FORM [WORDS]          is the checker any good? Planted faults and healthy cards, mixed. Prints how many it finds and how often it cries wolf
                                       pairs=FOLDER: with real ones. NAME_old.png is what somebody has named, NAME_new.png the same place after the repair
                                       pages: only the pages, for helpers of your own; and when they have answered, marks=FOLDER, which it has told

WORDS   only=pose,seam     these questions alone          tokens=300000   at most so many at a time, what is worst and stands longest first
        light normal full  one, two or three checkers for every card, none of whom knows the others        model=sonnet  effort=medium  at_once=5
        all                everything at once. Without it a question with more than 90 new cards shows the 60 that stand longest first, and rests for this film if a judge keeps fewer than two of them
The usual words stand in about.json, "checkers", as for the swarm.

A question is assets/forms/NAME.json: {"id", "finds": one line, "class", "about": what the checker is told, "per", "many": cards on a page, "ask": [{"id", "ask", "answers": [["healthy answer", 0],
["the fault", 2, "sentence for the repair"], ...]}]}. Instead of "answers": "choices": true and "wrong": 2, if every card brings its own answers: one is right, the program knows which, the checker does not.
The program that makes its cards is gates/NAME.py: cards(material, pieces, folder) -> [{"key", "shot", "file", "say": what the checker may know, "seconds", "choices": {question: [answers]},
"right": {question: number} or "weights": {question: [weight of each answer]}, with "say" in the form or "says": {question: [sentence of each answer]}, "tell": {question: "a better sentence for the repair than: It should be ..."}}], and planted(folder) -> [(card, {question: numbers of the answers that are right, given that the fault is there, or "either": then this answer does not count})] for the exam.
"reader": {"model", "effort"} in the form: this question was measured with another reader than the usual one.
"sees": "..." in the form: what the checker writes in the first place of an answer, instead of what he sees there.
"same": [questions that do not tell what is wrong] in the form: the cards of one piece are pictures of the same drawing at several moments. Two checkers who name the same thing on two of them are two looks, and one card goes before the judge for all.
"never rests": true in the form: in a film of this skill it is asked everywhere, however many cards there are and however little was found: it is about what nobody has looked at. waits(material, piece) in its program: another gate has to go through this piece first.
"grade": true in a question: the answer is a number from 0 to 10 or "none", and "answers" holds a row for each of these twelve. "refused" and "open": so much and less is a fault, so much and less waits for a written answer. No second checker and no judge.
"known": true in the form: known(folder, dice) in its program gives a bad card and a good one for every page. A page on which they are misjudged does not count.
"each": true in the form: line.py verdict takes an answer for every single piece, with words of its own, and no "*".
"ear": true in the form: the card is a sound or a clip. No small checker can hear, so outside.py sends it, but only if about.json (or once for a series the line.json above its films, "about") says who may have it: "ears": {"who": "a critic of critics.json that can watch a clip",
"yes": "who allowed it, and when"}. Without that nothing leaves this computer: the questions wait on out/line/ask/listen.html for a person with ears. A card with "twin" (the same thing in the other order) counts only if both say the same.
Weights: 0 healthy, 1 look, 2 fault, 3 serious. Ends with 0 = OK, 1 = LOOK, 2 = CANNOT RUN."""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import copy
import csv
import hashlib
import html
import importlib
import importlib.machinery
import importlib.util
import json
import os
import random
import re
import shutil
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import mode
import sharp
import swarm
import wait_turn
from books import write_mine
from material import Material, Wrong, read, sha, write

FORMS = HERE.parent / "assets" / "forms"
RULES = ["## How to work", "- First this page, then ALL pictures in one single turn, one Read call for each. Then write the answers. Nothing else.",
         "- The name of a picture is printed above it. Write each answer under the name that you read in the picture itself, not by its place in the row.",
         "- Every picture is a question of its own. Say what is drawn, not what is probably meant. Nobody told you which ones are good: there may be many faults, or none.",
         "- Cannot tell? There is an answer for that. Do not guess.", ""]
HEARD = ["## How to work", "- Listen to each file twice, from beginning to end. Every file is a question of its own.", "- Say what you hear, not what is probably meant. Nobody told you which ones are good: there may be many faults, or none.",
         "- Cannot tell? There is an answer for that. Do not guess.", ""]
WRONG, NAMED = 2, "somebody who knew nothing said"
MANY, SAMPLE, ENOUGH = 90, 60, 2                               # more new cards than this: a sample first, of so many, and so many of them have to be right. One question had 628 cards, and of the 120 we asked a judge kept 2


def forms(only=()):
    F = {f.stem: read(f) for f in sorted(FORMS.glob("*.json"))}
    if bad := [n for n, q in F.items() if not q]:
        raise Wrong(f"assets/forms/{bad[0]}.json cannot be read")
    if unknown := set(only) - set(F):
        raise Wrong(f"there is no question called {', '.join(sorted(unknown))}. There are: {', '.join(F) or 'none'}")
    return {n: q for n, q in F.items() if not only or n in only}


class _Gates:
    """Lets one gate import another by its name, but only when nobody else has a file of that name: the drawing kit, the 3D stage and the film machine have a timing, a drawn and a places of their own."""

    @staticmethod
    def find_spec(name, path=None, target=None):
        return importlib.machinery.PathFinder.find_spec(name, [str(HERE / "gates")]) if path is None else None


if not any(getattr(f, "__name__", "") == "_Gates" for f in sys.meta_path):
    sys.meta_path.append(_Gates)
_programs = {}


def program(name):
    """The program of a gate, by its file and not by its name alone: scripts/stage and scripts/night have files of the same names."""
    f = HERE / "gates" / f"{name}.py"
    if not f.exists():
        return importlib.import_module(name)
    if name not in _programs:
        spec = importlib.util.spec_from_file_location(f"gate_{name}", f)
        _programs[name] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_programs[name])
    return _programs[name]


def words(home, W):
    only = [x for w in W if w.startswith("only=") for x in w[5:].split(",")]
    s, rest = swarm.settings(Path(home).resolve(), [w for w in W if not w.startswith("only=") and w != "all"])
    return s, rest, only


def marked(q, x):
    """One answer as it is kept: the letter; to a question with "grade" the number from 0 to 10, or N for none"""
    x = str(x).strip().upper()
    if not q.get("grade"):
        return x[:1]
    m = re.match(r"(-?\d+(?:[.,]\d+)?)", x)
    n = float(m[1].replace(",", ".")) if m else -1. if x.startswith("N") else None
    return "" if n is None or n > 10 else "N" if n < 0 else str(int(n))      # 4.5 is no 5


def place(q, x):
    """Which of the answers is that? 99: none of them. The answers of a question with "grade" are 0 to 10 and then "none" """
    if q.get("grade"):
        return 11 if x == "N" else int(x) if x.isdigit() else 99
    return ord(x) - 65 if x else 99


def graded(form):
    return all(q.get("grade") for q in form["ask"])


def answers_of(form, card, q):
    """[(text, weight, sentence)] of one question as this card shows it: with its own answers in an order that says nothing."""
    if not q.get("choices"):                                   # the answers are the same for every card; what they mean may differ: which of two pictures is the one that was changed?
        w, said = ((card or {}).get(k, {}).get(q["id"]) for k in ("weights", "says"))
        return [(a[0], w[i] if w else a[1], said[i] if said else a[2] if len(a) > 2 else a[0]) for i, a in enumerate(q["answers"])]
    C, right = card["choices"][q["id"]], card.get("right", {}).get(q["id"])
    order = list(range(len(C)))
    random.Random(sha(card["key"], q["id"])).shuffle(order)
    if (w := card.get("weights", {}).get(q["id"])) is not None:      # the program knows what each answer means, for example which of four pictures is the one that is asked about
        said = card.get("says", {}).get(q["id"])               # a sentence for each answer, if the card brings them; otherwise "say" of the form
        return [(C[i], w[i], (said[i] if said else q.get("say", C[i])) if w[i] else "") for i in order]
    out = [(C[i], 0 if right is None or i == right else q.get("wrong", WRONG), "" if right is None or i == right else f"{NAMED}: {C[i]}. " + card.get("tell", {}).get(q["id"], f"It should be: {C[right]}")) for i in order]
    return out + [("something else, or I cannot tell", q.get("cannot", 1) if right is not None else q.get("unnamed", 0), f"nobody can tell. It should be: {C[right]}" if right is not None else q.get("say", ""))]


# -------------------------------------------------------------------- the pages
def page(d, name, form, mine):
    ear, thing = form.get("ear"), "file" if form.get("ear") else "picture"
    T = [f"# {form.get('title', form['id'])}", "", form["about"], "", *(HEARD if ear else RULES)]
    if form.get("example"):
        shutil.copy(FORMS.parent / form["example"], d / "cuts" / Path(form["example"]).name)
        T += [f"## {form.get('example says', 'Example')}", str(d / "cuts" / Path(form["example"]).name), ""]
    own = any(q.get("choices") for q in form["ask"])
    T += ["## The questions" + (f", the same for every {thing}" if not own else "")]
    for n, q in enumerate(form["ask"], 1):
        T += [f"{n}. {q['ask']}"] + ([] if q.get("choices") or q.get("grade") else [f"   {chr(65 + m)} {a[0]}" for m, a in enumerate(answers_of(form, None, q))])
        if q.get("choices"):
            T += [f"   The answers stand beside each {thing}."]
    T += ["", f'For every {thing}: ["{form.get("sees") or f"what you {'hear' if ear else 'see'} there, at most 10 words"}", ' + ", ".join(f'"{n}"' for n in range(1, len(form["ask"]) + 1)) + "], with the " + ("number from 0 to 10, or \"none\"," if graded(form) else "letter") + " of your answer in the place of each number.",
          "", "## What to write", '{"NAME": ["...", "A", ...], ...}, one line for each picture, with the names as in the list.',
          "Your whole answer is this one JSON object and nothing else." if ear else f"Write this one JSON object with the Write tool into {d / 'answers' / (name + '.json')}. Then reply with one line: how many pictures.", "", "## Files" if ear else "## Pictures"]
    for c in mine:
        T.append(f"- {c['id']}: {Path(c['file']).name if ear else c['file']}" + (f"  ({c['say']})" if c.get("say") else ""))
        for n, q in enumerate(form["ask"], 1):
            if q.get("choices"):
                T += [f"   {n}: " + "   ".join(f"{chr(65 + m)} {a[0]}" for m, a in enumerate(answers_of(form, c, q)))]
    for x in ("tasks", "answers", "ears"):
        (d / x).mkdir(parents=True, exist_ok=True)
    (d / ("ears" if ear else "tasks") / f"{name}.md").write_text("\n".join(T) + "\n", encoding="utf-8")


COURT = [("it is so", 2), ("it was meant that way, but only somebody who has read the lines below knows it: in the picture itself one does not see it", 2),
         ("it is so, and everybody sees at once in the picture why: a mirror, twins, a picture that wipes or closes, another place or another hour after a cut, an explosion", 0), ("it is not so: what is claimed is not there", 0), ("nobody can tell from this picture", 1)]
CLAIMS = 8                                                     # on one page


ROUND = 4                                                      # pictures on either side of the moment


def around(M, c, d):
    """The moment of a claim as a row: four pictures before it and four after it. Two pictures alone cannot say whether somebody jumps or is in the middle of a movement, or whether there is a cut at all: of 22 claims
    about jumps and cuts that a judge had let stand on two pictures, 11 were wrong in the running film. With this row the judge turned down 9 of the 11, and 4 of the 11 right ones too, three of them one quick movement.
    None for claims that are not about a moment."""
    from material import card
    if M is None:
        return None
    a, _, b = c["piece"].partition("-")
    names = [s["shot"] for s in M.shots()]
    if b and a in names and b in names:                        # a cut
        n = M.shot(a)["n"]
        F = [(a, f) for f in range(max(0, n - ROUND), n)] + [(b, f) for f in range(min(ROUND, M.shot(b)["n"]))]
    elif c["piece"] in names and c["key"].rpartition("-")[2].isdigit() and c["key"].startswith(f"{c['piece']}-") and c["id"].startswith("pops-"):
        f, n = int(c["key"].rpartition("-")[2]), M.shot(c["piece"])["n"]
        F = [(c["piece"], x) for x in range(max(0, f - ROUND), min(n, f + ROUND))]
    else:
        return None
    P = M.pictures(F, 420)
    P = [P[k] for k in F if k in P]
    return card(d / "cuts" / f"around-{c['id']}.jpg", P, across=ROUND, letters=[str(i) for i in range(1, len(P) + 1)]) if len(P) > 4 else None


def claims_page(d, name, mine, M):
    """The last look before somebody gets an order: a stronger reader hears the claim AND what the film wants there. The narrow questions know nothing of the film, so they stumble over every mirror and every pair of twins."""
    T = ["# Is it really so?", "", "Checkers who saw nothing but one picture claim that something is wrong in a drawn film. Each knew one question and nothing of the story. Some claims are right, many are not. You decide, one by one: open the picture, "
         "look for exactly what is claimed, and decide by what is drawn. Below each claim stands what the film wants there. The audience never reads that. Use it for one thing only: to see whether the checker mistook something that is plain in the picture. "
         "It is no excuse: \"that glow is her magic\" does not help if the glow does not look like magic, and \"she is at the door now\" does not help if nobody saw her go. "
         "But the way may lie where we looked at somebody else: whoever was seen three seconds ago, with another face in between, may have got up or crossed the room meanwhile. The seconds stand below.",
         "Some claims have a second picture: the same moment in the running film, eight pictures from 1 to 8. It decides. What goes on evenly from picture to picture is a movement and no jump, also a fast one. Where nothing changes from 4 to 5, there is no cut and no jump at all. "
         "A jump is one step that is much larger than the steps before and after it.", "", *RULES]
    if M and (own := M.about.get("special")):
        T += ["## What is special in this film, and meant", *(f"- {x}" for x in own), ""]
    T += ["## The question, the same for every picture", "1. Is the claim right?", *(f"   {chr(65 + i)} {a}" for i, (a, _) in enumerate(COURT)), "", 'For every picture: ["what you see there that decides it, at most 12 words", "1"], with the letter of your answer in the place of the number.',
          "", "## What to write", '{"NAME": ["...", "A"], ...}, one line for each picture, with the names as in the list.', f"Write this one JSON object with the Write tool into {d / 'answers' / (name + '.json')}. Then reply with one line: how many pictures.", "", "## Pictures"]
    S = {q["shot"]: i for i, q in enumerate(M.shots())} if M else {}
    for c in mine:
        T += [f"- {c['id']}: {c['file']}", f"   The claim: {c['court']['say']}"]
        if row := around(M, c, d):
            T.append(f"- the same moment in the running film, one picture after the other, a twenty-fourth of a second apart: {row}")
        if c["shot"] in S:
            i, L = S[c["shot"]], M.shots()
            told = lambda q: (q["because"] or q["what"] or "?").rstrip(".") + "".join(f'; {x["who"]}: "{x["says"]}"' for x in q["says"][:2])
            if i:
                T.append("   How long the shots before it last: " + ", ".join(f"{L[j]['shot']} {L[j]['n'] / M.fps:.1f} s" + (f" ({', '.join(L[j]['people'][:4])})" if L[j]["people"] else "") for j in range(max(0, i - 3), i)))
            T += [f"   What the film wants in shot {c['shot']}, scene \"{L[i]['scene']}\": {told(L[i])[:300]}"] + [f"   {w}: {told(L[j])[:200]}" for w, j in (("The shot before", i - 1), ("The shot after", i + 1)) if 0 <= j < len(L)]
    for x in ("tasks", "answers"):
        (d / x).mkdir(parents=True, exist_ok=True)
    (d / "tasks" / f"{name}.md").write_text("\n".join(T) + "\n", encoding="utf-8")


def cost(d, names):
    import cv2
    n = 0
    for x in names:
        if not (d / "tasks" / f"{x}.md").exists():             # for the ear: not for our checkers
            continue
        n += swarm.SMALL + swarm.PAGE + len((d / "tasks" / f"{x}.md").read_text(encoding="utf-8")) // 4
        for line in (d / "tasks" / f"{x}.md").read_text(encoding="utf-8").partition("## Pictures")[2].splitlines():
            if line.startswith("- ") and ": " in line:
                f = Path(line.partition(": ")[2].partition("  (")[0])
                if f.exists():
                    h, w = cv2.imread(str(f)).shape[:2]
                    k = min(1., 1568 / max(h, w))
                    n += int(h * w * k * k / 750) + 60
    return n


def named(file, name):
    """The name of a card stands in the card too. Without it a checker with twelve pictures sometimes writes the answer for one beside its neighbour."""
    import cv2
    a = cv2.imread(str(file))
    if a is None:                                              # a sound has no edge to write on
        return
    wide = 12 * len(name) + 16
    a = cv2.copyMakeBorder(a, 30, 0, 0, max(0, wide - a.shape[1]), cv2.BORDER_CONSTANT, value=(255, 255, 255))
    cv2.putText(a, name, (8, 21), cv2.FONT_HERSHEY_SIMPLEX, .6, (150, 60, 0), 2, cv2.LINE_AA)
    cv2.imwrite(str(file), a, [cv2.IMWRITE_JPEG_QUALITY, 90] if str(file).lower().endswith((".jpg", ".jpeg")) else [])


def folder(home):
    d = Path(home) / "out" / "line" / "ask"
    (d / "cuts").mkdir(parents=True, exist_ok=True)
    return d


def _cut(job):
    home, name, keys, folder_, per, shots = job
    import cv2
    cv2.setNumThreads(1)
    M = Material(home)
    want = set(keys)
    return program(name).cards(M, [p for p in M.pieces(per, shots) if p.key in want], Path(folder_))


def cut(M, name, P, folder_):
    """The cards of one question. Many pieces are cut by several processes, each with whole shots of its own: a program may look at all people of a shot together."""
    shots = list(dict.fromkeys(p.shots[0] if p.shots else "" for p in P))
    many = wait_turn.crew(4)
    if len(shots) < 24 or many < 2 or "" in shots:
        return program(name).cards(M, P, folder_)
    from concurrent.futures import ProcessPoolExecutor
    import multiprocessing
    part = [shots[i:i + 8] for i in range(0, len(shots), 8)]      # small parts: one shot with six people does not hold up the rest
    jobs = [(str(M.home), name, [p.key for p in P if p.shots[0] in s], str(folder_), forms([name])[name]["per"], list(s)) for s in map(set, part)]
    with ProcessPoolExecutor(many, mp_context=multiprocessing.get_context("spawn")) as ex:
        return [c for q in ex.map(_cut, jobs) for c in q]


# -------------------------------------------------------------------- does the question earn its price?
def last(form):
    """How far a claim has to go before it counts: 3, a judge has kept it. Where no judge looks (sounds, a question that was never examined) 2, a second checker has."""
    if graded(form):                                           # a grade counts at once
        return 1
    return 2 if form.get("ear") or not form.get("measured", {}).get("found") else 3


def went(form, c):
    """How far a card has come: 0 healthy, 1 named by one checker, 2 by a second one too, 3 kept by the judge."""
    votes = defaultdict(list)
    for v in c["seen"]:
        for q, x in zip(form["ask"], v["said"]):
            A, i = answers_of(form, c, q), place(q, x)
            votes[q["id"]].append(0 <= i < len(A) and A[i][1] >= 2)
    if q := c.get("court"):
        return 3 if q["said"] and COURT[ord(q["said"]) - 65][1] > 1 else 2
    return 2 if any(sum(V) >= 2 and sum(V) * 2 > len(V) for V in votes.values()) and not c.get("ok") else int(any(map(any, votes.values())))


def history(d, B):
    """{form: {"KEY HASH": [piece, print, how far it went, is that the last word]}} of every card that anybody has looked at in this film. The book forgets a card as soon as its piece is drawn anew. Then every fault that was found AND repaired
    would be gone, and the best questions would look as if they had never been right."""
    H, F = read(d / "history.json") or {}, forms()
    for name in set(B) & set(F):
        for c in B[name].values():
            if c["seen"]:
                k, R = f"{c['key']} {c['hash']}", H.setdefault(name, {})
                R[k] = [c["piece"], R[k][1] if k in R else c["print"], went(F[name], c), not (c.get("asked") or c.get("doubt") or c.get("court") and not c["court"]["said"])]
    return H


def remember(d, B):
    was = read(d / "history.json") or {}
    return write_mine(d / "history.json", was, history(d, B), indent=0)


def verdicts(home):
    """What somebody has said who looked at a claim large (line.py verdict): all rows, the newest last."""
    f = Path(home) / "out" / "line" / "verdicts.csv"
    if not f.exists():
        return []
    with open(f, encoding="utf-8", newline="") as h:
        return list(csv.DictReader(h))


def sample(book):
    """The cards that stand longest, whole pieces only: half a piece would count as looked at."""
    by, out, whole = defaultdict(list), [], []
    for c in sorted(book, key=lambda c: -c.get("seconds", 0)):
        by[c["piece"]].append(c["key"])
    for p, K in by.items():
        if len(out) + len(K) > SAMPLE:
            break
        out += K
        whole.append(p)
    return {"of": len(book), "cards": out or next(iter(by.values()))[:SAMPLE], "pieces": whole}      # one piece with more cards than that, the whole film for example: its first ones


def earns(name, form, book, H, Z, V):
    """-> ("on" ask everything, "sample" the first ones are not through yet, or "rests"; the sentence for it). Asked anew every time, so that a verdict of today counts today."""
    if not Z or Z.get("all"):
        return "on", ""
    mine, far = set(Z["cards"]), {}
    for k, (piece, _, n, over) in H.items():
        if over and (key := k.rpartition(" ")[0]) in mine:
            far[key] = max(far.get(key, (0, ""))[0], n), piece
    if any(k in book and k not in far for k in mine):          # a card that has gone with its piece before anybody saw it holds up nobody
        return "sample", ""
    said = {v["key"]: v["verdict"] for v in V if v["gate"] == name}
    kept = [p for n, p in far.values() if n >= last(form)]
    no = sum(said.get(p) == "no" for p in kept)
    if "yes" in said.values() or len(kept) - no >= ENOUGH:
        return "on", ""
    return "rests", (f"{name} rests: {len(mine)} of {Z['of']} cards, {'the judge' if last(form) == 3 else 'a second checker'} kept {len(kept)}" + (f", and whoever looked turned down {no} of them" if no else "")
                     + f". All the same: cards.py make FILM only={name} all")


def asked_anyway(form, H, Z):
    """The pieces that are looked at again when they change, also while the question rests: those of the sample, and every one in which a fault was found. Otherwise a repair would be the one thing that nobody checks."""
    return {*Z["pieces"], *(piece for piece, _, n, _ in H.values() if n >= last(form))}


def resting(M):
    """{question: (the sentence, the pieces that are asked about all the same)}"""
    d = M.home / "out" / "line" / "ask"
    samples = read(d / "sample.json") or {}
    if not samples or M.made and mode.of(M.home)[0] == "high-res":
        return {}
    B, F, V, out = read(d / "book.json") or {}, forms(), verdicts(M.home), {}
    H = history(d, B)
    for name in set(samples) & set(F):
        if F[name].get("never rests") and M.made:
            continue
        state, say = earns(name, F[name], B.get(name, {}), H.get(name, {}), samples[name], V)
        if state == "rests":
            out[name] = say, asked_anyway(F[name], H.get(name, {}), samples[name])
    return out


def leaves(part, size, dice):
    """Pages of so many cards, what stands longest on the first one, so that what does not fit into the budget is the shortest. Only on its page every card lies anywhere: the second checker sees them in another order.
    The same two things in the other order (twin) never lie on one page if there are two."""
    part = list(part)
    dice.shuffle(part)                                         # equally long ones, and all of an exam: in any order
    part.sort(key=lambda c: -c.get("seconds", 0))
    first, other, known = [], [], set()
    for c in part:
        (other if c.get("twin") in known else first).append(c)
        known.add(c["key"])
    out = [q[k:k + size] for q in (first, other) for k in range(0, len(q), size)]
    for q in out:
        dice.shuffle(q)
    return sorted(out, key=lambda q: -max(c.get("seconds", 0) for c in q))


CONTROLS, FORMS_A_ROUND = 2, 3                                 # planted faults on a page, and for so many questions in one round: some of these pictures take half a minute to make


def with_controls(d, F, names, number):
    """Into the first page of up to three questions of this round go two planted faults out of the exam of that question and one of its own cards a second time (sharp.py). Whoever was held against them longest ago comes first."""
    was = [c["form"] for c in sharp.controls(d)]
    last = {f: i for i, f in enumerate(was)}
    pages = {}
    for i, (name, n, mine) in enumerate(names):
        if name not in pages and not F[name].get("known") and not re.search(r"-x\d+$", n) and len(mine) >= sharp.LEAST and not F[name].get("ear"):
            pages[name] = i
    done = 0
    for name in sorted(pages, key=lambda f: (last.get(f, -1), list(F).index(f))):
        if done == FORMS_A_ROUND:
            break
        P, i, dice = program(name), pages[name], random.Random(f"{name} {number}")
        if not hasattr(P, "planted"):
            continue
        there = d / "plants" / name
        try:
            if (kept := read(there / "cards.json")) is None:
                there.mkdir(parents=True, exist_ok=True)
                kept = [[c, t] for c, t in P.planted(there)]
                write(there / "cards.json", kept)
        except Exception as e:                                 # an exam that cannot be made here costs no question its round
            print(f"   {name}: no planted faults in this round ({type(e).__name__}: {str(e)[:120]})")
            continue
        bad = [(c, t) for c, t in kept if any(v and v != "either" for v in t.values()) and Path(c["file"]).exists()]
        if not bad:
            continue
        form, page_, mine = names[i]
        more = [{**c, "truth": t} for c, t in dice.sample(bad, min(CONTROLS, len(bad)))]
        one = dice.choice(mine)
        more.append({**{k: v for k, v in one.items() if k not in ("pages", "asked", "seen")}, "truth": "same", "of": one["id"]})
        for k, c in enumerate(more):
            c.update(form=name, id=f"{name}-{sha(name, number, k, c['key'])[:6]}", pages=[])
            c.setdefault("of", "")
            file = d / "cuts" / f"{c['id']}{Path(c['file']).suffix}"
            if c["truth"] == "same":                           # the other name stands in the edge above it
                import cv2
                cv2.imwrite(str(file), cv2.imread(c["file"])[30:], [cv2.IMWRITE_JPEG_QUALITY, 92] if file.suffix in (".jpg", ".jpeg") else [])
            else:
                shutil.copy(c["file"], file)
            named(file, c["id"])
            c["file"] = str(file)
        names[i] = form, page_, sharp.among(mine, more, dice)
        done += 1
    return names


def sharpness(d, F, B):
    """What the checkers have said about these controls"""
    A = {}

    def named(c, g):
        if g not in A:
            A[g] = read(d / "answers" / f"{g}.json") or {}
        form = F.get(c["form"])

        def one(card, id_):
            a = A[g].get(id_) if isinstance(A[g], dict) else None
            if form is None or card is None or not isinstance(a, list) or len(a) <= len(form["ask"]):
                return None
            answer = {"said": [marked(q, x) for q, x in zip(form["ask"], a[1:])], "sees": ""}
            right = c["truth"] if isinstance(c["truth"], dict) else {}      # some questions name what they find only as a hint: the numbers of the exam count too
            if any(isinstance(right.get(q["id"]), list) and x and place(q, x) in right[q["id"]] for q, x in zip(form["ask"], answer["said"])):
                return True
            return any(x[0] >= sharp.FAULT for q, x in votes_of(form, card, answer) if c["truth"] == "same" or c["truth"].get(q) not in (None, "", [], "either"))
        return one(c, c["id"]), one(next((q for q in B.get(c["form"], {}).values() if q["id"] == c["of"]), None), c["of"]) if c["of"] else None
    return sharp.count(d, named)


BLIND = 6                                                      # whoever gives more than that to a hand which is plainly none has not looked


def fair(form, known, a):
    """Has this checker seen that the bad one of the two known cards on his page is bad, and the good one good? known: {name of the card: is it good}"""
    q = form["ask"][0]
    G = {i: place(q, marked(q, a[i][1])) if isinstance(a, dict) and isinstance(a.get(i), list) and len(a[i]) > 1 else 99 for i in known}
    return all(g <= 10 and (g > q["refused"] if known[i] else g <= BLIND) for i, g in G.items())


def unsettled(c):
    """Somebody still has to look at this card: nobody has yet, a checker doubts it, or its claim waits for the judge."""
    return not c["seen"] or c.get("doubt") or c.get("court") and not c["court"]["said"]


def asked_with(name, form):
    """What the cards of a question about necks, arms and hands were made with: its words, its program and what that measures with ("tools"). Has one of them changed, the list is old and is made anew; a card that comes out the same, with the same words
    on it, keeps its answers. Other questions keep theirs until the film changes: to ask a whole film again costs tokens."""
    if not form.get("each"):
        return ""
    F = [HERE / "gates" / f"{name}.py", *(HERE / f for f in form.get("tools", ()))]
    return sha([form["about"], form["ask"]], [f.read_bytes() for f in F if f.exists()])


def make(home, W=(), M=None, book=None, stock=None):
    """stock: {form name: [cards]} from an exam; otherwise the programs in gates make them out of the film."""
    s, shots, only = words(home, list(W))
    d, F = folder(home), forms(only)
    B, rounds = read(d / "book.json") or {}, swarm.ROUNDS[s["level"]]
    was_book = copy.deepcopy(B)                                # the cards are cut for minutes, and somebody else may enter answers meanwhile: only what changes here is written
    if not rounds:
        print("OK the checkers are off in this film: nobody but you looks. Say so in the report")
        return 0
    if stock is None and not only:                             # a question that was never right in films of this kind is asked only if somebody names it, as in line.py
        M = M or Material(home)
        F = {n: q for n, q in F.items() if not q.get("foreign films only" if M.made else "own films only")}
    fresh, again, held, rested = defaultdict(list), defaultdict(list), 0, 0
    H, V, samples = remember(d, B), verdicts(home), read(d / "sample.json") or {}      # before a card of a piece that has changed is thrown away: what it found was found
    was_samples, was_none = copy.deepcopy(samples), read(d / "none.json") or {}
    none = copy.deepcopy(was_none)                             # {form: {piece: print}}: pieces in which there is nothing to ask about. Else they would stay open for ever
    for name, form in F.items():
        if stock is None:
            M = M or Material(home)
            P, later = M.pieces(form["per"], shots), getattr(program(name), "waits", None) if (HERE / "gates" / f"{name}.py").exists() else None
            if later:                                          # another gate has to go through these first. Until then they are open, and not "nothing to ask"
                P = [p for p in P if not later(M, p)]
            old, open_, stamp = B.get(name, {}), [], asked_with(name, form)
            for p in P:                                        # a card that was looked at stays looked at, until its piece changes
                known = [c for c in old.values() if c["piece"] == p.key]
                if none.get(name, {}).get(p.key) == p.print:
                    continue
                if not known or stamp and any(c.get("with") != stamp for c in known) or any(c["print"] != p.print for c in known) or any(unsettled(c) and not Path(c["file"]).exists() for c in known):
                    open_.append(p)
            made = cut(M, name, open_, d / "cuts") if open_ else []
            wording = [form["about"], form["ask"]] if stamp else None
            corner = form["per"] == "corner"
            prints = {p.key: p.print for p in (M.pieces("corner", shots) if corner and open_ else P)}      # only now is it known which shots lie beside each other
            gone = {p.key for p in open_}
            lost = {k: c for k, c in old.items() if c["piece"] in gone and (corner or c["print"] == prints[c["piece"]])}      # only its picture was cleaned away, or it is the very same card: what was said about it still holds
            B[name] = {k: c for k, c in old.items() if c["piece"] not in gone}
            for c in made:
                c.setdefault("piece", c["key"])
                c.update(print=prints.get(c["piece"], ""), hash=sha(Path(c["file"]).read_bytes(), c.get("say"), c.get("choices"), *([wording] if stamp else [])), **({"with": stamp} if stamp else {}))
            have = {c["piece"] for c in made}
            none[name] = {**{k: v for k, v in none.get(name, {}).items() if k not in have}, **{k: prints[k] for k in gone - have}}
        else:
            made, B[name], lost = stock.get(name, []), {}, {}
            for c in made:
                c.setdefault("piece", c["key"])
                c.update(print="", hash=sha(Path(c["file"]).read_bytes(), c.get("say"), c.get("choices")))
        same = {c["hash"]: c for c in B[name].values()}
        for c in made:
            was = lost.get(c["key"], {})
            was = was if was.get("hash") == c["hash"] else {}
            c.update({"seen": list(same.get(c["hash"], {}).get("seen", ())), **{k: was[k] for k in ("seen", "pages", "asked", "doubt", "ok", "court") if k in was}}, id=f"{name}-{sha(name, c['key'])[:6]}", shot=str(c.get("shot", c["key"])))
            B[name][c["key"]] = c
            named(c["file"], c["id"])
        for c in B[name].values():
            if len(c["seen"]) < rounds and not c.get("asked"):
                fresh[name].append(c)
            elif c.get("doubt") and not c.get("asked"):
                again[name].append(c)
    high = stock is None and M.made and mode.of(M.home)[0] == "high-res"
    for name, form in F.items() if stock is None and not high else ():
        if form.get("never rests") and M.made:
            continue
        new, Z = [c for c in fresh[name] if not c["seen"]], samples.get(name)
        if "all" in W and (Z or len(new) > MANY):
            Z = samples[name] = {**(Z or {}), "all": True}     # said once, it holds for this film: what does not fit into the tokens of today comes tomorrow
        elif not Z and len(new) > MANY:
            Z = samples[name] = sample(B[name].values())
            print(f"   {name}: {len(new)} cards that nobody has seen. First the {len(Z['cards'])} that stand longest. What a judge keeps of them decides about the others")
        state, say = earns(name, form, B[name], H.get(name, {}), Z, V)
        if state == "on":
            continue
        still = asked_anyway(form, H.get(name, {}), Z)
        fresh[name] = [c for c in fresh[name] if c["seen"] or c["key"] in Z["cards"] or c["piece"] in still]
        n = len(new) - sum(not c["seen"] for c in fresh[name])
        if state == "rests":
            rested += n
            print(f"   {say}")
        else:
            held += n
    write_mine(d / "sample.json", was_samples, samples)
    used = {n for q in B.values() for c in q.values() for n in (*c.get("pages", ()), (c.get("court") or {}).get("page"))}
    for f in [f for x in ("tasks", "ears") for f in (d / x).glob("*-r*.md")]:
        if f.stem not in used and not (d / "answers" / f"{f.stem}.json").exists():      # nobody has answered it, and all its pieces were drawn anew: "run" would pay for it
            f.unlink()
    number = 1 + max([int(f.stem.rsplit("-r", 1)[1].split("-")[0]) for x in ("tasks", "ears") for f in (d / x).glob("*-r*.md")] or [0])
    names, spent, waits = [], 0, 0
    for name, form in F.items():
        size = form.get("many", 24)
        if again[name]:                                        # doubtful ones among healthy ones, so that nobody can guess why he is asked
            healthy = [c for c in B[name].values() if c["seen"] and not c.get("doubt") and not c.get("like") and c.get("ok") and Path(c["file"]).exists()]
            random.Random(number).shuffle(healthy)
            again[name].sort(key=lambda c: (-sum(x[0] for v in c["seen"] for _, x in votes_of(form, c, v)), -c.get("seconds", 0), c["key"]))      # the worst first: what does not fit into the tokens of today is what matters least
            for k, half in enumerate(range(0, len(again[name]), max(1, size // 2))):
                mine = again[name][half:half + max(1, size // 2)]
                n = max(len(mine), min(6, size - len(mine)))
                part = mine + (healthy[k * n:(k + 1) * n] or healthy[:n])
                random.Random(number + 1 + k).shuffle(part)
                names.append((name, f"{name}-r{number}-x{k + 1}", part))
        for r in range(max([rounds - len(c["seen"]) for c in fresh[name]], default=0)):
            for k, mine in enumerate(leaves([c for c in fresh[name] if len(c["seen"]) + r < rounds], size, random.Random(number * 31 + r))):
                names.append((name, f"{name}-r{number}-{'abc'[r]}{k + 1}", mine))
    if stock is None:
        names = with_controls(d, F, names, number)
    held_back = {}                                             # {page: {card: is it good}}: every page of a question with "known" holds one that is plainly bad and one that is good
    for i, (name, n, mine) in enumerate(names):
        if F[name].get("known"):
            two = program(name).known(d / "plants" / name, random.Random(n))
            for k, (c, good) in enumerate(two):
                c.update(id=f"{name}-{sha(n, k)[:6]}", known=good)
                file = d / "cuts" / f"{c['id']}{Path(c['file']).suffix}"
                shutil.copy(c["file"], file)
                named(file, c["id"])
                c["file"] = str(file)
            names[i] = name, n, sharp.among(mine, [c for c, _ in two], random.Random(n))
            held_back[n] = {c["id"]: good for c, good in two}
    court = [c for name in F for c in B[name].values() if c.get("court") and not c["court"]["said"] and not c["court"]["page"] and Path(c["file"]).exists()]
    if court and stock is None:
        M = M or Material(home)
        court.sort(key=lambda c: (next((i for i, q in enumerate(M.shots()) if q["shot"] == c["shot"]), 0), c["id"]))
    names = [("", f"claims-r{number}-j{k // CLAIMS + 1}", court[k:k + CLAIMS]) for k in range(0, len(court), CLAIMS)] + names
    todo, full = [], set()
    for form, n, mine in names:
        if form in full:                                       # a longer piece of this question waits already: a short one does not overtake it because its page is cheap
            waits += len(mine)
            continue
        claims_page(d, n, mine, M) if not form else page(d, n, F[form], mine)
        price = cost(d, [n])
        if todo and spent + price > s["tokens"]:
            (d / ("ears" if form and F[form].get("ear") else "tasks") / f"{n}.md").unlink()
            waits += len(mine)
            full |= {form} - {""}
            continue
        spent += price
        todo.append(n)
        for c in mine:
            if not form:
                c["court"]["page"] = n
                continue
            c.setdefault("pages", []).append(n)
            c["asked"] = True
    write_mine(d / "book.json", was_book, B)
    write_mine(d / "none.json", was_none, none)
    write_mine(d / "known.json", {}, {n: q for n, q in held_back.items() if n in todo})
    names = [(f, n, [c for c in m if "known" not in c]) for f, n, m in names]
    if held_in := [c for f, n, m in names if n in todo and f for c in m if "truth" in c]:
        sharp.more(d, [{k: c[k] for k in ("id", "key", "form", "truth", "of", "pages", "file", *(x for x in ("choices", "right", "weights", "says", "tell") if x in c))} for c in held_in])
        print(f"   {sum(c['truth'] != 'same' for c in held_in)} planted faults and {sum(c['truth'] == 'same' for c in held_in)} pictures twice lie among them, for {', '.join(dict.fromkeys(c['form'] for c in held_in))}")
        names = [(f, n, [c for c in m if "truth" not in c]) for f, n, m in names]
    many = sum(len({c["key"] for _, n, m in names if n in todo for c in m if f == _}) for f in F for _ in [f])
    print(f"OK {len(todo)} pages with {many} cards" + (": " + ", ".join(f"{k} {len({c['key'] for q, n, m in names if q == k and n in todo for c in m})}" for k in F if any(q == k and n in todo for q, n, _ in names)) if todo else "")
          + (f". {len(court)} claims go to a stronger reader" if court else "") + f". About {spent:,} tokens" + (f". {waits} more cards wait, they do not fit into tokens={s['tokens']}" if waits else "")
          + (f". {held} cards wait until the first ones have been judged" if held else "") + (f". {rested} cards rest" if rested else ""))
    return 0


def run(home, W=()):
    s, _, _ = words(home, list(W))
    d, left = folder(home), ears(home)
    if left:
        import outside
        outside.listen(home, d, left)
        if left := ears(home):
            print(f"   {len(left)} pages of questions wait for somebody who can hear: {people(d, left)}")
    if left and not any(read(d / "answers" / f"{f.stem}.json") is None for f in (d / "tasks").glob("*.md")):
        return 1
    said = {w.partition("=")[0] for w in W}                    # what somebody says in this call counts more than the reader of a form
    s["readers"] = {n: {k: v for k, v in q["reader"].items() if k not in said} for n, q in forms().items() if q.get("reader")}
    return swarm.run(d, s)


def ears(home):
    """The pages for the ear that nobody has answered: [(name, its cards)]"""
    d = folder(home)
    B = read(d / "book.json") or {}
    return [(f.stem, [c for q in B.values() for c in q.values() if f.stem in c.get("pages", ())]) for f in sorted((d / "ears").glob("*.md")) if read(d / "answers" / f"{f.stem}.json") is None
            and any(f.stem in c.get("pages", ()) for q in B.values() for c in q.values())]


def people(d, left):
    """The same questions on one page for a person: listen, choose, save."""
    F, T = forms(), []
    for name, cards_ in left:
        form = F[name.rsplit("-r", 1)[0]]
        T.append(f"<h2>{html.escape(form.get('title', form['id']))}</h2><p>{html.escape(form['about'])}</p>")
        for c in cards_:
            tag = "video" if Path(c["file"]).suffix == ".mp4" else "audio"
            T.append(f"<section data-page='{name}' data-card='{c['id']}'><{tag} controls preload='none' src='cuts/{html.escape(Path(c['file']).name)}'></{tag}>" + (f"<p>{html.escape(c['say'])}</p>" if c.get("say") else ""))
            for n, q in enumerate(form["ask"]):
                T.append(f"<fieldset><legend>{html.escape(q['ask'])}</legend>" + "".join(f"<label><input type='radio' name='{name}-{c['id']}-{n}' value='{chr(65 + m)}'> {html.escape(a[0])}</label>" for m, a in enumerate(answers_of(form, c, q))) + "</fieldset>")
            T.append("</section>")
    f = d / "listen.html"
    f.write_text("<!doctype html><html lang='en'><meta charset='utf-8'><meta name='viewport' content='width=device-width'><title>Please listen</title><style>body{font:17px/1.5 system-ui,sans-serif;max-width:44rem;margin:2rem auto;padding:0 1rem;color:#222;"
                 "background:#fff}section{border-top:1px solid #ddd;padding:1rem 0}label{display:block;padding:.3rem 0}fieldset{border:0;padding:0;margin:.6rem 0}legend{font-weight:600}video,audio{width:100%}button{font:inherit;padding:.6rem 1.2rem}</style>"
                 "<h1>Please listen</h1><p>Use headphones. Nobody tells you which ones are good. What you leave open is asked again.</p>" + "".join(T) + "<p><button>Save my answers</button></p><script>document.querySelector('button').onclick=()=>{const o={};"
                 "document.querySelectorAll('section').forEach(s=>{const a=[...s.querySelectorAll('fieldset')].map(f=>(f.querySelector('input:checked')||{}).value);if(a.every(Boolean))(o[s.dataset.page]=o[s.dataset.page]||{})[s.dataset.card]=['',...a]});"
                 "const l=document.createElement('a');l.href=URL.createObjectURL(new Blob([JSON.stringify(o)]));l.download='listened.json';l.click()}</script></html>", encoding="utf-8")
    return f


def listened(home, file):
    d, A = folder(home), read(file)
    open_ = {n for n, _ in ears(home)}
    if not isinstance(A, dict) or not set(A) <= open_:
        raise Wrong(f"{file} is not what the page listen.html of this film saves, or its questions are answered already")
    for n, a in A.items():
        write(d / "answers" / f"{n}.json", a)
    print(f"OK the answers of {sum(map(len, A.values()))} files are in. Then: judge, or line.py round")
    return 0


# -------------------------------------------------------------------- the judge
def votes_of(form, c, v):
    """What one checker has said about one card -> [(question, (weight, sentence, what he sees))]"""
    out, got = [], {}
    for q, x in zip(form["ask"], v["said"]):
        A = answers_of(form, c, q)
        i = place(q, x)
        out.append((q["id"], (A[i][1], A[i][2], v["sees"]) if 0 <= i < len(A) else (1, "no clear answer", v["sees"])))
        got[q["id"]] = A[i][0] if 0 <= i < len(A) else ""
    if form.get("worked out"):                                 # what follows from several answers together, for example a left hand from the palm, the thumb and the way it points
        out += [(q, (*x, v["sees"])) for q, x in program(form["id"]).worked_out(c, got)]
    return out


def unfit(form, c, said):
    """Why these letters are no answer to these questions, or nothing: a letter that is not in the list, or two answers that cannot both be true ("against" of the form: [question, answers, other question, answers])"""
    got = {}
    for q, x in zip(form["ask"], said):
        A, i = answers_of(form, c, q), place(q, marked(q, x))
        if not 0 <= i < len(A):
            return f"{q['id']}: {str(x)[:20]!r} is not in the list"
        got[q["id"]] = A[i][0]
    return next((f"{a} and {b} cannot both be true" for a, A, b, B in form.get("against", ()) if got.get(a) in A and got.get(b) in B), "")


def stand_for(form, book):
    """In a form with "same" the cards of one piece are pictures of the same drawing at several moments. A fault that was named on three of them is one fault: one card stands for all, the one that was looked at most, then the worst. "same" lists the
    questions that do not tell what is wrong (would the audience notice it?). -> {card: the one that stands for it}"""
    named, out, heads = {}, {}, defaultdict(list)
    for k, c in book.items():
        bad = {q: x[0] for v in c["seen"] for q, x in votes_of(form, c, v) if x[0] >= 2}
        if bad:
            named[k] = (bool((c.get("court") or {}).get("said")), len(c["seen"]) + len(c.get("pages", ())), sum(bad.values()), c.get("seconds", 0)), set(bad) - set(form["same"])
    for k in sorted(named, key=lambda k: (named[k][0], k), reverse=True):
        head = next((h for h in heads[book[k]["piece"]] if named[h][1] & named[k][1] or not named[k][1]), None)
        if head:
            out[k] = head
        else:
            heads[book[k]["piece"]].append(k)
    return out


def judge(home, quiet=False):
    """-> {form: {key: result}}. One checker who names a fault is a doubt; two are a fault; one against two is a look."""
    d, F, out = folder(home), forms(), defaultdict(dict)
    B, left, odd = read(d / "book.json") or {}, 0, []
    was_book, known = copy.deepcopy(B), read(d / "known.json") or {}
    for name, book in B.items():
        if name not in F:
            continue
        ask = F[name]["ask"]
        for c in book.values():
            for n in list(c.get("pages", ())):
                a = read(d / "answers" / f"{n}.json")
                if a is None:                                  # not there, or not to be read: "run" asks this page again, so its cards wait for it and get no second page
                    continue
                blind = n in known and not fair(F[name], known[n], a)      # whoever misjudges the two known ones on his page is not believed about the others: they are asked again
                a = a.get(c["id"]) if isinstance(a, dict) and not blind else None
                c["pages"].remove(n)
                if isinstance(a, list) and len(a) > len(ask) and all(isinstance(x, (str, int, float)) for x in a) and (why := unfit(F[name], c, a[1:])):
                    odd.append(f"{n}: {c['id']} {why}")        # that is no answer to this question: the card is asked again, as if nobody had looked
                    left += 1
                elif isinstance(a, list) and len(a) > len(ask) and all(isinstance(x, (str, int, float)) for x in a):
                    c["seen"].append({"by": n, "sees": str(a[0])[:120], "said": [marked(q, x) for q, x in zip(ask, a[1:])]})
                else:
                    left += 1
            c["asked"] = bool(c.get("pages"))
        lead, beside = {}, defaultdict(dict)                   # {card: the one that stands for it}, {(piece, question): {page: what its checker has named there}}
        if "same" in F[name]:
            for c in book.values():
                for v in c["seen"]:
                    for q, x in votes_of(F[name], c, v):
                        if x[0] >= 2:
                            beside[c["piece"], q][v["by"]] = x
            lead = stand_for(F[name], book)
        for c in book.values():
            if not c["seen"]:
                continue
            votes = defaultdict(list)                          # (question) -> the weights and sentences of all who looked
            for v in c["seen"]:
                for q, x in votes_of(F[name], c, v):
                    votes[q].append(x)
            worst, says, doubt = 0, [], False
            grade = {q["id"] for q in ask if q.get("grade")}
            for q, V in votes.items():
                if q in grade:                                 # a grade needs no second look and no judge: the lowest one counts. Asked "is it so?" about hands, the same eyes let most of the weak ones pass
                    if (low := max(V, key=lambda v: v[0]))[0]:
                        worst = max(worst, low[0])
                        says += [low[1] + (f" ({low[2]})" if low[2] else "")]
                    continue
                bad = [v for v in V if v[0] >= 2]
                if len(bad) == 1:                              # the same thing, named by somebody else on another picture of this piece: that is the second look, and it is paid already
                    mine = {v["by"] for v in c["seen"]}
                    other = [v for n, v in beside.get((c["piece"], q), {}).items() if n not in mine][:1]
                    V, bad = V + other, bad + other
                if len(bad) >= 2 and len(bad) * 2 > len(V):
                    worst = max(worst, max(v[0] for v in bad))
                    says += [bad[0][1] + (f" ({bad[0][2]})" if bad[0][2] else "")]
                elif len(bad) == 1 and len(V) < 3 or len(bad) * 2 == len(V) and bad:
                    doubt = True
                    says += [bad[0][1] + (f" ({bad[0][2]})" if bad[0][2] else "")]
                elif bad or any(v[0] == 1 for v in V):
                    w = bad or [v for v in V if v[0] == 1]
                    if bad or len(w) * 2 > len(V) or F[name].get("each"):      # about necks, arms and hands that nobody has measured a "no" is never outvoted: somebody looks
                        worst = max(worst, 1)
                        says += [w[0][1] + (f" ({w[0][2]})" if w[0][2] else "")]
            if not F[name].get("measured", {}).get("found"):       # nobody knows how much this question finds and how often it cries wolf: it may make a remark, never an order
                worst = min(worst, 1)
            say, waits, by = "; ".join(dict.fromkeys(says))[:400], False, f"{len(c['seen'])} checkers"
            doubt = doubt and not ("same" in F[name] and worst > 1)      # two have named something on this piece. Whether they mean the same arm, the judge sees
            if worst > 1 and not doubt and not F[name].get("ear") and not graded(F[name]):      # nobody gets an order before a stronger reader, who knows what the film wants there, has said that it is so
                q = c.get("court")
                if not q or q["of"] != sha(c["hash"], say):
                    q = c["court"] = {"of": sha(c["hash"], say), "say": say, "page": "", "said": "", "why": ""}
                if q["page"] and (a := read(d / "answers" / f"{q['page']}.json")) is not None:
                    a = a.get(c["id"]) if isinstance(a, dict) else None
                    if isinstance(a, list) and len(a) > 1 and str(a[1]).strip()[:1].upper() in "ABCDE"[:len(COURT)]:
                        q.update(why=str(a[0])[:160], said=str(a[1]).strip()[:1].upper())
                    else:
                        left += 1
                    q["page"] = ""
                if q["said"]:
                    worst = COURT[ord(q["said"]) - 65][1]
                    by += " and a judge"
                    say += f" [the judge: {q['why']}]" if q["why"] else ""
                else:
                    waits = True
            elif c.get("court"):
                c.pop("court")
            if (k := lead.get(c["key"])):                      # one of them is asked again and goes before the judge, for all pictures of the piece on which the same thing was named
                c.pop("court", None)
                waits, worst, doubt, c["like"] = unsettled(book[k]) or waits, 0, False, k
            else:
                c.pop("like", None)
            c["doubt"], c["ok"] = doubt, not worst and not doubt
            out[name][c["key"]] = {"piece": c["piece"], "shot": c["shot"], "print": c["print"], "ok": None if doubt or waits or c["asked"] else worst < 1, "weight": 0 if doubt or waits else worst, "say": say if worst or doubt else "",
                                   "picture": c["file"], "by": by, "sees": [v["sees"] for v in c["seen"]][:3]}
        for k, r in out[name].items():                         # what stands for others was judged after some of them
            if (q := book[k].get("like")) and q in out[name]:
                r.update(ok=None if out[name][q]["ok"] is None else True, weight=0, say="")
    for name, R in out.items():                                # the same two things in the other order: whoever always says "the first" has said nothing
        for k, r in R.items():
            if (t := B[name][k].get("twin")) and not (t in R and (R[t]["weight"] or R[t]["ok"] is None)) and (r["weight"] or r["ok"] is None):
                r.update(weight=0, ok=True if t in R else None, say="")
                B[name][k].update(doubt=False, ok=True)
    write_mine(d / "book.json", was_book, B)
    remember(d, B)
    said = sharp.told(sharpness(d, F, B))
    if not quiet and said:
        print(said)
    if not quiet:
        R = [(n, k, r) for n, q in out.items() for k, r in q.items()]
        for n, k, r in sorted(R, key=lambda x: -x[2]["weight"]):
            if r["weight"]:
                print(f"{('', 'look ', 'FAULT', 'FAULT')[r['weight']]} {n:10} {k}: {r['say']}   {r['picture']}")
        two = sum(bool(c.get("doubt")) or bool(c.get("court") and not c["court"]["said"]) for q in B.values() for c in q.values())
        if odd:
            print(f"{len(odd)} answers do not fit their question and are asked again: " + "; ".join(odd[:5]))
        print(f"{len(R)} cards were looked at, {sum(r['weight'] > 1 for _, _, r in R)} faults, {sum(r['weight'] == 1 for _, _, r in R)} to look at" + (f". {two} wait for another look: make and run once more" if two else "")
              + (f". {left} answers were missing" if left else ""))
    return out


# -------------------------------------------------------------------- is the checker any good?
def real_ones(name, form, here, cuts):
    """Every fault that was repaired is a question for the exam: the picture that somebody has named, and the same place after the repair. Never both on one card.
    A gate that shows several places on a card has pairs([(name, picture, was it named)], folder); for all others a picture is a card, and any answer that names a fault is right."""
    import cv2
    both = [(f.stem[:-4], cv2.imread(str(f)), f.stem.endswith("_old")) for f in sorted(here.iterdir()) if f.stem.endswith(("_old", "_new")) and f.suffix.lower() in (".png", ".jpg")]
    if not any(q[2] for q in both) or all(q[2] for q in both):
        raise Wrong(f"{here} needs pictures NAME_old.png, which somebody has named, and NAME_new.png, the same place after the repair")
    dice = random.Random(len(both))
    names = sorted({q[0] for q in both})
    dice.shuffle(names)
    first = {n: i % 2 for i, n in enumerate(names)}            # half of them come first as they were, the other half as they are now
    both.sort(key=lambda q: (q[2] == bool(first[q[0]]), names.index(q[0])))
    if hasattr(program(name), "pairs"):
        return program(name).pairs(both, cuts)
    Path(cuts).mkdir(parents=True, exist_ok=True)
    out, wrong = [], {q["id"]: [m for m, a in enumerate(q.get("answers", ())) if a[1] >= 2] for q in form["ask"]}
    for i, (n, im, bad) in enumerate(both):
        file = Path(cuts) / f"{sha(name, n, bad)[:10]}.jpg"
        cv2.imwrite(str(file), im)
        out.append((dict(key=f"{n}{'*' if bad else ''}", shot="exam", file=str(file), seconds=1), {form["ask"][0]["id"]: wrong[form["ask"][0]["id"]]} if bad else {}))
    return out


def exam(name, W=()):
    """Planted faults among healthy cards. Nothing of the film; a folder of its own that is thrown away, except the sheet."""
    form = forms([name])[name]
    said = {k: [w[len(k) + 1:] for w in W if w.startswith(f"{k}=")] for k in ("pairs", "marks")}
    real, W = said["pairs"], [w for w in W if not w.startswith(("pairs=", "marks="))]
    if said["marks"]:
        home = Path(said["marks"][0])
        T = read(home / "truth.json")
        if not T:
            raise Wrong(f"{home} is no exam: cards.py exam {name} pages")
        return marks(name, form, home, T["truth"], T["real"])
    if not real and not hasattr(program(name), "planted"):
        raise Wrong(f"gates/{name}.py has no planted(folder): nobody can say how much this question finds")
    home = Path(tempfile.mkdtemp(prefix=f"exam-{name}-"))
    ear, W = [w[5:] for w in W if w.startswith("ears=")], [w for w in W if not w.startswith("ears=")]      # ears=NAME: these sounds, made from the example film, may go to this critic
    write(home / "about.json", {"title": "exam", "checkers": {"level": "light", "tokens": 10 ** 7}, **({"ears": {"who": ear[0], "yes": "an exam with sounds of the example film"}} if ear else {})})
    truth, stock = {}, []
    for c, t in real_ones(name, form, Path(real[0]), folder(home) / "cuts") if real else program(name).planted(folder(home) / "cuts"):
        stock.append(c)
        truth[c["key"]] = t
    make(home, [f"only={name}", *(w for w in W if w != "pages")], stock={name: stock})
    write(home / "truth.json", {"truth": truth, "real": bool(real)})
    if "pages" in W:
        print("\n".join(f'   Read {f} and do exactly what it says.' for f in sorted((folder(home) / "tasks").glob("*.md"))) + f"\nWhen all have answered: cards.py exam {name} marks={home}")
        return 0
    return 2 if run(home, W) == 2 else marks(name, form, home, truth, bool(real))


def marks(name, form, home, truth, real):
    """What the checkers have said against what is true."""
    judge(home, quiet=True)
    B, hit, wolf, miss = read(folder(home) / "book.json")[name], [], [], []
    if not any(c["seen"] for c in B.values()):
        print(f"LOOK {name}: nobody has answered, so nobody knows how much this question finds. {folder(home)}")
        return 1
    for k, c in B.items():
        for v in c["seen"]:
            for q, x in zip(form["ask"], v["said"]):
                A, want = answers_of(form, c, q), truth[k].get(q["id"])
                i = place(q, x)
                named = 0 <= i < len(A) and A[i][1] >= 2
                if want == "either":                           # the planted fault touches this question too: no answer to it is wrong
                    continue
                if want:                                       # a fault was planted for this question
                    (hit if named else miss).append((k, A[i][0] if 0 <= i < len(A) else x, v["sees"]))
                elif named:
                    wolf.append((k, A[i][0], v["sees"]))
    healthy = sum(1 for k, c in B.items() for v in c["seen"] for q in form["ask"] if not truth[k].get(q["id"]))
    for t, L in ("MISSED", miss), ("CRIED WOLF", wolf):
        for x in L:
            print(f"  {t}: {x[0]}: {x[1]} ({x[2]})")
    print(f"{'OK' if len(hit) >= .8 * (len(hit) + len(miss)) and len(wolf) <= .1 * max(1, healthy) else 'LOOK'} {name}: {len(hit)} of {len(hit) + len(miss)} {'real' if real else 'planted'} faults found, {len(wolf)} false alarms in {healthy} healthy answers"
          f". Cards and answers: {folder(home)}")
    return 0


WHERE = "own films only", "foreign films only"


def where(q):
    """Some questions need the drawings and charts of this skill, some are for films of which there is only the file. Words for the lists, or nothing."""
    return next((k for k in WHERE if q.get(k)), "")


def show():
    for n, q in forms().items():
        e = q.get("measured", {})
        print(f"{n:12} {q.get('station', ''):8} {q['finds']}" + (f"   ({where(q)})" if where(q) else "")
              + (f"   [{e.get('found') or e['tried']} found, {e['wolf']} false alarms{', planted: ' + e['planted'] if e.get('planted') else ''}, {e['model']}]" if e else "   [never examined]"))
    return 0


def main(W):
    if W == ["list"]:
        return show()
    if len(W) < 2 or W[0] not in ("make", "run", "judge", "exam", "listened"):
        print(__doc__)
        return 2
    if W[0] == "listened" and len(W) == 3:
        return listened(Path(W[1]).resolve(), W[2])
    if W[0] == "exam":
        return exam(W[1], W[2:])
    if W[0] == "judge":
        R = judge(Path(W[1]).resolve())
        return int(any(r["weight"] or r["ok"] is None for q in R.values() for r in q.values()))
    return {"make": make, "run": run}[W[0]](Path(W[1]).resolve(), W[2:])


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (Wrong, swarm.Wrong) as e:
        sys.exit(print(f"CANNOT RUN: {e}") or 2)
