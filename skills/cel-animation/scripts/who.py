#!/usr/bin/env python3
"""Who is where, in a film that nobody knows: a small checker reads the box, the head and the clothes of every person off a ruler. Afterwards every question about people can look at any film.

  who.py make  FILM [SHOT ...] [WORDS]     one picture of every shot that nobody has read yet, on pages for the checkers; says what they cost
  who.py run   FILM [WORDS]                starts the checkers. No Claude Code? Give each page in FILM/out/line/who/tasks to a helper of your own with nothing but "Read PAGE and do exactly what it says."
  who.py read  FILM                        FILM/joints.json: {"SHOT_PICTURE": {"p1": {"box", "hair_top", "chin", "wears", "seen", "whole"}}} in pixels of a picture 1920 wide; p1 is the one farthest to the left
  who.py names FILM                        one page: which of these people are the same person, and which name of the column who (shots.csv) is theirs? Then run and read once more: FILM/names.json, in which you
                                           may correct a name or say better who somebody is. It stays. "" is: nobody can tell
  who.py show  FILM OUT.jpg [SHOT ...]     the boxes drawn into the pictures: look at it once
  who.py swarm FILM [SHOT ...]             the same people for the swarm of arms, hands and necks: FILM/out/swarm with pictures/ and people.csv. Then swarm.py points, run, make, run, judge with this folder

WORDS   tokens=300000  model=sonnet  effort=low  at_once=5      at=.1,.9     other moments of each shot than its middle, as parts of its length
line.py does make, run and read by itself for a film that was not made with this skill. Between the pictures that were read, a program follows the people (follow).
Ends with 0 = OK, 1 = LOOK, 2 = CANNOT RUN."""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import copy
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import cv2
import numpy as np
import cards                                                   # noqa: F401  it finds the gates
import swarm
from books import write_mine
from material import Material, Wrong, read, write

WIDE, MANY, MOST = 720, 14, 6                                  # width of a picture on a page, pictures on a page, people in a picture: more than six are a crowd
STANDS, FITS = 2.5, .97                                        # grey levels of 255 between two pictures of a person who has not moved; as alike as this in the same size, and no other size is tried
FACE = 90                                                      # so high is a head, in a picture 1920 wide, whose face one can read
SURE = .75                                                     # how much alike a person must be to count as found again (1 = the same). In the example film the right places had .82 and more, somebody who was just getting up .71 at a wrong one
ABOUT = ["# Where are the people?", "",
         "Each picture is one moment of a drawn film, in a frame with rulers: x from the ruler above, y from the ruler at the left. Write down every person, also those from behind and those who are cut by the edge.",
         f"At most {MOST}, the largest first; the others are a crowd. Animals and things are no people. If there is nobody, write [].", "", "## How to work",
         "- First this page, then ALL pictures in one single turn, one Read call for each. Then write the answers. Nothing else.",
         "- Take your time with the numbers: read each edge from the ruler on its own side, do not guess from the look of the whole.", "", "## What to write",
         "For each person eight things:",
         '1. what one sees of them, at most eight words: man, woman or child, hair, the clothes and their colour ("old man, grey hair, green shirt"). A film has the same words for the same person',
         "2. to 5. the box: left, top (top of the hair or hat), right, bottom (the lowest part of the person that is in the picture: feet, or the edge)",
         "6. y of the chin. null if the head is not in the picture",
         '7. "front", "side" or "back": how the head is turned',
         '8. "feet" if the feet are in the picture, else "cut"', "", '{"NAME": [["old man, grey hair, green shirt", 410, 60, 505, 360, 112, "side", "feet"], ...], "NEXT NAME": [], ...}', ""]

