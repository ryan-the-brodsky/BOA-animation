#!/usr/bin/env python3
"""swarm.py: every arm, every hand and every neck of every person, looked at by somebody who did not draw it. Small checkers answer narrow questions with letters; this program judges.
Page: references/joint-swarm.md (when, what each level finds and costs). Nothing that costs anything starts before "run".

A film made with this skill (it knows all joints by itself):
  swarm.py film  FILM [SHOT ...] [WORDS]       cuts out every arm, hand and neck: held drawings, and every sixth drawing of a movement. For every arm also the first and the last picture in which it is
                                               seen at the edge of the frame or before the body, the middle of each of its movements, and every second drawing in which a thing somebody holds
                                               covers their shoulder: there one question only, "where does this arm go?" Says what it costs
  swarm.py run   FILM [WORDS]                  starts the checkers, prints the tokens they really used
  swarm.py judge FILM                          FILM/out/swarm/faults.csv and faults-1.jpg ...

Any other film or picture, in a folder of its own:
  swarm.py new    FOLDER FILM.mp4 N [N ...]    takes the pictures N out of a film (or: new FOLDER A.png B.png). Then fill in people.csv, one line for EVERY person in EVERY picture:
                                               wears = a few words, x0 y0 x1 y1 = box from the hair to below the hands, seen = front or back
  swarm.py new    FOLDER FILM.mp4 between [SHOTS.csv]     the same for a film whose joints nobody knows: in every shot the first and the last picture in which something moves at the edge of the
                                               frame, and the middle of every movement. FOLDER/moments.csv says why each was taken
  swarm.py points FOLDER, then run FOLDER      a checker reads the places of the joints. Your own program knows them? Then write FOLDER/joints.json instead (below)
  swarm.py make   FOLDER [WORDS]               cuts out, writes the pages, says what they will cost. Then run and judge as above

WORDS   light     one round, one checker for each person and one for all necks: while you repair, and for a small subscription (usual)
        normal    a second round by checkers who do not know the first: before a scene is printed
        full      a third round: before a film goes to the client, if tokens do not matter
        off       nobody. Then look at every arm yourself, enlarged, and say in the report that nobody else did
        tokens=300000   at most so many tokens at a time (line.py round: for arms, questions and judges together). What is most doubtful and stands longest comes first, the rest waits for the next call of film or make
        only=neck       one kind alone: arm, hand, neck or follow (the pictures between two poses). People share a page then
        again           asks once more what was asked before; what any checker names counts
        effort=medium   model=sonnet   at_once=5
        neck_effort=low   neck_model=opus       the reader of the necks: a stronger one, on pages of its own
        judge_effort=medium   judge_model=opus  who says whether a claim of the small checkers is right, before anybody gets an order (cards.py)
The usual words of a film stand in its about.json: "checkers": {"level": "light", "tokens": 300000, "effort": "medium", "model": "sonnet", "neck_effort": "low", "neck_model": "opus", "judge_effort": "medium", "judge_model": "opus", "viewer_effort": "high", "viewer_model": "opus", "face_effort": "medium", "face_model": "opus", "rank_effort": "low", "rank_model": "opus", "at_once": 5}

Every round with eight new arms and more holds one of them twice and three with a planted fault, and judge says how many were found (sharp.py). No result of the film ever holds one of them.
A drawing that is the same as another one is asked only once. After a repair call film (or make) again with the same folder: only what has changed is asked again.
No Claude Code? Give each page in tasks/ to a helper of your own with nothing but: "Read PAGE and do exactly what it says."
joints.json: {"PICTURE": {"PERSON": {"hair_top": [x, y], "chin": [x, y], "right": {"shoulder": [x, y], "elbow": .., "wrist": .., "tips": ..}, "left": {..}}}}, in pixels of the picture;
if you know them also "neck_l" and "neck_r", the two sides of the neck where it is narrowest, "cloth", the place below the chin where the skin ends, and
"neckline": "closed" (tie, buttoned or standing collar), "round" or "open" (open shirt, V): then the length and the width of the neck are measured, without a reader.
"neck": {"right shoulder": [x, y], "left shoulder": [x, y]} are the shoulders if no arm is to be seen; "neck": null says that the neck is not in the picture.
"same": {"right": "104_044", "neck": "102_034", "left": null} says that the right hand and the neck are the drawings on those pictures: they are counted there and not asked again, and need no picture. null: too small, nobody is asked.
A neck nobody could see is counted as skipped, never as passed. Right is the person's own right, null is what is not in the picture.
A film with a machine of its own writes these places into its own FILM/joints.json: then line.py round FILM asks about arms, hands and necks there as in a film of this skill.
Ends with 0 = OK, 1 = LOOK (something was named, or answers are missing), 2 = CANNOT RUN."""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import csv
import hashlib
import json
import random
import re
import shutil
import subprocess
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Lock

import cv2
import numpy as np

import mode
import sharp
from books import write_mine
import wait_turn

HERE = Path(__file__).resolve().parent
FORM = json.loads((HERE.parent / "assets" / "swarm-form.json").read_text(encoding="utf-8"))["pages"]
ASKS = {k: hashlib.sha256(json.dumps(q["ask"]).encode()).hexdigest()[:8] for k, q in FORM.items()}      # which questions an answer belongs to
SIDES, JOINTS, KINDS = ("right", "left"), ("shoulder", "elbow", "wrist", "tips"), ("arm", "hand", "neck", "follow")
COLUMNS = ["picture", "person", "wears", "x0", "y0", "x1", "y1", "seen", "stands", "why", "follow"]      # why: comes in, goes out, moves, covered; empty is a drawing that stands. follow: the arms that are asked where they go
WHY = {"comes in": "arms that come in", "goes out": "arms that go out", "moves": "arms in the middle of a movement", "covered": "arms over a thing that covers their shoulder"}
SIZE = {"arm": 700, "hand": 560, "neck": 640, "follow": 560, "points": 800}              # the longest side of a picture for a checker
EDGE = 44                                                      # white frame with a ruler, for reading points
MOST = 48                                                      # pictures for one checker; with more it gets careless
FEW, TOGETHER = 10, 24                                         # people with fewer pictures than this share a page, about so many pictures on it
USUAL = {"level": "light", "tokens": 300000, "effort": "medium", "model": "sonnet", "neck_effort": "low", "neck_model": "opus", "judge_effort": "medium", "judge_model": "opus", "viewer_effort": "high", "viewer_model": "opus", "face_effort": "medium", "face_model": "opus", "rank_effort": "low", "rank_model": "opus", "rank_by": "swarm", "at_once": 5}
ROUNDS = {"off": 0, "light": 1, "normal": 2, "full": 3}
START, SMALL = 49000, 5000                                     # tokens before a checker has looked at anything: a usual helper, the small one of this skill
PAGE, ANSWER = 1500, 190                                       # tokens that a checker writes for a page, and for each picture
NECK = {"closed": .18, "round": .45, "open": .45}              # so many heads of skin between chin and cloth, at most. Measured: references/joint-swarm.md
THICK, TILT = .70, 25                                          # widest neck in heads; a head bent further than so many degrees is not measured
SHORT = "forearm"                                                # the question about the length of the forearm
LOOKS = {"FAULT": 0, "look": 1, "one weak sign": 2}


class Wrong(Exception):
    """Something the caller has to put right: CANNOT RUN."""


# -------------------------------------------------------------------- small things
def read(f, other=None):
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return other


def rows(d):
    f = d / "people.csv"
    if not f.exists():
        raise Wrong(f"{f} is missing. First: film, or new")
    with open(f, encoding="utf-8", newline="") as h:
        R = [{**r, "box": [int(float(r[k])) for k in ("x0", "y0", "x1", "y1")], "stands": int(r.get("stands") or 1), "why": r.get("why") or "", "follow": (r.get("follow") or "").split()} for r in csv.DictReader(h)]
    if (d / "moments.csv").exists():                           # a film whose joints nobody knew: the picture itself says why it was taken
        with open(d / "moments.csv", encoding="utf-8", newline="") as h:
            why = {r["picture"]: r["why"] for r in csv.DictReader(h)}
        for r in R:
            if r["picture"] in why and not r["why"]:
                r.update(why=why[r["picture"]], follow=list(SIDES))
    return R


def write_rows(d, R):
    with open(d / "people.csv", "w", encoding="utf-8", newline="") as h:
        w = csv.DictWriter(h, COLUMNS, extrasaction="ignore")
        w.writeheader()
        w.writerows([{**r, "follow": " ".join(r["follow"]) if isinstance(r.get("follow"), list) else r.get("follow", "")} for r in R])


def people(R):
    return list(dict.fromkeys(r["person"] for r in R))


def settings(d, words):
    """What this project allows: about.json of the film, then the words of the command."""
    out = dict(USUAL)
    for p in (d, *d.parents):
        if (p / "about.json").exists():
            a = read(p / "about.json") or {}
            if "mode" in a:                                    # sketch, normal, high-res: each has its level. What stands under "checkers" is stronger
                try:
                    out["level"] = mode.of(p)[1]["swarm"]
                except mode.Wrong as e:
                    raise Wrong(e) from None
            out.update(a.get("checkers", {}))
            break
    rest = []
    for w in words:
        k, eq, v = w.partition("=")
        if w in ROUNDS:
            out["level"] = w
        elif k == "only":
            if v not in KINDS:
                raise Wrong(f"only= is one of {', '.join(KINDS)}, not {v!r}")
            out["only"] = v
        elif w == "again":
            out["again"] = True
        elif eq and k in out:
            out[k] = int(v) if isinstance(USUAL[k], int) else v
        elif eq:
            raise Wrong(f"I do not know the word {k!r}. There are: {', '.join(ROUNDS)}, {', '.join(k + '=' for k in USUAL if k != 'level')}")
        else:
            rest.append(w)
    if out["level"] not in ROUNDS:
        raise Wrong(f'"level" is one of {", ".join(ROUNDS)}, not {out["level"]!r}')
    return out, rest


def far(a, b):
    return float(np.hypot(a[0] - b[0], a[1] - b[1]))


def cut(i, box, size):
    """A piece of a picture, how much it was enlarged, and its corner. The box may stick out of the picture."""
    H, W = i.shape[:2]
    x0, y0, x1, y1 = (int(round(v)) for v in box)
    x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W), min(y1, H)
    k = size / max(x1 - x0, y1 - y0, 1)
    return cv2.resize(i[y0:y1, x0:x1], None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC if k > 1 else cv2.INTER_AREA), k, (x0, y0)