NAMES = """# Who is who?

Somebody has described the people in one picture of each shot of a drawn film, from left to right, and knew none of them. Say who each one is. Read this page only; there are no pictures.

- Behind the number of a shot stands who is in it, as far as somebody has written that down, and what happens. Of these names, and no others, each person of this shot gets one. Not everybody of the list is described: some are small or turn their back.
- Look at the whole film before you decide. One person wears the same clothes over many shots in a row, and may change them later. A shot with one name and one person tells you what that person looks like. The same words may mean two people who look alike: then the clothes and what happens decide.
- If no name is written down in the whole film, find out yourself who is the same person, and give each one short name of one word.
- Somebody of a crowd, or you cannot tell: "". Where a name stands already behind "=", it is right: leave this number out of your answer.

Write this one JSON object with the Write tool into FILE. Then reply with one line: how many people.
{"people": {"NAME": "who this is, for somebody who has not seen the film: looks, clothes, what they are in the story, at most 15 words", ...}, "who": {"1": "NAME", "2": "", ...}}

## Shots
"""


def folder(m):
    d = m.out / "who"
    for x in ("tasks", "answers", "cuts"):
        (d / x).mkdir(parents=True, exist_ok=True)
    return d


def words(home, W):
    at = [float(x) for w in W if w.startswith("at=") for x in w[3:].split(",")]
    s, rest = swarm.settings(Path(home).resolve(), ["effort=low", *[w for w in W if not w.startswith("at=")]])
    return s, rest, at or [.5]