def ruler(i):
    """The piece in a white frame with numbers on all four sides, so that a reader can name a point."""
    h, w = i.shape[:2]
    o = np.full((h + 2 * EDGE, w + 2 * EDGE, 3), 255, "u1")
    o[EDGE:EDGE + h, EDGE:EDGE + w] = i
    for k in range(50, max(h, w) + EDGE + 1, 50):               # the numbers count from the corner of the whole file: a reader who measures the file and one who reads the ruler say the same
        n = 14 if k % 100 == 0 else 7
        if k <= EDGE + w:
            for a, b in ((EDGE - n, EDGE), (EDGE + h, EDGE + h + n)):
                cv2.line(o, (k, a), (k, b), (0, 0, 0), 2)
        if k <= EDGE + h:
            for a, b in ((EDGE - n, EDGE), (EDGE + w, EDGE + w + n)):
                cv2.line(o, (a, k), (b, k), (0, 0, 0), 2)
        if k % 100:
            continue
        t = str(k)
        s = cv2.getTextSize(t, 0, .5, 1)[0][0]
        if k <= EDGE + w:
            for y in (22, EDGE + h + 34):
                cv2.putText(o, t, (k - s // 2, y), 0, .5, (0, 0, 0), 1, cv2.LINE_AA)
        if k <= EDGE + h:
            for x in (2, EDGE + w + 16):
                cv2.putText(o, t, (x, k + 5), 0, .45, (0, 0, 0), 1, cv2.LINE_AA)
    return o


# -------------------------------------------------------------------- pictures and joints
def new(d, what):
    (d / "pictures").mkdir(parents=True, exist_ok=True)
    n = 0
    if what and Path(what[0]).suffix.lower() in (".mp4", ".mov", ".mkv", ".webm"):
        c = cv2.VideoCapture(what[0])
        if what[1:2] == ["between"]:
            found, left = between(what[0], what[2] if len(what) > 2 else None)
            with open(d / "moments.csv", "w", encoding="utf-8", newline="") as h:
                w = csv.writer(h)
                w.writerows([("picture", "why"), *found])
            what = [what[0], *(str(k) for k, _ in found)]
            print(", ".join(f"{sum(y == w for _, y in found)} {w}" for w in WHY) + (f". {left} more movements were left out, at most {PER_SHOT} pictures a shot" if left else ""))
        for k in what[1:]:
            c.set(cv2.CAP_PROP_POS_FRAMES, int(k))
            ok, i = c.read()
            n += bool(ok and cv2.imwrite(str(d / "pictures" / f"{k}.png"), i))
    else:
        for f in what:
            i = cv2.imread(f)
            n += bool(i is not None and cv2.imwrite(str(d / "pictures" / f"{Path(f).stem}.png"), i))
    if not n:
        raise Wrong("no picture could be read")
    if not (d / "people.csv").exists():
        write_rows(d, [])
    print(f"OK {n} pictures in {d / 'pictures'}. Now one line in {d / 'people.csv'} for EVERY person in EVERY picture, also those at the edge who only listen. Then: points")
    return 0


PER_SHOT = 8                                                   # pictures that "between" takes from one shot, at most


def between(movie, shots=None, wide=320, band=.04):
    """Where a limb comes in and where it goes out, in a film that knows no joints: [(picture, why)], and how many movements were left out."""
    c, new, edge, last, f = cv2.VideoCapture(movie), [], [], None, 0
    if not c.isOpened():
        raise Wrong(f"{movie} cannot be read")
    while True:
        ok, i = c.read()
        if not ok:
            break
        i = cv2.GaussianBlur(cv2.resize(i, (wide, max(2, round(wide * i.shape[0] / i.shape[1]))), interpolation=cv2.INTER_AREA), (3, 3), 0).astype(np.int16)
        m = np.abs(i - last).max(-1) > 26 if last is not None else np.zeros(i.shape[:2], bool)
        b, rim = max(2, round(band * wide)), m.copy()
        rim[b:-b, b:-b] = False
        new.append(float(m.mean()))
        edge.append(int(rim.sum()) >= 6)
        last = i
    n = len(new)
    if shots:
        with open(shots, encoding="utf-8", newline="") as h:
            S = [(int(r["first"]), int(r["stop"]) if r.get("stop") else int(r["last"]) + 1) for r in csv.DictReader(h)]
    else:
        cuts = [0, *(f for f in range(1, n) if new[f] > .5 and new[f] > 4 * max(new[f - 1], .02)), n]
        S = list(zip(cuts, cuts[1:]))
    out, left = {}, 0
    for a, z in S:
        z = min(z, n)
        at = [f for f in range(a + 1, z) if edge[f]]           # the cut itself is no movement
        mine = [(at[0], "comes in"), (max(at[-1] - 1, a), "goes out")] if at else []
        runs, q = [], None
        for f in range(a + 1, z):
            if new[f] > .002:
                if q and f - q[-1] <= 4:
                    q.append(f)
                else:
                    runs.append(q := [f])
        runs = sorted((r for r in runs if len(r) > 2), key=lambda r: -sum(new[f] for f in r))
        for r in runs:
            s = np.cumsum([new[f] for f in r])
            mine.append((r[int(np.searchsorted(s, s[-1] / 2))], "moves"))
        left += max(0, len(mine) - PER_SHOT)
        for f, why in mine[:PER_SHOT]:
            out.setdefault(f, why)
    return sorted(out.items()), left


def film(d, home, shots, every=6, hold=8):
    """Pictures and joints out of the film machine: every drawing that stands, every sixth one of a movement, and where an arm comes in, goes out and moves. Grey stand-ins and people who come from another program are left out, and named."""
    if str(HERE) not in sys.path:
        sys.path.insert(0, str(HERE))
    from night import film as machine
    F = machine.Film(home)
    if unknown := set(shots) - {s.name for s in F.shots}:
        raise Wrong(f"there is no shot {', '.join(sorted(unknown))}")
    (d / "pictures").mkdir(parents=True, exist_ok=True)
    chosen = [s for s in F.shots if not shots or s.name in shots]
    mine = {s.name for s in chosen}
    R = [r for r in rows(d) if r["picture"].rpartition("_")[0] not in mine] if (d / "people.csv").exists() else []
    J = {k: v for k, v in (read(d / "joints.json") or {}).items() if k.rpartition("_")[0] not in mine}
    for f in (d / "pictures").glob("*.png"):
        if f.stem.rpartition("_")[0] in mine:
            f.unlink()
    other, few = set(), read(d / "fingers.json", {})

    def place(m, q):
        p = m.mapXY(float(q[0]), float(q[1]))
        return [round(float(p.x()), 1), round(float(p.y()), 1)]

    for s in chosen:
        s.arrange(1.)
        want = defaultdict(list)
        for p in s.persons:
            if not isinstance(p, machine.Taken) or "wanted" in p.row:
                other.add(f"{p.who} in {s.name}")
                continue
            if (k := machine.by.fingers(p.told)) != 4:
                few[p.who] = k
            runs = []                                          # [first picture, picture after the last, drawing]
            for f in range(s.n):
                if not p.there(f):                             # not yet in the shot, or gone
                    continue
                if runs and runs[-1][2] == p.number(f):
                    runs[-1][1] = f + 1
                else:
                    runs.append([f, f + 1, p.number(f)])
            n = 0
            for a, z, _ in runs:
                n = 0 if z - a >= hold else n + 1
                if z - a >= hold or n % every == every // 2:
                    want[(a + z) // 2].append((p, z - a, "", []))
            for f, why, side in _limbs(p, s, F, runs) + _covered(p, s, runs):         # on a picture that is taken anyway the question is only added
                old = next((q for q in want[f] if q[0] is p), None)
                if old is None:
                    want[f].append((p, 1, why, [side]))
                elif side not in old[3]:
                    old[3].append(side)
        for f, who in sorted(want.items()):
            name, seen = f"{s.name}_{f:03d}", []
            for p, stands, why, sides in who:
                if (q := _joints_of(p, s, f, F, place)) is not None:
                    me = _called(p.who, J.setdefault(name, {}))
                    J[name][me] = q[0]
                    if p.who in few:
                        few[me] = few[p.who]
                    seen.append(dict(zip(COLUMNS, [name, me, _wears(home, p.who), *q[1], "front", stands, why, sides])))
            if seen:
                s.picture(f, 1.).save(str(d / "pictures" / f"{name}.png"))
                R += seen
        s.forget()
    write_rows(d, R)
    (d / "joints.json").write_text(json.dumps(J), encoding="utf-8")
    if few:                                                    # a cartoon hand
        (d / "fingers.json").write_text(json.dumps(few), encoding="utf-8")
    C = Counter(r["why"] for r in R if r.get("why"))
    print(f"{len(J)} pictures with {len(R)} people out of {len(chosen)} shots" + (" (" + ", ".join(f"{C[w]} {t}" for w, t in WHY.items() if C[w]) + ")" if C else "") + (f"\nNobody looks at these, they have no finished drawing yet: {'; '.join(sorted(other))}" if other else ""))


def _called(who, there):
    """The same person twice in one picture, guards for example: the second one gets a name of its own, "guard+2", or it would take the joints of the first."""
    return next(w for w in (who, *(f"{who}+{n}" for n in range(2, 99))) if w not in there)


NECKLINES = {"shirt": "collar", "blouse": "collar", "pullover": "round", "tshirt": "round", "dress": "round"}      # what the wardrobe sews if the cast file says nothing


def neckline(look):
    """closed, round or open, from the words of the cast file; None if nobody can know."""
    top = look["top"] if isinstance(look.get("top"), dict) else {}
    kind = str(top.get("neck") or NECKLINES.get(top.get("kind"), ""))
    return "closed" if kind == "high" or kind == "collar" and look.get("tie") else "open" if kind in ("collar", "v", "wide") else "round" if kind == "round" else None


def neck_of(d, look):
    """The neck of a drawing of this skill, measured on what is painted: chin, crown, where the skin ends below the chin ("cloth"), its two sides where it is narrowest ("neck_l", "neck_r"), and the neckline. Points of the
    take. What hair, hand or collar hides stays unknown."""
    import skia as sk
    P, j, skin = d["face"]["points"], d["joints"], str(look.get("skin", "")).lower()
    if not (P.get("chin") and P.get("crown")):
        return {}
    chin, crown, T = np.array(P["chin"], float), np.array(P["crown"], float), float(d["head"])
    out = {"chin": chin.tolist(), "hair_top": crown.tolist(), "neckline": neckline(look)}
    if not skin or "paths" not in d or "neck" not in j or "skull on neck" not in j:      # a file of the film draws this person: nobody knows here what is skin
        return out
    k, x0, y0, n = 100 / T, chin[0] - 1.6 * T, chin[1] - .8 * T, 330      # a map of what is seen round the neck: 1 = skin that belongs to the body, 2 = face, 0 = everything else
    s, bare = sk.Surface.MakeRasterN32Premul(n, n), sk.Surface.MakeRasterN32Premul(n, n)      # bare: the same skin without anything over it
    c, shade, last = s.getCanvas(), set(), False
    for q in (c, bare.getCanvas()):
        q.clear(0xff000000)
        q.scale(k, k)
        q.translate(-x0, -y0)
    paths = [_sk_path(t, sk) for t in d["paths"]]
    first = next((i for i, o in enumerate(d["ops"]) if o[1] == "fill"), 0)      # before it: the outline of the whole figure
    for part, how, clip, shape, colour, _ in d["ops"][first:]:
        if how != "fill":
            continue
        colour = str(colour).lower()
        if part == "body" and colour == skin and clip is None:
            what, last = 1, True
        elif part == "body" and clip is not None and last and (not shade or colour in shade or len(shade) < 1):
            shade.add(colour)
            what = 1
        else:
            what, last = 2 if part == "face" and (colour == skin or clip is not None) else 0, False
        if clip is not None and what == 0 and part != "hair" and colour not in shade:
            if part in ("face", "mouth") or part.startswith(("eye", "iris", "brow")):
                continue                                       # drawn on the face
        c.save()
        if clip is not None:
            c.clipPath(paths[clip], sk.ClipOp.kIntersect, False)
        c.drawPath(paths[shape], sk.Paint(Color=(0xff000000, 0xff0000ff, 0xff00ff00)[what]))
        c.restore()
        if what == 1 and clip is None:
            bare.getCanvas().drawPath(paths[shape], sk.Paint(Color=0xff0000ff))
    whole = bare.makeImageSnapshot().toarray(colorType=sk.ColorType.kBGRA_8888_ColorType)[..., 0] > 128
    m = s.makeImageSnapshot().toarray(colorType=sk.ColorType.kBGRA_8888_ColorType)
    neck = m[..., 0] > 128
    at = lambda q: ((np.asarray(q, float) - (x0, y0)) * k)
    x, y = (int(round(v)) for v in at(chin))
    col = [bool(neck[r, x]) for r in range(min(n - 1, y + 3), min(n, y + 160))]
    if any(col[:14]):                                          # the skin goes on right below the chin, with at most the line of the jaw between
        a = col.index(True)
        z = next((i for i in range(a, len(col)) if not col[i]), len(col))
        out["cloth"] = [float(chin[0]), float(y0 + (min(n - 1, y + 3) + z) / k)]
    a, b = at(j["skull on neck"]), at(j["neck"])
    way = (b - a) / max(1e-6, np.linalg.norm(b - a))
    side, cuts = np.array([-way[1], way[0]]), []
    inside = lambda q: 0 <= q[0] < n and 0 <= q[1] < n
    for t in np.linspace(.35, 1.1, 26):
        o = a + (b - a) * t
        q = o.round().astype(int)
        if not inside(q) or not whole[q[1], q[0]]:
            continue
        ends, free = [], 1
        for w in (-1, 1):
            r = 0
            while inside(e := (o + side * w * (r + 1)).round().astype(int)) and whole[e[1], e[0]]:
                r += 1
                free += bool(neck[e[1], e[0]])
            ends.append(o + side * w * r)
        if free < .6 * np.linalg.norm(ends[1] - ends[0]):      # jaw, hair or collar lie over it: nobody sees how wide the neck is here
            continue
        cuts.append(ends)
    bent = np.degrees(np.arctan2(abs(chin[0] - crown[0]), chin[1] - crown[1])) > 15       # the head hides one side of the neck
    if len(cuts) > 3 and not bent:                                          # the narrowest place, but no corner in which the column runs out
        cuts.sort(key=lambda e: np.linalg.norm(e[1] - e[0]))
        l, r = sorted((e / k + (x0, y0)).tolist() for e in cuts[len(cuts) // 4])
        out.update(neck_l=l, neck_r=r)
    return out


def _sk_path(text, sk):
    p = sk.Path()
    if text.startswith("E"):
        p.setFillType(sk.PathFillType.kEvenOdd)
    for v, nums in re.findall(r"([MLQCZ])([^MLQCZ]*)", text):
        q = [float(x) for x in re.findall(r"-?\d*\.?\d+(?:e-?\d+)?", nums)]
        {"M": p.moveTo, "L": p.lineTo, "Q": p.quadTo, "C": p.cubicTo, "Z": p.close}[v](*q)
    return p


def _joints_of(p, shot, f, F, place):
    """Joints of one person on one picture and the box round them, or None if neither an arm nor the neck is to be seen."""
    from night import by
    m = shot.camera.matrix(p.away, shot.camera.u(f))
    big = m.getScaleX() * p.size
    x, y = place(m, p.head_now(f))
    big *= by.big(p.told)                                      # a drawn head may be larger than that of a grown-up
    out = {"hair_top": [x, y - .56 * big], "chin": [x, y + .47 * big]}
    try:
        told, side, on = p.told["drawings"][p.number(f)], -1 if p.row.get("mirror") else 1, p.matrix(None)
        if not by.is_by(p.told):                               # in the ink of this skill: the neck is measured as it is painted, on a body that breathes
            d = p.drawing({"_d": p.number(f), **({"_l": p.life.at[min(max(f, 0), shot.n - 1)]} if p.life else {})})[0]
            told, side = d.told, d.side
        for k, v in neck_of(told, p.told.get("look") or {}).items():
            if k == "neckline":
                out[k] = v
            else:
                q = on.mapXY(side * float(v[0]), float(v[1]))
                out[k] = place(m, (q.x(), q.y()))
        if out.get("neck_l") and out["neck_l"][0] > out["neck_r"][0]:
            out["neck_l"], out["neck_r"] = out["neck_r"], out["neck_l"]
    except (KeyError, TypeError, ValueError):                  # a drawing from another program: head and joints are enough
        pass
    for w in SIDES:
        q = {j: (p.at_frame(f"{w} {j}", f) or [None])[0] for j in JOINTS[:3]}
        q = {j: place(m, v) if v else None for j, v in q.items()}
        grip = place(m, p.at_frame("grip", f, w)[0])
        q["tips"] = [round(b + 1.8 * (a - b), 1) for a, b in zip(grip, q["wrist"])] if q["wrist"] else grip
        inside = any(v and 0 < v[0] < F.w and 0 < v[1] < F.h for v in (q["elbow"], q["wrist"]))
        own = SIDES[w == "right"] if p.row.get("mirror") else w      # a person laid the other way round: the right arm becomes a left one
        out[own] = q if inside and _to_be_seen(p, f, w) else None
    out["neck"] = {f"{w} shoulder": place(m, q[0]) for w in SIDES if (q := p.at_frame(f"{w} shoulder", f))}      # also that of an arm nobody sees
    if not (out["right"] or out["left"] or neck_box(out, F.w, F.h)):
        return None
    P = [v for w in SIDES if out[w] for v in out[w].values() if v] + [out["hair_top"], out["chin"]]
    x, y = [v[0] for v in P], [v[1] for v in P]
    return out, [round(v) for v in (min(x) - .5 * big, min(y) - .3 * big, max(x) + .5 * big, max(y) + .3 * big)]


def _limbs(p, shot, F, runs, still=.05, far_=.4):
    """[(picture, why, side)] for both arms of a person: the first and the last picture in which one sees it at the edge of the frame or before the body, and the middle of each of its movements.
    The held drawings may all be right, and a hand still comes in without an arm: nobody sees it who looks at the poses alone."""
    side, m = -1 if p.row.get("mirror") else 1, p.matrix(None)
    cam, out = shot.camera, []

    def spot(d, name, f, grip=False):
        x, y = d["grip"][name][:2] if grip else d["joints"][name]
        q = m.mapXY(side * float(x), float(y))
        q = cam.matrix(p.away, cam.u(f)).mapXY(q.x(), q.y())
        return np.array((q.x(), q.y()))
    for w in SIDES:
        own, big, way, seen, whole = SIDES[w == "right"] if p.row.get("mirror") else w, [], [], {}, set()
        for a, z, i in runs:
            d = p.told["drawings"][i]
            if f"{w} wrist" not in d["joints"] or f"{w} elbow" not in d["joints"]:
                continue
            for f in ((a, z - 1) if not cam.moves else range(a, z)):
                if not p.there(f):
                    continue
                big = cam.matrix(p.away, cam.u(f)).getScaleX() * p.size
                hand, *arm = spot(d, w, f, True), spot(d, f"{w} wrist", f), spot(d, f"{w} elbow", f)
                inside = lambda q, more=0.: -more < q[0] < F.w + more and -more < q[1] < F.h + more
                if not inside(hand, .2 * big) and not inside(arm[0]):
                    continue
                edge = min(min(q[0], F.w - q[0], q[1], F.h - q[1]) for q in (hand, *arm)) < .5 * big
                S = [spot(d, f"{s} shoulder", f) for s in SIDES if f"{s} shoulder" in d["joints"]]
                hips = spot(d, "hips middle", f)[1] if "hips middle" in d["joints"] else F.h
                before = len(S) == 2 and min(q[0] for q in S) - .3 * big < hand[0] < max(q[0] for q in S) + .3 * big and min(q[1] for q in S) - .8 * big < hand[1] < hips
                if edge or before:
                    seen[f] = i
                    whole.update([f] if inside(hand, .03 * F.h) else [])      # so much of the hand is in the picture that it can be asked about (pieces)
        looks = {}

        def visible(f):
            if seen[f] not in looks:
                looks[seen[f]] = _to_be_seen(p, f, w, .06)     # also a hand that is only just there
            return looks[seen[f]]
        at = sorted(seen)                                      # the first picture with the whole hand. On the very first one it lay below the edge, the question fell away, and nobody looked at this arm at all
        first, last = (next((f for f in F_ if f in whole and visible(f)), next((f for f in F_ if visible(f)), None)) for F_ in (at, at[::-1]))
        if first is not None:
            out += [(first, "comes in", own)] + ([(last, "goes out", own)] if last != first else [])
        # the movements: a row of drawings in which the wrist goes on, against the body
        rel = lambda d: (np.array(d["joints"][f"{w} wrist"], float) - d["joints"].get(f"{w} shoulder", (0, 0))) / p.told["head"]
        run, steps = [], [(a, z, i) for a, z, i in runs if f"{w} wrist" in p.told["drawings"][i]["joints"]]
        for (a0, z0, i0), (a, z, i) in [*zip(steps, steps[1:]), (steps[-1:] or [(0, 0, 0)]) * 2]:
            go = far(rel(p.told["drawings"][i]), rel(p.told["drawings"][i0])) if steps and i != i0 else 0.
            if go > still:
                run.append((a, go))
                if z - a < 8:                                  # a drawing that stands ends the movement
                    continue
            if sum(g for _, g in run) > far_:
                s = np.cumsum([g for _, g in run])
                f = run[int(np.searchsorted(s, s[-1] / 2))][0]
                if p.there(f):
                    out.append((f, "moves", own))
            run = []
    return out


def _covered(p, shot, runs, long=3):
    """[(picture, why, side)] where somebody holds a thing, or one lies in front of them, that covers the shoulder or the elbow of an arm which is painted over it: the first and the last drawing, every second one
    between them, every one that stands a little; and the two drawings on both sides of the moment when the hand takes the thing or lets it go. There an arm can end in the open, in the middle of a sheet of paper,
    in one drawing and not in the next. In a film of ours both arms did, four pictures long, in a drawing between two that had been asked about: the question had found it at once, but nobody had been shown it."""
    out, own = [], lambda w: SIDES[w == "right"] if p.row.get("mirror") else w
    for t in shot.things:
        if t.holder is not p and t.row.get("in_front_of") != p.who:
            continue
        for w in SIDES:
            here = []
            for a, z, _ in runs:
                f = (a + z) // 2
                if not t.seen(f) or w[0].upper() not in p.arms(f):
                    continue
                b, S = t.box(f), [q[0] for j in ("shoulder", "elbow") if (q := p.at_frame(f"{w} {j}", f))]
                if any(b.left() < x < b.right() and b.top() < y < b.bottom() for x, y in S):
                    here.append((f, z - a))
            out += [(f, "covered", own(w)) for n, (f, stands) in enumerate(here) if n % 2 == 0 or stands >= long or n == len(here) - 1]
        if t.holder is p:
            begins, ends, which = t.row.get("from", 0), t.row.get("until", shot.n), t.row.get("which", "right")
            out += [(f, "covered", own(w)) for f in (begins - 1, begins, ends - 1, ends) if 0 < f < shot.n - 1 and p.there(f) for w in (SIDES if which == "both" else (which,))]
    return out


def _to_be_seen(p, f, side, much=.25):
    """Is enough of this arm in front of the body?"""
    from night import drawing as D
    e = side[0].upper()
    told = p.told["drawings"][p.number(f)]
    v = D.visible(p.drawing({"_d": p.number(f)})[0].ops, {f"arm{e}", f"sleeve{e}", f"hand{e}"}, D.sk.Matrix(), D.sk.Rect.MakeLTRB(-9999, -9999, 9999, 9999), .25)
    return v is not None and (v.image.toarray()[..., 3] > 128).sum() * 16 > much * told["head"] ** 2


def _wears(home, who):
    """What a stranger needs to know this person in a picture."""
    c = read(home / "cast" / f"{who}.json", {})
    if "by" in c:
        return str(c.get("about", ""))
    top = " and ".join(c[k]["kind"] for k in ("top", "over", "coat", "jacket") if isinstance(c.get(k), dict) and c[k].get("kind"))
    return " ".join(x for x in (c.get("body", {}).get("who", ""), f"with a {top}" if top else "") if x)


RULES = ["## Rules", "1. In your FIRST step open all pictures of the list at the end, all together in one turn: one Read call for each.",
         '2. Describe what is DRAWN, not what would make sense. Do not excuse anything: "it is foreshortened", "it is the style" or "it is probably hidden" count only if you can see it. '
         "Do not look for faults either: most drawings may be right.",
         '3. Look at each picture for itself. "cannot tell" is better than a guess.', "4. Open no other files, ask nobody, write nothing else.", ""]


def _page(d, name, lines):
    for f in ("tasks", "answers"):
        (d / f).mkdir(exist_ok=True)
    (d / "tasks" / f"{name}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (d / "answers" / f"{name}.json").unlink(missing_ok=True)


def points(d):
    """Pages for the places of the joints, when no program knows them."""
    R, names = rows(d), []
    if not R:
        raise Wrong(f"{d / 'people.csv'} has no line yet: one for EVERY person in EVERY picture")
    (d / "cuts").mkdir(exist_ok=True)
    for r in R:
        i = cut(_picture(d, r), r["box"], SIZE["points"])[0]
        cv2.imwrite(str(d / "cuts" / f"{r['person']}-{r['picture']}-points.jpg"), ruler(i), [cv2.IMWRITE_JPEG_QUALITY, 90])
    for n, a in enumerate(range(0, len(R), 40)):
        names.append(f"places-{n + 1}")
        _page(d, names[-1], [
            "# The places of the joints", "",
            "Each picture shows one person in a frame with rulers. Read the places of the joints from the rulers: [x, y], x from the ruler above, y from the ruler at the left.", "", *RULES, "## What to write",
            "For each picture fourteen things in this order: top of the hair or of the cap; chin; then the RIGHT shoulder, elbow, wrist, finger tips; then the LEFT shoulder, elbow, wrist, finger tips. "
            "Right is the right side of the PERSON: if the face looks at us, it is at the left edge of the picture. \"Shoulder\" is the joint inside the round of the shoulder, "
            "\"wrist\" the place where the hand begins, \"tips\" the end of the longest finger. "
            "Then the neck: 11. go from the chin straight down the front of the neck: where does the skin end and the first cloth begin (collar, tie, neckline)? The chin itself if it touches the cloth. "
            "12. and 13. the left and the right outline of the neck where it is narrowest, left and right in the PICTURE. "
            "14. one letter for the neckline: A closed (tie, buttoned or standing collar), B round, C open (open shirt, V), D none or not to be seen. null for what cannot be seen and cannot be placed.", "",
            '{"NAME": [[x, y], [x, y], [x, y], null, ..., "A"], "NEXT NAME": [...], ...}', "",
            f"Write this one JSON object with the Write tool into {d / 'answers' / (names[-1] + '.json')}. Then reply with one line: how many pictures.", "", "## Pictures",
            *[f"- {r['person']}-{r['picture']} ({r['wears']}): {d / 'cuts' / (r['person'] + '-' + r['picture'] + '-points.jpg')}" for r in R[a:a + 40]]])
    _cost(d, names, len(R) * (SIZE["points"] + 88) * (.8 * SIZE["points"] + 88) / 750, len(R))
    print("Then: run, then: make")
    return 0


def _picture(d, r):
    i = cv2.imread(str(d / "pictures" / f"{r['picture']}.png"))
    if i is None:
        raise Wrong(f"the picture {d / 'pictures' / (r['picture'] + '.png')} is missing")
    return i


def joints(d, R):
    """{(picture, person): places}, in pixels of the picture: from joints.json, or from the pages of the points."""
    J = {(str(n), w): a for n, q in (read(d / "joints.json") or {}).items() for w, a in q.items()}
    for f in sorted([*(d / "answers").glob("points-*.json"), *(d / "answers").glob("places-*.json")]):
        A, e = read(f, {}), EDGE if f.stem.startswith("places") else 0      # points: older pages, whose rulers began at the picture
        for r in R:
            v = A.get(f"{r['person']}-{r['picture']}")
            if not v or (r["picture"], r["person"]) in J:
                continue
            i, (x0, y0, x1, y1) = _picture(d, r), r["box"]
            x0, y0 = max(x0, 0), max(y0, 0)
            k = SIZE["points"] / max(min(x1, i.shape[1]) - x0, min(y1, i.shape[0]) - y0)
            v = (list(v) + [None] * 14)[:14]
            line = dict(zip("ABC", NECK)).get(str(v.pop() or "").strip()[:1].upper())
            v = [[(q[0] - e) / k + x0, (q[1] - e) / k + y0] if isinstance(q, list) and len(q) == 2 and None not in q else None for q in v]
            J[r["picture"], r["person"]] = {"hair_top": v[0], "chin": v[1], "right": dict(zip(JOINTS, v[2:6])), "left": dict(zip(JOINTS, v[6:10])), **dict(zip(("cloth", "neck_l", "neck_r"), v[10:])), "neckline": line}
    return J


# -------------------------------------------------------------------- the neck
def neck_box(a, w, h):
    """From the hair to the chest, both shoulders in it. None: this neck is not in the picture of w x h, or nobody knows where it is."""
    q, top = a.get("neck", {}), a.get("hair_top")
    if q is None or not top:
        return None
    S = [s for side in SIDES if (s := q.get(f"{side} shoulder") or (a.get(side) or {}).get("shoulder"))]
    c = a.get("chin") or (top + .63 * (np.mean(S, 0) - top) if S else None)      # somebody seen from behind has no chin
    if c is None:
        return None
    c, head = np.array(c, float), far(c, top)
    if head < 12 or not (0 < c[0] < w and 0 < c[1] < h - .25 * head):
        return None
    X = [s[0] for s in S if abs(s[0] - c[0]) < 1.2 * head]
    return min([c[0] - head, *X]), min(top[1], c[1]) - .05 * head, max([c[0] + head, *X]), c[1] + .95 * head


def necks_seen(d, book, R):
    """How many necks somebody has really looked at, and which not. "covered" in the form names the answer that means: the neck itself is not to be seen. That is skipped, and never passed."""
    state, like = {}, FORM["neck"]["ask"][0]
    shown = [not a.startswith(like["covered"]) for a, _ in like["answers"]]
    for b in (b for b in book if b["kind"] == "neck"):         # the last round about a neck counts
        A = [(read(d / "answers" / f"{g}.json") or {}).get(f"{b['key']}-neck") for g in b["pages"]]
        A = [ord(str(a[1]).strip()[:1].upper() or "?") - 65 for a in A if isinstance(a, list) and len(a) > 1]
        sure = any(0 <= m < len(shown) and shown[m] for m in A)
        state.update({(n, b["person"]): "seen" if sure else "covered in the drawing" if A else "without an answer yet" for n in (b["picture"], *b["also"])})
    L, R = defaultdict(list), [r for r in R if not r["why"]]       # between two poses only the arm is asked about
    for r in R:
        L[state.get((r["picture"], r["person"]), "not in the picture, or not asked yet")].append(f"{r['person']} {r['picture']}")
    print(f"{len(L.pop('seen', []))} necks of {len(R)} people were looked at")
    for why, who in L.items():
        print(f"{len(who)} necks are skipped, that is not passed. They are {why}: " + "; ".join(who[:8]) + (" ..." if len(who) > 8 else ""))


# -------------------------------------------------------------------- the pages for the checkers
def pieces(big, a, follow=None):
    """The pictures of one person: (arm, hand, follow or neck, side, picture, where in it the hand lies). An arm is cut out from the chin to the finger tips, so that the whole shoulder is in it."""
    H = big.shape[0]
    for s in SIDES:
        P = {j: np.array(((a or {}).get(s) or {})[j], float) for j in JOINTS if ((a or {}).get(s) or {}).get(j)}
        E = [P[j] for j in ("wrist", "tips") if j in P]
        if "elbow" in P or "wrist" in P:
            A = np.array([*P.values(), *([a["chin"]] if a.get("chin") else [])], float)
            lo, hi = A.min(0), A.max(0)
            m = max(.04 * H, .13 * max(hi - lo))
            if "elbow" not in P and "shoulder" in P:           # nobody saw the elbow: show more on the outer side and below, there it must be
                more = .5 * max(hi - lo)
                out = np.sign(P["shoulder"][0] - (a.get("chin") or P["wrist"])[0])
                lo = np.minimum(lo, [lo[0] + more * min(out, 0), lo[1]])
                hi = np.maximum(hi, [hi[0] + more * max(out, 0), hi[1] + .6 * more])
            c, half = (lo + hi) / 2, np.maximum((hi - lo) / 2 + m, .11 * H)
            i, k, corner = cut(big, (*(c - half), *(c + half)), SIZE["arm"])
            if min(i.shape[:2]) > 60:
                yield "arm", s, i, ((sum(E) / len(E) - corner) * k / i.shape[1::-1]).tolist() if E else None
        if E:
            c = sum(E) / len(E)
            m = max(1.15 * far(E[0], E[-1]), .085 * H) + 0
            r = .5 * far(E[0], E[-1])
            if -r < c[0] < big.shape[1] + r and -r < c[1] < H + r:      # a hand that lies wholly outside the picture asks nothing
                b = 400
                yield "hand", s, cut(cv2.copyMakeBorder(big, b, b, b, b, cv2.BORDER_CONSTANT, value=OUTSIDE), (*(c + b - m), *(c + b + m)), SIZE["hand"])[0], None      # (the last row of the picture drawn on and on made a stump of every hand at the edge)
        if follow is not None and P and (s in follow or E and not ({"elbow", "shoulder"} <= P.keys())):      # asked at the pictures between, and wherever nobody could say where the arm of a hand is
            c = sum(E) / len(E) if E else None                 # a hand outside the picture asks nothing
            if E and -.03 * H < c[1] < 1.03 * H and -.03 * H < c[0] < big.shape[1] + .03 * H:
                yield ("follow", s, *_follow(big, a, P, E))
    if (b := neck_box(a or {}, *big.shape[1::-1])) is not None:
        yield "neck", "neck", cut(big, b, SIZE["neck"])[0], None


OUTSIDE = (214, 120, 232)                                      # what lies outside the picture: a colour nobody paints with


def _follow(big, a, P, E):
    """The hand in a ring, the whole way to the shoulder, and the edge of the picture: outside it all is one plain colour. So a checker sees whether an arm leaves the picture or simply ends."""
    H, W = big.shape[:2]
    head = far(a["chin"], a["hair_top"]) if a.get("chin") and a.get("hair_top") else .2 * H
    c, r = sum(E) / len(E), max(.75 * far(E[0], E[-1]), .22 * head)
    A = np.array([c - 1.6 * head, c + 1.6 * head, *P.values()], float)
    lo, hi = np.maximum(A.min(0) - .5 * head, [-.35 * head] * 2), np.minimum(A.max(0) + .5 * head, [W + .35 * head, H + .35 * head])
    b = int(.35 * head) + 2
    i = cv2.copyMakeBorder(big, b, b, b, b, cv2.BORDER_CONSTANT, value=OUTSIDE)
    i, k, corner = cut(i, (*(lo + b), *(hi + b)), SIZE["follow"])
    at = (c + b - corner) * k
    cv2.circle(i, tuple(int(v) for v in at), int(r * k), (255, 255, 255), 5, cv2.LINE_AA)
    cv2.circle(i, tuple(int(v) for v in at), int(r * k), (30, 30, 230), 2, cv2.LINE_AA)
    return i, (at / i.shape[1::-1]).tolist()


def starts(r, side, a):
    """At which side of the picture does this arm start? From the joints, else from the way the person faces."""
    s, o = (((a or {}).get(w) or {}).get("shoulder") for w in (side, SIDES[side == "right"]))
    c, top = (a or {}).get("chin"), (a or {}).get("hair_top")
    if s and (o or c) and abs(s[0] - (o or c)[0]) > .12 * (abs(c[1] - top[1]) if c and top else 100):
        return "left" if s[0] < (o or c)[0] else "right"
    return "left" if (side == "right") == (r.get("seen") != "back") else "right"


def _print(i):
    return cv2.resize(i, (40, 40), interpolation=cv2.INTER_AREA).astype(int)


def _same(a, b):
    q = np.abs(np.array(a) - np.array(b))
    return q.mean() < 2.2 and q.max() < 40


def _tokens(pages, seen, crops, start=SMALL):
    """All new tokens, read and written, of so many checkers. Fitted to our own runs: 511,000 and 49,000 measured, 505,000 and 62,000 foretold."""
    out = PAGE * pages + ANSWER * crops
    return round(1.05 * (pages * start + seen + out) + out, -3), round(out, -3)


def _cost(d, names, seen, crops):
    all_, out = _tokens(len(names), seen, crops)
    print(f"{len(names)} pages for {len(names)} checkers in {d / 'tasks'}: {' '.join(names)}")
    print(f"This will cost about {all_:,.0f} tokens, {out:,.0f} of them written, with the small checkers that `run` starts. "
          f"With usual helpers about {_tokens(len(names), seen, crops, START)[0]:,.0f}, because each of them reads its whole setup first.")


def make(d, s):
    R = rows(d)
    J, book = joints(d, R), read(d / "asked.json", [])
    if not J:
        raise Wrong("nobody knows the places of the joints yet: points, then run, or write joints.json")
    rounds, number = ROUNDS[s["level"]], 1 + max([b["round"] for b in book] + [int(g[1:].split("-")[0].rstrip("abc")) for b in book for g in b["pages"]], default=0)
    if not rounds:
        print("OK the checkers are off for this film. Look at every arm, hand and neck yourself, enlarged, and say in the report that nobody else did")
        return 0
    (d / "cuts").mkdir(exist_ok=True)
    known, groups, hidden, twins, only = len(book), defaultdict(list), [], 0, s.get("only")
    fingers = read(d / "fingers.json", {})                     # cartoon hands have questions of their own (_fewer): people share a page only if their hands have the same number of fingers
    hands = lambda w: f"-{fingers[w]}" if w in fingers else ""
    shared, bare = {}, []                                      # people of whom there are only a few pictures share a page: every new checker costs tokens before it has looked at anything. bare: necks that are not in the picture
    page_of = lambda b: "follow" if b["kind"] == "follow" else f"{only}s" + (hands(b["person"]) if only == "hand" else "") if only else "necks" if b["kind"] == "neck" else shared.get(b["person"], b["person"])       # necks have a stronger reader, so pages of their own; one kind alone: several people share a page
    known_same = lambda r: (J.get((r["picture"], r["person"])) or {}).get("same") or {}      # a film with a machine of its own knows better than any comparison which drawings are the same
    for r in R:
        a, found, same = J.get((r["picture"], r["person"])), set(), known_same(r)
        if {*SIDES, "neck"} <= set(same):
            continue
        big = _picture(d, r)
        for kind, side, i, hand in pieces(big, a, r["follow"]):
            found.add((kind, side))
            if side in same or only and kind != only or r["why"] and kind != "follow":
                continue
            p = _print(i)
            if kind == "neck":
                p = _print(i[len(i) // 2:])                    # from the chin down: a mouth that speaks is no other neck
            old = next((b for b in book if (b["person"], b["kind"], b["side"]) == (r["person"], kind, side) and b.get("asks", ASKS[kind]) == ASKS[kind] and _same(b["print"], p)), None)      # other questions than then: a letter would mean something else
            if old:
                old["also"] = sorted({*old["also"], r["picture"]} - {old["picture"]})
                twins += 1
                if s.get("again") and old["round"] != number and (d / "cuts" / old["file"]).exists() and not any(old is b for b in groups[old["person"], old["picture"], old["side"]]):
                    groups[old["person"], old["picture"], old["side"]].append(old)
                continue
            key = f"{r['person']}-{r['picture']}" + (f"-{side}" if side in SIDES else "")
            f = f"r{number}-{key}-{kind}.jpg"
            cv2.imwrite(str(d / "cuts" / f), i, [cv2.IMWRITE_JPEG_QUALITY, 91])
            b = dict(round=number, key=key, person=r["person"], picture=r["picture"], side=side, kind=kind, file=f, at=starts(r, side, a) if side in SIDES else "", hand=hand, wears=r["wears"],
                     print=p.tolist(), also=[], pages=[], size=i.shape[:2], asks=ASKS[kind])
            book.append(b)
            groups[r["person"], r["picture"], side].append(b)
        hidden += [f"{r['person']} {r['picture']} {w}" for w in SIDES if ("arm", w) not in found and w not in same and not r["why"]]
        bare += [f"{r['person']} {r['picture']}"] * (("neck", "neck") not in found and "neck" not in same)
    for r in R:
        for b in book:
            if b["person"] == r["person"] and known_same(r).get(b["side"]) == b["picture"] and r["picture"] not in b["also"]:
                b["also"] = sorted({*b["also"], r["picture"]})
                twins += 1
    # the most doubtful first, then what stands longest; what does not fit into the budget waits
    stands = {(r["person"], r["picture"]): 1e6 if r["why"] in ("comes in", "goes out", "covered") else r["stands"] for r in R}      # where an arm comes in, goes out or lies over a thing nobody else looks, and it is one small picture
    few, full = Counter(b["person"] for g in groups for b in groups[g] if b["kind"] in ("arm", "hand")), Counter()
    for w, n in few.items():
        if n < FEW and len(few) > 2:
            shared[w] = f"several{1 + (full[hands(w)] + n) // TOGETHER}{hands(w)}"
            full[hands(w)] += n
    first = sorted((g for g in groups if groups[g]), key=lambda g: (-len(measured(J.get((g[1], g[0])), g[2])), -stands.get((g[0], g[1]), 1)))
    fresh, seen = [], 0.
    for g in first:
        more = sum(b["size"][0] * b["size"][1] / 750 for b in groups[g])
        many = len({page_of(b) for b in fresh + groups[g]}) + (len(fresh) + len(groups[g])) // MOST
        if fresh and rounds * _tokens(many, seen + more, len(fresh) + len(groups[g]))[0] > int(s["tokens"]):
            continue
        fresh += groups[g]
        seen += more
    taken = {id(b) for b in fresh}
    later = [b for b in book[known:] if id(b) not in taken]
    (d / "waits.json").write_text(json.dumps(sorted({(b["picture"], b["person"]) for b in later})), encoding="utf-8")
    for b in later:
        (d / "cuts" / b["file"]).unlink(missing_ok=True)
    book = [b for b in book if b["round"] != number or id(b) in taken]
    place = {r["picture"]: n for n, r in reversed(list(enumerate(R)))}
    fresh.sort(key=lambda b: place.get(b["picture"], len(R)))
    more = _controls(d, s, fresh, J, {(r["picture"], r["person"]): r for r in R}, number) if fresh else []
    names = []
    for t in range(rounds):
        for w in dict.fromkeys(map(page_of, sorted(fresh, key=lambda b: b["kind"] == "neck"))):
            mine = [b for b in fresh if page_of(b) == w][::-1 if t % 2 else 1]                 # the second round sees them in another order
            mine = sharp.among(mine, [c for c in more if page_of(c) == w], random.Random(number * 31 + t))
            for n, a in enumerate(range(0, len(mine), MOST)):
                names.append(f"r{number}{'abc'[t]}-{w}" + (f"-{n + 1}" if len(mine) > MOST else ""))
                _questions(d, names[-1], w, mine[a:a + MOST])
    (d / "asked.json").write_text(json.dumps(book), encoding="utf-8")
    if more:
        sharp.keep(d, sharp.controls(d) + more)
    kinds = ("arms to follow" if only == "follow" else f"{only}s") if only else "arms, hands and necks"
    hidden = [] if only == "neck" else hidden
    print(f"OK {s['level']}: {len(fresh)} {kinds} to look at. {twins} are the same as one that was asked before" + (f", {len(hidden)} arms are not in the picture" if only != "neck" else "")
          + (": " + "; ".join(hidden[:8]) + (" ..." if len(hidden) > 8 else "") if hidden else ""))
    if bare and only in (None, "neck"):
        print(f"{len(bare)} necks are not in the picture and are skipped: " + "; ".join(bare[:8]) + (" ..." if len(bare) > 8 else ""))
    if later:
        print(f"{len(later)} more wait, they do not fit into tokens={s['tokens']}. Run, judge, then call this again for the rest")
        why = {(r["person"], r["picture"]): r["why"] for r in R}
        C = Counter(WHY.get(why.get((b["person"], b["picture"])), "arms, hands and necks of drawings that stand") for b in later)
        print("Left out for now, so nobody has looked there: " + ", ".join(f"{n} {t}" for t, n in C.items()) + f" ({' '.join(dict.fromkeys(b['picture'] for b in later[:8]))}{' ...' if len(later) > 8 else ''})")
    if names:
        _cost(d, names, (seen + sum(c["size"][0] * c["size"][1] / 750 for c in more)) * rounds, (len(fresh) + len(more)) * rounds)
        print("Then: run")
    return 0


def _controls(d, s, fresh, J, R, number):
    """One arm of this round a second time, and a few with a planted fault, all out of the film's own pictures and under names that say nothing (sharp.py). [] in a round of a few arms"""
    arms = [b for b in fresh if b["kind"] == "arm" and b["round"] == number]
    if len(arms) < sharp.LEAST:
        return []
    dice, out, big = random.Random(number * 7 + len(arms)), [], {}
    dice.shuffle(arms)

    def add(b, i, truth):
        n = len(out) + 1
        key = f"{b['person']}-{b['picture']}{'bcdefg'[n]}-{b['side']}"
        f = f"r{number}-{key}-arm.jpg"
        cv2.imwrite(str(d / "cuts" / f), i, [cv2.IMWRITE_JPEG_QUALITY, 91])
        out.append({**{k: b[k] for k in ("round", "person", "picture", "side", "kind", "at", "hand", "wears")}, "key": key, "file": f, "size": i.shape[:2], "pages": [], "truth": truth, "of": b["key"]})
    add(arms[0], cv2.imread(str(d / "cuts" / arms[0]["file"])), "same")
    plants = list(sharp.PLANTS)
    for b in arms[1:]:
        if not plants:
            break
        k = b["picture"], b["person"]
        a = J.get(k)
        big[k] = im = big.get(k) if k in big else _picture(d, R[k])
        if not sharp.can(a, b["side"], im.shape[1], im.shape[0]):
            continue
        for kind, side, i, _ in pieces(sharp.plant(im, a, b["side"], plants[0]), a):
            if (kind, side) == ("arm", b["side"]):
                add(b, i, plants.pop(0))
                break
    return out


def _sharp(d):
    """What the checkers have said about the controls: a letter that names a fault is a fault named"""
    asks, A = FORM["arm"]["ask"], {}

    def said(g, key):
        if g not in A:
            A[g] = read(d / "answers" / f"{g}.json") or {}
        a = A[g].get(f"{key}-arm")
        if not isinstance(a, list) or len(a) != len(asks) + 1:
            return None
        L = [ord(str(v).strip()[:1].upper() or "?") - 65 for v in a[1:]]
        return any(0 <= m < len(q["answers"]) and q["answers"][m][1] >= sharp.FAULT for q, m in zip(asks, L))
    return sharp.count(d, lambda c, g: (said(g, c["key"]), said(g, c["of"])))


def _fewer(q, n, w):
    """The questions about the fingers and the size, for a cartoon hand that has another number of them. The letters stay the same, so the judge need not know."""
    if n != 4 and q["id"] == "ends":
        return {**q, "ask": q["ask"].replace("(chin to eyebrows)", "(this is a cartoon, its hands may be larger than in life)")}
    if q["id"] != "fingers" or n == 4:
        return q
    say = {"4": str(n), "1 to 3": f"1 to {n - 1}", "5 or more": f"{n + 1} or more"}
    return {**q, "ask": f"{q['ask']} {w} is a cartoon with {n} fingers and a thumb on each hand.",
            "answers": [[next((new + a[len(old):] for old, new in say.items() if a == old or a.startswith(old + ",")), a), weight] for a, weight in q["answers"]]}


def _questions(d, name, w, mine):
    kinds = [k for k in KINDS if any(b["kind"] == k for b in mine)]
    who = list(dict.fromkeys(b["person"] for b in mine))
    whose = f"one person, {who[0]} ({mine[0]['wears']})" if len(who) == 1 else f"{len(who)} people"
    T = [f"# {w}: {' and '.join('where the arms go' if k == 'follow' else f'the {k}s' for k in kinds)}", "",
         f"You look at {len(mine)} pictures of drawings of {whose}, and answer the same questions for each, with letters.", "", *RULES]
    for k in kinds:
        if e := FORM[k].get("examples"):                       # in the folder of the pictures: a checker reads nothing outside
            shutil.copy(HERE.parent / "assets" / e, d / "cuts" / e)
            T += ["## The examples", f"{d / 'cuts' / e}", ""]
        T += [f"## Questions for the pictures whose name ends with {k}", FORM[k]["about"], ""]
        for n, q in enumerate(FORM[k]["ask"]):
            q = _fewer(q, (read(d / "fingers.json") or {}).get(who[0], 4), who[0] if len(who) == 1 else "Everybody here")
            T += [f"{n + 1}. {q['ask']}", *[f"   {chr(65 + m)} {a}" for m, (a, _) in enumerate(q["answers"])]]
        T += ["", 'Answer: ["what you see there, at most 8 words", ' + ", ".join(f'"{n + 1}"' for n in range(len(FORM[k]["ask"]))) + "], with the letter of your answer in the place of each number.", ""]
    T += ["## What to write", '{"NAME": ["...", "A", ...], "NEXT NAME": [...], ...}, one line for each picture, with the names as in the list.',
          f"Write this one JSON object with the Write tool into {d / 'answers' / (name + '.json')}. Then reply with one line: how many pictures.", "", "## Pictures"]
    for k in kinds:
        for b in mine:
            if b["kind"] == "neck" == k:
                T.append(f"- {b['key']}-{k}: {d / 'cuts' / b['file']} ({b['person']}'s neck" + (f"; {b['wears']})" if len(who) > 1 else ")"))
            elif b["kind"] == "follow" == k:
                T.append(f"- {b['key']}-{k}: {d / 'cuts' / b['file']} (the hand in the red ring; {b['wears']})")
            elif b["kind"] == k:
                where = f"this arm comes from the {b['at']} side" + (f", its hand is about {round(100 * b['hand'][0])} % from the left and {round(100 * b['hand'][1])} % from the top" if b["hand"] else "") \
                    if k == "arm" else f"its sleeve comes from the {b['at']} side"
                T.append(f"- {b['key']}-{k}: {d / 'cuts' / b['file']} ({b['person']}'s {b['side']} {k}; {where})")
    for b in mine:
        b["pages"].append(name)
    _page(d, name, T)


# -------------------------------------------------------------------- the checkers
AGENT = {"drawing-checker": {
    "description": "Looks at pictures of drawn arms, hands and necks and answers one page of questions about them with letters.", "tools": ["Read", "Write"],
    "prompt": "You look at drawings and answer the questions of one page. You did not make the drawings and you do not know who did. You describe what is drawn, picture by picture, and take your "
              "answers from the lists on the page. You do not repair, praise or explain anything.\n\nWork in three steps. First read the page. Then open all its pictures in one single turn, one Read "
              "call for each. Then write the one file the page asks for, and reply with the one line it asks for."}}


def paid(d, name, u, model):
    """Keeps what a page has cost, new and written, in spent.json. At once and for every page, also for one that got no answer: it was paid all the same, and whoever stops in the middle has paid for the first half. worth.py divides it."""
    if n := sum(u.get(k, 0) for k in ("input_tokens", "cache_creation_input_tokens", "output_tokens")):
        S = read(d / "spent.json") or {}
        write_mine(d / "spent.json", S, {**S, name: {"tokens": S.get(name, {}).get("tokens", 0) + n, "model": model}}, indent=0)


def run(d, s):
    """One small checker for each page without an answer: a session of its own with nothing in it, no tools but two, no skills, no settings. That is why it is cheap."""
    left = [f.stem for f in sorted((d / "tasks").glob("*.md")) if read(d / "answers" / f"{f.stem}.json") is None]
    if not left:
        print("OK every page is answered. Then: judge")
        return 0
    tool = shutil.which("claude")
    if not tool:
        raise Wrong('the command "claude" is not here. Give each page to a helper of your own with nothing but: "Read PAGE and do exactly what it says."\n' + "\n".join(str(d / "tasks" / f"{n}.md") for n in left))
    began, book = time.time(), Lock()

    def one(n):
        k = "neck_" if re.search(r"-necks(-\d+)?$", n) else "judge_" if n.startswith("claims-") else ""
        who = {w: s.get("readers", {}).get(n.rsplit("-r", 1)[0], {}).get(w, s[k + w]) for w in ("model", "effort")}      # a question may have a reader of its own (cards.py)
        with wait_turn.looking():
            r = subprocess.run([tool, "-p", f"Read {d / 'tasks' / (n + '.md')} and do exactly what it says.", "--agents", json.dumps(AGENT), "--agent", "drawing-checker", "--tools", "Read,Write",
                                "--allowedTools", "Read,Write", "--permission-mode", "acceptEdits", "--model", who["model"], "--effort", who["effort"], "--setting-sources", "", "--strict-mcp-config",
                                "--disable-slash-commands", "--no-session-persistence", "--output-format", "json"], cwd=d, stdin=subprocess.DEVNULL, capture_output=True, text=True)
        try:
            a = json.loads(r.stdout)
        except ValueError:
            a = {"is_error": True, "result": (r.stderr or r.stdout).strip()[-300:]}
        with book:
            paid(d, n, a.get("usage") or {}, who["model"])
        good = not a.get("is_error") and read(d / "answers" / f"{n}.json") is not None
        print(f"   {n}: " + ("answered" if good else f"NO ANSWER. {str(a.get('result'))[:200]}"), flush=True)
        return a if good else None

    with ThreadPoolExecutor(max(1, int(s["at_once"]))) as pool:
        A = list(pool.map(one, left))
    good, u = [a for a in A if a], Counter()
    for a in good:
        q = a.get("usage", {})
        u.update(new=q.get("input_tokens", 0) + q.get("cache_creation_input_tokens", 0), again=q.get("cache_read_input_tokens", 0), out=q.get("output_tokens", 0))
    price = sum(a.get("total_cost_usd", 0) for a in good)
    print(f"{'OK' if len(good) == len(A) else 'LOOK'} {len(good)} of {len(A)} pages answered in {time.time() - began:.0f} seconds. Used: {u['new'] + u['out']:,} tokens, {u['out']:,} of them written; "
          f"{u['again']:,} more were read again from the store, they count a tenth" + (f". Without a subscription: {price:.2f} dollars" if price else "") + (". Then: judge" if good else ""))
    return 0 if len(good) == len(A) else 1


# -------------------------------------------------------------------- the judge
TURN = {"up": 0, "to the right edge of the picture": 90, "down": 180, "to the left edge of the picture": 270}
HAND = {("back", 270): "right", ("back", 90): "left", ("palm", 90): "right", ("palm", 270): "left"}


def hand_of(a):
    """Is this a left or a right hand? Worked out from three plain answers: which side of it we see, where it points, where the thumb is. Asked directly, readers guess."""
    p, t = TURN.get(a.get("points")), TURN.get(a.get("thumb"))
    if p is None or t is None or (t - p) % 180 == 0:
        return ""
    return HAND.get((a.get("faces"), (t - p) % 360), "")


def neck_ruled(a):
    """Could the ruler (neck_size) measure this neck, its length and its width? If not, its silence says nothing"""
    a = a or {}
    top, chin = a.get("hair_top"), a.get("chin")
    if not (top and chin) or far(top, chin) < 1 or np.degrees(np.arctan2(abs(chin[0] - top[0]), chin[1] - top[1])) > TILT:
        return False
    return bool(a.get("cloth") and a.get("neckline") in NECK and a.get("neck_l") and a.get("neck_r"))


def neck_size(a):
    """Length and width of a neck against its head, as words, or nothing. A head that is bent to the side or down on the chest passes."""
    a = a or {}
    top, chin, cloth, l, r = (a.get(k) for k in ("hair_top", "chin", "cloth", "neck_l", "neck_r"))
    if not (top and chin) or (head := far(top, chin)) < 1 or np.degrees(np.arctan2(abs(chin[0] - top[0]), chin[1] - top[1])) > TILT:
        return []
    out, most = [], NECK.get(a.get("neckline"))
    if cloth and most and (long := (cloth[1] - chin[1]) / head) > most:
        out.append(f"the neck is too long: {long:.2f} heads of skin between chin and cloth, at most {most:.2f} above a neckline that is {a['neckline']}")
    if l and r and (wide := far(l, r) / head) > THICK:
        out.append(f"the neck is too thick: {wide:.2f} heads wide, at most {THICK:.2f}")
    return out


def measured(a, side):
    """Signs that need no reader. A sign alone is no fault: an arm that points at us is short."""
    q, v, out = (a or {}).get(side) or {}, a or {}, []
    if side == "neck":
        l, r, chin = v.get("neck_l"), v.get("neck_r"), v.get("chin")
        head = far(v["hair_top"], chin) if v.get("hair_top") and chin else 0
        S = [s for w in SIDES if (s := (v.get(w) or {}).get("shoulder"))]
        if head and l and r and far(l, r) < head / 3:
            out.append(f"the neck is {far(l, r) / head:.2f} heads wide")
        if head and l and r and not min(l[0], r[0]) - .5 * head < chin[0] < max(l[0], r[0]) + .5 * head:
            out.append("the chin lies beside the neck")
        if head and len(S) == 2 and (high := (S[0][1] + S[1][1]) / 2 - chin[1]) > .9 * head:
            out.append(f"the chin is {high / head:.2f} heads above the shoulders")
        return out
    upper, fore, hand = (far(q[i], q[j]) if q.get(i) and q.get(j) else 0 for i, j in zip(JOINTS, JOINTS[1:]))
    head = far(v["hair_top"], v["chin"]) if v.get("hair_top") and v.get("chin") else 0
    if upper and fore and fore < .45 * upper:
        out.append(f"the forearm has {fore / upper:.2f} of the length of the upper arm")
    if hand and head and hand > 1.1 * head:
        out.append(f"the hand is {hand / head:.2f} heads long")
    return out


def _shoulder_seen(d, a, side, picture):
    """Is this shoulder in the picture, and nobody knows of an elbow or a wrist outside it? Then the arm cannot come from outside. A hand below the edge does make the arm run up to the edge: that answer is right."""
    q = (a or {}).get(side) or {}
    i = cv2.imread(str(d / "pictures" / f"{picture}.png"))
    if not q.get("shoulder") or i is None:
        return False
    H, W = i.shape[:2]
    inside = lambda p, m: m < p[0] < W - m and m < p[1] < H - m
    m = .15 * far(a["hair_top"], a["chin"]) if a.get("hair_top") and a.get("chin") else .02 * H
    return inside(q["shoulder"], m) and all(not q.get(j) or inside(q[j], m) for j in ("elbow", "wrist"))


def _unfit(asks, a):
    """The first letter of an answer that is not in the list of its question, or nothing"""
    return next((f"{q['id']} {v!r}" for q, v in zip(asks, a[1:]) if not 0 <= ord(str(v).strip()[:1].upper() or "?") - 65 < len(q["answers"])), "")


def _once_more(d, missing):
    """A page with an answer that is missing or fits no question is laid aside once, so that "run" asks it again. The second time it stays, and what is missing stays open"""
    for g in sorted({m.partition(": ")[0] for m in missing}):
        f = d / "answers" / f"{g}.json"
        if f.exists() and not (old := f.with_name(f"{g}.unfit")).exists():
            f.replace(old)


def judge(d):
    R = rows(d)
    J, book = joints(d, R), read(d / "asked.json", [])
    if not book:
        raise Wrong("nothing was asked yet: film or make, then run")
    now, last = {(r["picture"], r["person"]) for r in R}, {}
    for b in book:                                             # what was asked last about a place counts
        for n in (b["picture"], *b["also"]):
            last[n, b["person"], b["side"], b["kind"]] = b["round"]
    signs, seen, missing, odd, sizes = defaultdict(list), {}, [], [], defaultdict(list)
    cartoon = read(d / "fingers.json", {})
    for b in book:
        who, asks = (b["person"], b["side"]), FORM[b["kind"]]["ask"]
        here = [n for n in (b["picture"], *b["also"]) if (n, b["person"]) in now and last[(n, *who, b["kind"])] == b["round"]]
        if not here:
            continue
        for g in b["pages"]:
            a = (read(d / "answers" / f"{g}.json") or {}).get(f"{b['key']}-{b['kind']}")
            if not isinstance(a, list) or len(a) != len(asks) + 1:
                missing.append(f"{g}: {b['key']}-{b['kind']}")
                continue
            if wrong := _unfit(asks, a):                       # that is no answer, and the whole card has none. It had counted as "nothing wrong"
                odd.append(f"{g}: {b['key']} {wrong}")
                missing.append(f"{g}: {b['key']}-{b['kind']}")
                continue
            got = {}
            for q, v in zip(asks, a[1:]):
                m = ord(str(v).strip()[:1].upper() or "?") - 65
                got[q["id"]], weight = q["answers"][m]
                if q["id"] == SHORT and got[q["id"]].startswith("half") and b["person"] in cartoon and not any("forearm" in x for x in measured(J.get((here[0], b["person"])), b["side"])):
                    weight = 0                                 # the large glove of a cartoon hides half a forearm: only if the joints say it too is it short
                if weight:
                    signs[(here[0], *who)].append((weight, g, b["kind"], got[q["id"]]))
            if b["kind"] == "follow" and got.get("goes", "").startswith("out of the picture") and _shoulder_seen(d, J.get((here[0], b["person"])), b["side"], here[0]):
                signs[(here[0], *who)].append((3, g, "follow", "the arm is said to be outside the picture, but its shoulder is in it"))
            if b["kind"] == "hand" and hand_of(got) not in ("", b["side"]):
                signs[(here[0], *who)].append((1.5, g, "hand", f"it looks like a {hand_of(got)} hand on the {b['side']} arm"))
            for n in here:
                seen[(n, *who)] = here
    for (n, w), a in J.items():
        for s in (*SIDES, "neck") if (n, w) in now else ():
            for text in measured(a, s):
                signs[(seen.get((n, w, s)) or [n])[0], w, s].append((1, "measured", "measured", text))
        for text in neck_size(a) if (n, w) in now else ():     # nobody asked about it: a finding of its own
            sizes[w].append(n)
            signs[(seen.get((n, w, "neck")) or [n])[0], w, "neck"].append((1.5, "measured", "measured", text))
    out = []
    for (n, w, s), L in signs.items():
        strong = {(g, text) for weight, g, _, text in L if weight >= 2}
        weak = sum(weight for weight, _ in {(weight, text) for weight, _, _, text in L if weight < 2})
        state = "FAULT" if len(strong) > 1 or strong and weak or any(weight > 2 for weight, *_ in L) else "look" if strong or weak >= 1.5 else "one weak sign"
        out.append(dict(state=state, picture=n, person=w, side=s, checkers=len({g for _, g, _, _ in L} - {"measured"}),
                        signs=" | ".join(dict.fromkeys(f"{kind}: {text}" for _, _, kind, text in sorted(L, key=lambda x: -x[0]))), also=" ".join(x for x in seen.get((n, w, s), []) if x != n)))
    (d / "missing.json").write_text(json.dumps(sorted({m.split(": ", 1)[1] for m in missing})), encoding="utf-8")
    out.sort(key=lambda r: (LOOKS[r["state"]], r["person"], r["picture"], r["side"]))
    out, waits, cleared = court(d, out, book, {(r["picture"], r["person"]): r for r in R})
    out.sort(key=lambda r: (LOOKS[r["state"]], r["person"], r["picture"], r["side"]))
    with open(d / "faults.csv", "w", encoding="utf-8", newline="") as h:
        c = csv.DictWriter(h, ["state", "picture", "person", "side", "checkers", "signs", "also", "judge"])
        c.writeheader()
        c.writerows(out)
    C, n = Counter(r["state"] for r in out), sheets(d, book, [r for r in out if r["state"] != "one weak sign"])
    bad = C["FAULT"] + C["look"]
    print(f"{'LOOK' if bad or missing else 'OK'} {2 * len(R)} arms and {len(R)} necks of {len(R)} people: {C['FAULT']} faults, {C['look']} to look at, {C['one weak sign']} with one weak sign: {d / 'faults.csv'}" + (f". The stronger reader has turned down {cleared}" if cleared else ""))
    if waits:
        print(f"   {waits} of the faults wait for the stronger reader, who sees the whole picture: run, then judge once more. Nobody repairs anything before")
    for w in people(R):
        if q := Counter(r["state"] for r in out if r["person"] == w):
            print(f"   {w}: " + ", ".join(f"{q[k]} {k}" for k in LOOKS if q[k]))
        many = [r for r in out if r["person"] == w and r["side"] == "neck" and r["state"] != "one weak sign"]
        if many:
            print(f"   {w}: {len(many)} necks named. A wrong neck comes from the body or the costume: look at every neck of {w} in these clothes, also at those that were not named")
    for w, L in sizes.items():
        L = list(dict.fromkeys(L))
        print(f"NECK of {w}: too long or too thick against the head in {len(L)} pictures ({' '.join(L[:6])}{' ...' if len(L) > 6 else ''}). It is the same neck in every picture: "
              "repair it once in the body or the head, chin down to the collar, then draw every picture of this person anew")
    necks_seen(d, book, R)
    if say := sharp.told(_sharp(d)):
        print(say)
    if missing:
        print(f"{len(missing)} answers are missing, nobody has looked there: " + "; ".join(missing[:8]) + (" ..." if len(missing) > 8 else ""))
    if odd:
        print(f"{len(odd)} letters are not in the list, so nobody has answered there: " + "; ".join(odd[:5]))
    _once_more(d, missing)
    if n:
        print(f"Now look at {d / 'faults-1.jpg'}" + (f" to faults-{n}.jpg" if n > 1 else "") + " yourself, large. If you want to call a named drawing good, enlarge it first and write down why")
    return 1 if bad or missing else 0


COURT = [("it is so, and somebody who watches the film will see that something is wrong with this arm, hand or neck", "FAULT"), ("something is a little off, but nobody will notice it while the film runs", "look"),
         ("the drawing is right, the checker mistook something that is plain in the picture: the arm goes behind somebody, points at us and looks short, the hand pushes or rests instead of holding, the edge of the picture or a thing cuts it off, the sleeve is wide, everybody in this film has hands of this kind", ""),
         ("what is claimed is not there", ""), ("nobody can tell from this picture", "look")]
CLAIMS = 8                                                     # on one page


def court(d, out, book, R):
    """The last look before somebody gets an order. A small checker sees one arm and nothing else, so it stumbles over every hand that pushes and every sleeve at the edge of the picture. A stronger reader sees the whole picture and the place
    beside it, and says whether the claim is right. -> (what is left, how many wait for that look, how many it has turned down). Measured: references/joint-swarm.md"""
    K, left, waits, cleared = read(d / "court.json", {}), [], [], 0
    for k, q in K.items():
        if q.get("page") and (d / "answers" / f"{q['page']}.json").exists():
            a = (read(d / "answers" / f"{q['page']}.json") or {}).get(q["id"])
            if isinstance(a, list) and len(a) > 1 and str(a[1]).strip()[:1].upper() in "ABCDE":
                q.update(why=str(a[0])[:160], said=str(a[1]).strip()[:1].upper())
            q["page"] = ""
    for r in out:
        if r["state"] != "FAULT":
            left.append(r)
            continue
        k = f"{r['picture']} {r['person']} {r['side']}"
        of = hashlib.sha1(r["signs"].encode()).hexdigest()[:10]
        q = K.get(k)
        if not q or q["of"] != of:
            q = K[k] = {"id": f"claim-{hashlib.sha1(k.encode()).hexdigest()[:6]}", "of": of, "said": "", "why": "", "page": ""}
        if q["said"]:
            state = COURT[ord(q["said"]) - 65][1]
            if not state:
                cleared += 1
                continue
            left.append({**r, "state": state, "judge": q["why"]})
        else:
            left.append({**r, "judge": "waits"})
            waits.append((k, r, q))
    todo = [w for w in waits if not w[2]["page"]]
    number = 1 + max([int(f.stem.split("-r")[1].split("-")[0]) for f in (d / "tasks").glob("claims-r*-j*.md")] or [0])
    todo = [(k, r, q, f) for k, r, q in todo if (f := _whole(d, r, q["id"], book, R))]
    for n in range(0, len(todo), CLAIMS):
        name = f"claims-r{number}-j{n // CLAIMS + 1}"
        T = ["# Is it really so?", "", "Checkers who saw nothing but one arm, hand or neck claim that something is wrong with it, in a drawing of an animated film. Each knew one question. Some claims are right, many are not. You decide, one by one.", "",
             "Each picture shows on the left the whole picture of the film, with a red frame round the person, and beside it the place itself, large. Look for exactly what is claimed. Follow the arm from the shoulder over the elbow to the wrist, "
             "or the neck from the jaw into the collar, and ask whether a living body could look like that from here. Then ask what somebody would say who pays for this film and sees it on a large screen: badly drawn, or not?", "", *RULES,
             "## The question, the same for every picture", "1. Is the claim right?", *(f"   {chr(65 + i)} {a}" for i, (a, _) in enumerate(COURT)), "", 'For every picture: ["what you see there that decides it, at most 12 words", "A"], with the letter of your answer in the second place.', "",
             "## What to write", '{"NAME": ["...", "C"], ...}, one line for each picture, with the names as in the list.', f"Write this one JSON object with the Write tool into {d / 'answers' / (name + '.json')}. Then reply with one line: how many pictures.", "", "## Pictures"]
        for k, r, q, f in todo[n:n + CLAIMS]:
            q["page"] = name
            place = "neck" if r["side"] == "neck" else f"{r['side']} arm and hand (the person's own {r['side']})"
            T += [f"- {q['id']}: {f}", f"   The claim about the {place}: {' | '.join(r['signs'].split(' | ')[:3])}"]
        (d / "tasks" / f"{name}.md").write_text("\n".join(T) + "\n", encoding="utf-8")
    (d / "court.json").write_text(json.dumps(K), encoding="utf-8")
    return left, len(waits), cleared


def _whole(d, r, name, book, R, high=640):
    """One picture for the stronger reader: the whole picture of the film with a frame round the person, and beside it what the checkers saw."""
    whole = cv2.imread(str(d / "pictures" / f"{r['picture']}.png"))
    parts = []
    for kind in ("neck",) if r["side"] == "neck" else ("arm", "hand"):
        b = next((b for b in reversed(book) if (b["person"], b["kind"], b["side"]) == (r["person"], kind, r["side"]) and r["picture"] in (b["picture"], *b["also"])), None)
        i = cv2.imread(str(d / "cuts" / b["file"])) if b else None
        if i is not None:
            parts.append(i)
    if whole is None and not parts:
        return ""
    if whole is not None and (r["picture"], r["person"]) in R:
        x0, y0, x1, y1 = (int(v) for v in R[r["picture"], r["person"]]["box"])
        t = max(2, whole.shape[1] // 400)
        cv2.rectangle(whole, (max(x0, t), max(y0, t)), (min(x1, whole.shape[1] - t), min(y1, whole.shape[0] - t)), (30, 30, 230), t)
        parts = [whole, *parts]
    cells = []
    for i in parts:
        k = min(high / i.shape[0], 900 / i.shape[1])
        i = cv2.resize(i, None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
        cells.append(cv2.copyMakeBorder(i, 0, high - i.shape[0], 0, 10, cv2.BORDER_CONSTANT, value=(255, 255, 255)))
    f = d / "cuts" / f"{name}.jpg"
    cv2.imwrite(str(f), np.hstack(cells), [cv2.IMWRITE_JPEG_QUALITY, 90])
    return str(f)


PARTS = ("neck", *(f"{w} {k}" for w in SIDES for k in ("arm", "hand")))


def unmeasured(d, shot, who):
    """Which parts of somebody in this shot has nobody looked at? ["neck", "left arm", "right hand", ...]; [] = everything that is in the picture was asked about. Who was cut out nowhere (drawn flat, without joints, too small for a cut-out, never on
    one of the chosen pictures) has been asked about nothing: all of it. What the joints put outside the picture or behind the body is no gap, and neither is what a film with a machine of its own calls null."""
    of = lambda w: re.sub(r"\+\d+$", "", w)
    try:
        R = [r for r in rows(d) if r["picture"].rpartition("_")[0] == shot and of(r["person"]) == who]
    except Wrong:
        R = []
    if not R:
        return list(PARTS)
    J, now, seen, blind = read(d / "joints.json") or {}, {(r["picture"], r["person"]) for r in R}, set(), set()
    for b in read(d / "asked.json", []):
        if not any((n, b["person"]) in now for n in (b["picture"], *b["also"])):
            continue
        part, asks = b["side"] if b["kind"] == "neck" else f"{b['side']} {'hand' if b['kind'] == 'hand' else 'arm'}", FORM[b["kind"]]["ask"]
        A = [a for g in b["pages"] if isinstance(a := (read(d / "answers" / f"{g}.json") or {}).get(f"{b['key']}-{b['kind']}"), list) and len(a) == len(asks) + 1 and not _unfit(asks, a)]
        said = [[q["answers"][m][0] for q, v in zip(asks, a[1:]) if 0 <= (m := ord(str(v).strip()[:1].upper() or "?") - 65) < len(q["answers"])] for a in A]
        (seen if any(sum(x == "cannot tell" for x in L) * 2 <= len(L) and L for L in said) else blind).add(part)      # an eye that can say nothing about most of it has not seen it
    lost = set()
    for r in R:
        a = (J.get(r["picture"]) or {}).get(r["person"])
        if a is None:                                          # the places were read off a ruler: then they stand in the answers, and what was cut out is all there is
            continue
        same = a.get("same") or {}
        if "neck" not in seen and "neck" not in same and "neck" not in a and not (a.get("hair_top") and a.get("chin")):
            lost.add("neck")                                   # nobody has said where it is. "neck": null would say that it is not in the picture
        for w in SIDES:
            q = a.get(w)
            if w in same or w in a and q is None:
                continue
            lost |= {f"{w} {k}" for k, need in (("arm", ("elbow", "wrist")), ("hand", ("wrist", "tips"))) if not any((q or {}).get(j) for j in need)}
    return [x for x in PARTS if x in (lost | blind) - seen]


def told(d, pieces, back):
    """The findings of the judge as results of the studio line, for people in shots (material.Piece): FAULT is a fault, look a look. Who waits for a place in the budget, or got no answer, stays open."""
    F = []
    if (d / "faults.csv").exists():                            # it is not there if nobody in this film could be cut out
        with open(d / "faults.csv", encoding="utf-8", newline="") as h:
            F = list(csv.DictReader(h))
    waits = {(a.rpartition("_")[0], w) for a, w in read(d / "waits.json", [])}
    lost, book = read(d / "missing.json", []), read(d / "asked.json", [])
    waits |= {(n.rpartition("_")[0], b["person"]) for b in book for n in (b["picture"], *b["also"]) if f"{b['key']}-{b['kind']}" in lost}
    asked = {(n.rpartition("_")[0], b["person"]) for b in book for n in (b["picture"], *b["also"])}
    seen, out = {(r["picture"].rpartition("_")[0], r["person"]) for r in rows(d)}, {}
    of = lambda w: re.sub(r"\+\d+$", "", w)                    # the same person twice in one picture is called "guard+2" there (_called)
    waits, asked, seen = ({(shot, of(w)) for shot, w in q} for q in (waits, asked, seen))
    for p in pieces:
        k = p.shots[0], p.about["who"]
        mine = [r for r in F if of(r["person"]) == k[1] and r["state"] in ("FAULT", "look") and any(n.rpartition("_")[0] == k[0] for n in (r["picture"], *r["also"].split()))]
        wait = any(r.get("judge") == "waits" for r in mine)     # nobody gets an order before the stronger reader has said that it is so
        mine = [r for r in mine if r.get("judge") != "waits"]
        mine.sort(key=lambda r: LOOKS[r["state"]])
        say = "; ".join(f"{'neck' if r['side'] == 'neck' else r['side'] + ' arm and hand'} on picture {next(n for n in (r['picture'], *r['also'].split()) if n.rpartition('_')[0] == k[0]).rpartition('_')[2]}: {r['signs']}" + (f" [the judge: {r['judge']}]" if r.get("judge") else "") for r in mine[:6])
        pic = next((str(f) for r in mine for b in reversed(book) if (b["person"], b["side"], b["picture"]) == (r["person"], r["side"], r["picture"]) if (f := d / "cuts" / b["file"]).exists()), "")
        out[p.key] = {"weight": 2 if mine and mine[0]["state"] == "FAULT" else 1 if mine else 0, "say": f"{k[1]}: {say}" if mine else "", "numbers": {"faults": sum(r["state"] == "FAULT" for r in mine), "looks": sum(r["state"] == "look" for r in mine)},
                      "picture": pic, "back": back, "print": p.print, "shots": p.shots, "by": f"checkers ({len({g for b in book if of(b['person']) == k[1] for g in b['pages']})} pages)" if k in asked else "nobody: neither arm, hand nor neck could be cut out",
                      "open": wait or k in waits or k in seen and k not in asked}
    return out


def sheets(d, book, L, wide=460, across=4, down=3):
    """Everything that was named, large, with the name above it: for the eye of the director."""
    for f in d.glob("faults-*.jpg"):
        f.unlink()
    cells = []
    for r in L:
        b = next((b for k in KINDS for b in reversed(book) if (b["person"], b["kind"], b["side"]) == (r["person"], k, r["side"]) and r["picture"] in (b["picture"], *b["also"])), None)
        i = cv2.imread(str(d / "cuts" / b["file"])) if b else None
        if i is None:
            continue
        k = wide / max(i.shape[:2])
        i = cv2.resize(i, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
        o = np.full((wide + 30, wide, 3), 255, "u1")
        o[30:30 + i.shape[0], :i.shape[1]] = i
        cv2.putText(o, f"{r['person']} {r['picture']} {r['side']}  {r['state']}", (6, 21), 0, .55, (0, 0, 190) if r["state"] == "FAULT" else (60, 60, 60), 2, cv2.LINE_AA)
        cells.append(o)
    pages = [cells[a:a + across * down] for a in range(0, len(cells), across * down)]
    for n, c in enumerate(pages):
        c = c + [np.full_like(c[0], 255)] * (-len(c) % across)
        cv2.imwrite(str(d / f"faults-{n + 1}.jpg"), np.vstack([np.hstack(c[a:a + across]) for a in range(0, len(c), across)]), [cv2.IMWRITE_JPEG_QUALITY, 90])
    return len(pages)


# -------------------------------------------------------------------- the words
def main(words):
    if len(words) < 2 or words[0] not in ("film", "new", "points", "make", "run", "judge"):
        print(__doc__)
        return 2
    what, where = words[0], Path(words[1]).resolve()
    home = where if (where / "film.json").exists() else None
    d = where / "out" / "swarm" if home else where
    try:
        if what == "new":
            return new(d, words[2:])
        s, rest = settings(d, words[2:])
        if rest and what != "film":
            raise Wrong(f"I do not know the word {rest[0]!r}")
        if what == "film":
            if not home:
                raise Wrong(f"{where} has no film.json. For films that were not made with this skill: new")
            if s["level"] != "off":
                film(d, home, rest)
            return make(d, s) if s["level"] != "off" else make_nothing()
        return points(d) if what == "points" else make(d, s) if what == "make" else run(d, s) if what == "run" else judge(d)
    except Wrong as e:
        print(f"CANNOT RUN {e}")
        return 2


def make_nothing():
    print("OK the checkers are off for this film. Look at every arm, hand and neck yourself, enlarged, and say in the report that nobody else did")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