def make(m, shots=(), at=(.5,), tokens=300000):
    if m.made:
        raise Wrong("the skill has made this film: it knows where everybody is")
    d, J = folder(m), read(m.home / "joints.json") or {}
    book = read(d / "book.json") or {}
    was = copy.deepcopy(book)
    S = [s for s in m.shots() if not shots or s["shot"] in shots]
    if lost := set(shots) - {s["shot"] for s in S}:
        raise Wrong(f"there is no shot {', '.join(sorted(lost))}")
    todo = []
    for s in S:
        for k in at:
            f = round((s["n"] - 1) * k)
            key = f"{s['shot']}_{f:03d}"
            if key not in J and book.get(key, {}).get("print") != s["print"]:
                todo.append((key, s["shot"], f, s["print"]))
    P, names, spent = m.pictures([(a, f) for _, a, f, _ in todo], WIDE), [], 0
    first = 1 + max([int(f.stem.split("-")[1]) for f in (d / "tasks").glob("who-*.md")] or [0])
    todo = [q for q in todo if (q[1], q[2]) in P]
    for n, a in enumerate(range(0, len(todo), MANY)):
        part, name, L = todo[a:a + MANY], f"who-{first + n}", []
        price = swarm.SMALL + sum((P[x, f].shape[1] + 88) * (P[x, f].shape[0] + 88) // 750 + 150 for _, x, f, _ in part)
        if names and spent + price > tokens:
            print(f"{len(todo) - a} more pictures wait, they do not fit into tokens={tokens}")
            break
        spent += price
        for i, (key, x, f, pr) in enumerate(part):
            file = d / "cuts" / f"{key}.jpg"
            cv2.imwrite(str(file), swarm.ruler(P[x, f]), [cv2.IMWRITE_JPEG_QUALITY, 90])
            L.append(f"- {name[4:]}{chr(97 + i)}: {file}")
            book[key] = {"print": pr, "page": name, "id": f"{name[4:]}{chr(97 + i)}", "shot": x, "f": f, "k": 1920 / P[x, f].shape[1]}
        (d / "tasks" / f"{name}.md").write_text("\n".join([*ABOUT, f"Write this one JSON object with the Write tool into {d / 'answers' / (name + '.json')}. Then reply with one line: how many pictures.", "", "## Pictures", *L]) + "\n", encoding="utf-8")
        names.append(name)
    write_mine(d / "book.json", was, book)
    print(f"OK {len(names)} pages with {min(len(todo), len(names) * MANY)} pictures. About {spent:,} tokens")
    return 0


def person(q, k, e=swarm.EDGE):
    """One line of the checker -> what joints.json keeps. None if it cannot be a person."""
    try:
        w, x0, y0, x1, y1, chin, seen, whole = (list(q) + [None] * 8)[:8]
        x0, y0, x1, y1 = ((float(v) - e) * k for v in (x0, y0, x1, y1))
    except (TypeError, ValueError):
        return None
    x0, y0 = max(x0, 0.), max(y0, 0.)
    if x1 - x0 < 8 or y1 - y0 < 8:
        return None
    r = lambda v: round(v, 1)
    chin = (chin - e) * k if isinstance(chin, (int, float)) and y0 < (chin - e) * k < y1 else None
    x = (x0 + x1) / 2
    return {"box": [r(v) for v in (x0, y0, x1, y1)], "hair_top": [r(x), r(y0)], "chin": [r(x), r(chin)] if chin else None, "right": None, "left": None, "wears": str(w)[:80], "seen": seen if seen in ("front", "side", "back") else "front",
            "whole": whole == "feet"}


def take(m):
    """The answers -> joints.json of the film. What somebody has written there by hand stays."""
    d = folder(m)
    J, book, left, n = read(m.home / "joints.json") or {}, read(d / "book.json") or {}, 0, 0
    was = copy.deepcopy((J, book))
    now = {s["shot"]: s["print"] for s in m.shots()}
    for key, b in book.items():
        if now.get(b["shot"]) != b["print"]:                   # this shot is another one now
            if b.get("read"):
                J.pop(key, None)
            continue
        A = read(d / "answers" / f"{b['page']}.json")
        if b.get("read") or A is None:
            left += not b.get("read")
            continue
        if not isinstance(A.get(b["id"]), list):
            left += 1
            continue
        P = sorted(filter(None, (person(q, b["k"]) for q in A[b["id"]] if isinstance(q, list))), key=lambda q: q["box"][0] + q["box"][2])
        J[key] = {f"p{i}": q for i, q in enumerate(P, 1)}
        b["read"], n = True, n + 1
    write_mine(m.home / "joints.json", was[0], J, indent=0)
    write_mine(d / "book.json", was[1], book)
    called(m, d)
    lost = unseen(m, J)
    print(f"{'OK' if not left and not lost else 'LOOK'} {n} pictures read, {sum(len(v) for v in J.values())} people in {len(J)} pictures" + (f". {left} pictures have no answer yet" if left else "")
          + (f". Nobody was found in {len(lost)} shots although the shot list names somebody: {' '.join(lost[:30])}{' ...' if len(lost) > 30 else ''}. Questions about people pass over them, so they are NOT checked: look at them yourself, large. "
             "Only armsseen asks about whole pictures" if lost else ""))
    return int(bool(left))


def unseen(m, J):
    """Shots in which the shot list names somebody and nobody was found. In a finished film 123 of 347 shots had counted as checked that way, and the director stumbled over an arm in one of them"""
    read_ = {}
    for k, v in J.items():
        read_.setdefault(k.rpartition("_")[0], []).append(v)
    return [s["shot"] for s in m.shots() if [w for w in s.get("people") or () if str(w).strip() not in ("", "-")] and s["shot"] in read_ and not any(read_[s["shot"]])]


# -------------------------------------------------------------------- who is who
def _faces(m):
    """[(the shot, the picture, p1, what is read there, its name in names.json)] of everybody whose face one can read. The name in the file has the clothes in it: whoever was read anew is asked about anew."""
    return [(s, int(f), w, q, f"{k}-{w}: {q.get('wears', '')}") for k, P in m.joints().items() for s, _, f in [k.rpartition("_")] for w, q in P.items() if q.get("seen") != "back" and _large(q)]


def _large(q):
    return bool(q.get("hair_top") and q.get("chin")) and q["chin"][1] - q["hair_top"][1] >= FACE


def names(m):
    """The page for all who have no name yet. The others stand on it too as soon as one is missing: without them nobody can say who that is."""
    if m.made:
        raise Wrong("the skill has made this film: it knows who everybody is")
    if not (F := _faces(m)):
        raise Wrong(f"nobody knows yet where the people are. First who.py make {m.home}, run, read")
    d, N = folder(m), (read(m.home / "names.json") or {}).get("who", {})
    if all(k in N for *_, k in F):
        print(f"OK everybody has a name: {m.home / 'names.json'}")
        return 0
    L, i, name = [], 0, f"names-{1 + len(list((d / 'tasks').glob('names-*.md')))}"
    for s in m.shots():
        if mine := [q for q in F if q[0] == s["shot"]]:
            here = list(dict.fromkeys(s["people"] or [q["who"] for q in s["says"]]))
            L.append(f"\n{s['shot']} ({' '.join(here) or 'nobody is written down'}) {s['what'][:200]}".rstrip())
            for *_, k in mine:
                i += 1
                L.append(f"- {i}: {k}" + (f" = {N[k]}" if N.get(k) else ""))
    text = NAMES.replace("FILE", str(d / "answers" / f"{name}.json")) + "\n".join(L) + "\n"
    (d / "tasks" / f"{name}.md").write_text(text, encoding="utf-8")
    print(f"OK one page with {i} people. About {swarm.SMALL + len(text) // 3 + 12 * i:,} tokens. Then who.py run {m.home}, who.py read {m.home}")
    return 0


def called(m, d):
    """The answers -> names.json. What stands there already stays: a person may have written it."""
    N = read(m.home / "names.json") or {}
    was, people, who = len(N.get("who", {})), N.setdefault("people", {}), N.setdefault("who", {})
    here = {s["shot"]: s["people"] for s in m.shots()}
    word = lambda n: "_".join(str(n or "").split())
    for f in sorted((d / "tasks").glob("names-*.md")):
        A = read(d / "answers" / f"{f.stem}.json")
        if not isinstance(A, dict) or not isinstance(A.get("who"), dict):
            continue
        for i, k, shot in re.findall(r"^- (\d+): ((\S+)_\d+-[^\s:]+: .*?)(?: = \S+)?$", f.read_text(encoding="utf-8"), re.M):
            if i in A["who"]:
                n = word(A["who"][i])
                who.setdefault(k, n if n in here.get(shot, ()) or not here.get(shot) else "")
        for n, about in (A.get("people") or {}).items():
            people.setdefault(word(n), str(about))
    if len(who) > was:
        write(m.home / "names.json", N, indent=0)
        print(f"OK {len(who) - was} people have been given their names, {sum(not n for n in who.values())} of {len(who)} are nobody we know: {m.home / 'names.json'}")


def faces(m):
    """-> {shot: {name: (the picture that was read, p1)}}, the largest if two have the same name; "" are those whom nobody can name. Of a film of this skill the name is the one of the table."""
    out = {}
    if m.made:
        for s in m.shots():
            out[s["shot"]] = {w: (s["n"] // 2, w) for w, q in m.people(s["shot"], s["n"] // 2).items() if _large(q["joints"])}
        return out
    F, N = _faces(m), (read(m.home / "names.json") or {}).get("who", {})
    if not F:
        raise Wrong(f"nobody knows yet where the people are. First who.py make {m.home}, run, read (it says what that costs), then who.py names {m.home}, run, read")
    if not any(N.get(k) for *_, k in F):
        raise Wrong(f"nobody knows yet who is who. First who.py names {m.home}, run, read: one small page")
    for s, f, w, q, k in sorted(F, key=lambda q: q[3]["chin"][1] - q[3]["hair_top"][1], reverse=True):
        out.setdefault(s, {}).setdefault(N.get(k, ""), (f, w))
    return out


def about(m, name):
    return swarm._wears(m.home, name) if m.made else (read(m.home / "names.json") or {}).get("people", {}).get(name, "")


# -------------------------------------------------------------------- between the pictures that were read
def follow(m, shot, f, P=None):
    """Where the people of this shot are on another picture than the one that was read: {who: like joints.json}. Whoever cannot be found again is left out. P: both pictures, 480 wide, if you have them: to open them takes longer than to look."""
    J = m.joints()
    known = sorted((int(k.rpartition("_")[2]) for k in J if k.rpartition("_")[0] == shot), key=lambda g: abs(g - f))
    if not known:
        return {}
    if known[0] == f:
        return J[f"{shot}_{f:03d}"]
    memory = m.__dict__.setdefault("_followed", {})
    if (shot, f) in memory:
        return memory[shot, f]
    g, out, W = known[0], {}, 480
    P = P or m.pictures([(shot, g), (shot, f)], W)
    if (shot, g) in P and (shot, f) in P:
        a, b, k = P[shot, g], P[shot, f], W / 1920
        h, w = a.shape[:2]
        for who, q in J[f"{shot}_{g:03d}"].items():
            x0, y0, x1, y1 = (max(0, round(q["box"][0] * k)), max(0, round(q["box"][1] * k)), min(w, round(q["box"][2] * k)), min(h, round(q["box"][3] * k)))
            y1 = min(y1, y0 + max(16, round(.75 * (y1 - y0))))      # legs walk, head and body stay alike
            if x1 - x0 < 6 or y1 - y0 < 8:
                continue
            if float(np.abs(a[y0:y1, x0:x1].astype(np.int16) - b[y0:y1, x0:x1]).mean()) < STANDS:      # most drawings stand: nothing to look for
                out[who] = {**q, "right": None, "left": None, "found": 1.}
                continue
            best = (-1., 0, 0, 1.)
            for z in (1., .9, 1.11, .8, 1.25):
                if z != 1. and best[0] > FITS:
                    break
                t = cv2.resize(a[y0:y1, x0:x1], None, fx=z, fy=z, interpolation=cv2.INTER_AREA)
                th, tw = t.shape[:2]
                if th >= h or tw >= w:                         # as large as the picture: only the middle of it is looked for
                    c = min(1., .8 * h / th, .8 * w / tw)
                    oy, ox = int(th * (1 - c) / 2), int(tw * (1 - c) / 2)
                    t = t[oy:oy + int(th * c), ox:ox + int(tw * c)]
                else:
                    oy = ox = 0
                R = cv2.matchTemplate(b, t, cv2.TM_CCOEFF_NORMED)
                cx, cy = x0 * z + (x0 + x1) / 2 * (1 - z) + ox, y0 * z + (y0 + y1) / 2 * (1 - z) + oy
                yy, xx = np.mgrid[:R.shape[0], :R.shape[1]]
                R = R - .25 * np.hypot(xx - cx, yy - cy) / w - .05 * abs(np.log(z))      # nearer is likelier than far
                j = np.unravel_index(int(np.argmax(R)), R.shape)
                if R[j] > best[0]:
                    best = (float(R[j]), j[1] - ox, j[0] - oy, z)
            s, x, y, z = best
            if s < SURE:
                continue
            go = lambda v: None if v is None else [round((v[0] - x0 / k) * z + x / k, 1), round((v[1] - y0 / k) * z + y / k, 1)]
            B = q["box"]
            (l, o), (r, u) = go(B[:2]), go(B[2:])
            out[who] = {**q, "box": [l, o, r, u], "hair_top": go(q["hair_top"]), "chin": go(q["chin"]), "right": None, "left": None, "found": round(s, 2)}
    memory[shot, f] = out
    return out


# -------------------------------------------------------------------- to look at, and for the swarm
def show(m, file, shots=()):
    J, T = m.joints(), []
    K = [k for k in J if not shots or k.rpartition("_")[0] in shots]
    P = m.pictures([(k.rpartition("_")[0], int(k.rpartition("_")[2])) for k in K], 640)
    for k in K:
        s, _, f = k.rpartition("_")
        p = P[s, int(f)].copy()
        for i, (w, q) in enumerate(J[k].items()):
            c = ((40, 40, 230), (40, 170, 40), (230, 90, 30), (0, 170, 230), (200, 40, 200), (150, 150, 0))[i % 6]
            x0, y0, x1, y1 = (round(v / 3) for v in q["box"])
            cv2.rectangle(p, (x0, y0), (x1, y1), c, 2)
            if q["chin"]:
                cv2.line(p, (x0, round(q["chin"][1] / 3)), (x1, round(q["chin"][1] / 3)), c, 1)
            cv2.putText(p, f"{w} {q['wears'][:34]}", (max(0, x0), min(p.shape[0] - 6, y0 + 14 + 14 * i)), 0, .42, c, 1, cv2.LINE_AA)
        T.append(p)
    from material import card
    print(card(file, T, across=5, letters=K))
    return 0


def to_swarm(m, shots=(), least=.3):
    """Pictures and people.csv for swarm.py: everybody who is large enough to have hands one can count. Has a program of the film written the joints? Then the people have names of their own, and nobody needs to read a point off a ruler."""
    d, J, R, own = m.home / "out" / "swarm", m.joints(), [], m.limbs_known()
    (d / "pictures").mkdir(parents=True, exist_ok=True)
    K = [k for k in J if not shots or k.rpartition("_")[0] in shots]
    if own and shots and (d / "people.csv").exists():          # the others were asked before and stay
        R = [r for r in swarm.rows(d) if r["picture"].rpartition("_")[0] not in shots]
    A = {k: v for k, v in (read(d / "joints.json") or {}).items() if own and shots and k.rpartition("_")[0] not in shots}
    parts, small = {"right", "left", "neck"}, lambda q: parts <= set(q.get("same") or ()) and not any(q["same"].values())      # whoever wrote the joints says that nobody can see anything of these
    for k in K:
        s, _, f = k.rpartition("_")
        big = [(w, q) for w, q in J[k].items() if min(q["box"][3], 1080) - max(q["box"][1], 0) > least * 1080 and not small(q)]
        if not big:
            continue
        high = 9999
        if any(not parts <= set(q.get("same") or ()) for _, q in big):      # else every drawing in it is counted with another picture
            p = m.pictures([(s, int(f))], 1920)[s, int(f)]
            cv2.imwrite(str(d / "pictures" / f"{k}.png"), p)
            high = p.shape[0]
        for w, q in big:
            x0, y0, x1, y1 = q["box"]
            e = .06 * (y1 - y0)
            if own:
                A.setdefault(k, {})[w] = {a: q[a] for a in ("hair_top", "chin", "right", "left", "neck_l", "neck_r", "cloth", "neckline", "neck", "same") if a in q}
            R.append(dict(picture=k, person=w if own else f"{s}-{w}", wears=q["wears"], x0=round(max(0, x0 - e)), y0=round(max(0, y0 - e)), x1=round(min(1920, x1 + e)), y1=round(min(high, y1 + e)), seen="back" if q["seen"] == "back" else "front",
                          stands=m.shot(s)["n"], why="", follow=""))
    swarm.write_rows(d, R)
    if own:
        write(d / "joints.json", A)
    print(f"OK {len(R)} people in {len({r['picture'] for r in R})} pictures. " + (f"Their joints are known. Then: swarm.py make {d}, run, judge, or the line does it" if own else f"Then: swarm.py points {d}, run, make, run, judge"))
    return 0


def main(W):
    if len(W) < 2 or W[0] not in ("make", "run", "read", "names", "show", "swarm"):
        print(__doc__)
        return 2
    m = Material(W[1])
    if W[0] == "read":
        return take(m)
    if W[0] == "names":
        return names(m)
    if W[0] == "show":
        return show(m, W[2], W[3:])
    if W[0] == "swarm":
        return to_swarm(m, W[2:])
    s, shots, at = words(m.home, W[2:])
    return make(m, shots, at, int(s["tokens"])) if W[0] == "make" else swarm.run(folder(m), s)


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (Wrong, swarm.Wrong) as e:
        sys.exit(print(f"CANNOT RUN: {e}") or 2)
