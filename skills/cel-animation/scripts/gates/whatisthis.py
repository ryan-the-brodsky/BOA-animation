"""An effect or a thing: does a stranger know what it is? What nobody can name does not tell its story. Of a film made here the table knows the right answer and the card shows the place enlarged; of any other film
the card shows four pictures of the shot, and the fault is that there is something which nobody can name. Page: systems/5-place-and-light.md"""
import json
import random
import shutil
import tempfile
from pathlib import Path

import cv2
import numpy as np

from attempts import side_by_side
from material import Material, card, sha

NONE = "there is nothing of that kind"
KINDS = ["fire, smoke, dust or steam", "rain, snow, water, sweat or tears", "electricity or lightning", "speed, wind or a hit", "the light of a lamp, a window or the sun", "small things that fly or fall: leaves, paper, coins, sparks, rubble"]
OF = dict(dust=0, smoke=0, steam=0, flame=0, fire=0, rain=1, snow=1, sparks=5, leaves=5, bits=5, gust=5)
STOCK = ["a cup", "a letter", "a lamp", "a telephone", "a knife", "a bag", "a hat", "a bottle", "a key", "a wheel", "a book", "a rope"]
ASKED = "the drawn lines, rings, lights, drops, clouds or small flying things in these pictures"


def quarter(M, s, wide=500):
    n = s["n"]
    F = sorted({int(round(x)) for x in np.linspace(min(3, n - 1), max(n - 4, 0), 4)})
    P = M.pictures([(s["shot"], f) for f in F], wide=wide)
    return [P[s["shot"], f] for f in F]


def enlarged(M, s, kind, i, folder):
    """Four pictures of the place where row i of the effects or things is: found by drawing the shot once more without it."""
    row = s["row"][kind][i]
    a = int(row.get("from", 0) if isinstance(row.get("from", 0), (int, float)) else 0)
    b = min(s["n"], int(a + row["frames"]) if row.get("frames") else int(row.get("until", s["n"])))
    a = max(0, min(a, s["n"] - 1))
    F = sorted({int(round(x)) for x in np.linspace(min(a + 4, b - 1), max(b - 3, a), 4)})
    home = Path(tempfile.mkdtemp(prefix="without-"))
    try:
        for f in M.home.iterdir():
            if f.name not in ("out", "film.json"):
                (home / f.name).symlink_to(f)
        table = json.loads((M.home / "film.json").read_text(encoding="utf-8"))
        q = next(x for x in table["shots"] if str(x["shot"]) == s["shot"])
        q[kind] = [r for j, r in enumerate(q[kind]) if j != i]
        (home / "film.json").write_text(json.dumps(table), encoding="utf-8")
        A, B = M.pictures([(s["shot"], f) for f in F], wide=1920), Material(home).pictures([(s["shot"], f) for f in F], wide=1920)
    finally:
        shutil.rmtree(home)
    D = np.max([np.abs(A[k].astype(np.int16) - B[k]).max(2) for k in A], axis=0) > 14
    if D.sum() < 60:
        return None                                            # nobody sees it
    ys, xs = np.where(D)
    x0, x1, y0, y1 = np.percentile(xs, 1), np.percentile(xs, 99), np.percentile(ys, 1), np.percentile(ys, 99)
    w = max(1.5 * (x1 - x0), 2.4 * (y1 - y0), 380)              # some of what is round it: a drop is a tear because of the cheek
    h, W, H = w * .62, D.shape[1], D.shape[0]
    x0, y0 = int(np.clip((x0 + x1 - w) / 2, 0, max(0, W - w))), int(np.clip((y0 + y1 - h) / 2, 0, max(0, H - h)))
    return [cv2.resize(A[k][y0:int(y0 + h), x0:int(x0 + w)], (500, 310), interpolation=cv2.INTER_AREA) for k in sorted(A)]


def one(P, key, folder, right, say=ASKED, names=None):
    f = card(Path(folder) / f"whatisthis-{key}.jpg", P, across=2, letters=[str(k) for k in range(1, len(P) + 1)])
    return {"key": key, "file": str(f), "say": say, "choices": {"what": names or [NONE, *KINDS]}, "right": {} if right is None else {"what": right}}


def cards(M, pieces, folder):
    out = []
    for p in pieces:
        s = M.shot(p.key)
        about = {"piece": p.key, "shot": p.key, "seconds": p.seconds}
        if not M.made:
            if s["n"] >= 8:
                out.append({**one(quarter(M, s), p.key, folder, None), **about})
            continue
        for i, r in enumerate(s["row"].get("effects", ())):
            if r.get("effect") in OF and (P := enlarged(M, s, "effects", i, folder)):
                out.append({**one(P, f"{p.key}-{r['effect']}{i + 1}", folder, 1 + OF[r["effect"]]), **about})
        for i, r in enumerate(s["row"].get("things", ())):
            name = str(r.get("name") or r["thing"]).replace("_", " ").replace("-", " ")
            if any(x["row"].get("things") and str(r["thing"]) in [t["thing"] for t in x["row"]["things"]] for x in M.shots()[:M.shots().index(s)]):
                continue                                       # asked where one sees it first
            if P := enlarged(M, s, "things", i, folder):
                rest = [x for x in STOCK if not set(x.split()) & set(name.split())]
                random.Random(sha(name)).shuffle(rest)
                out.append({**one(P, f"{p.key}-{name.replace(' ', '')}", folder, 0, "the thing in the middle", [name, *rest[:5]]), **about})
    return out


def planted(folder):
    """Real effects of the machine in the example film, and the same pictures with something painted over them that means nothing: rings, stripes, blots."""
    home = Path(tempfile.mkdtemp(prefix="what-")) / "film"
    shutil.copytree(Path(__file__).resolve().parents[2] / "assets" / "example-film", home, ignore=shutil.ignore_patterns("*.mp4", "out"))
    table = side_by_side(json.loads((home / "film.json").read_text(encoding="utf-8")))
    good = [("101", None), ("102", None), ("103", None), ("104", dict(effect="rain", area=[0, 0, 3840, 2160], size=2.5, amount=160)), ("101", dict(effect="snow", area=[0, 0, 3840, 2160])), ("104", dict(effect="fire", at=[1900, 1800], size=2.5)),
            ("101", dict(effect="smoke", at=[1900, 1700])), ("104", dict(effect="leaves", area=[0, 0, 3840, 2160], amount=22, size=3.)), ("101", dict(effect="dust", at=[1900, 1850], size=5., frames=160)), ("103", dict(effect="rain", area=[0, 0, 4200, 3000]))]
    out = []
    for n, (name, e) in enumerate(good, 1):
        t = json.loads(json.dumps(table))
        if e:
            next(r for r in t["shots"] if r["shot"] == name)["effects"] = [e]
        (home / "film.json").write_text(json.dumps(t), encoding="utf-8")
        M = Material(home)
        out.append((one(quarter(M, M.shot(name)), str(n), folder, 1 + OF[e["effect"]] if e else None), {}))
    (home / "film.json").write_text(json.dumps(table), encoding="utf-8")
    M = Material(home)
    bad = [("101", "rings", .32, .62, .10), ("102", "rings", .62, .72, .16), ("104", "rings", .66, .5, .05), ("103", "stripes", .5, .5, .2), ("101", "stripes", .5, .6, .09), ("104", "blots", .5, .5, .3), ("102", "blots", .4, .5, .12), ("103", "arcs", .4, .5, .14)]
    for n, (name, what, x, y, r) in enumerate(bad, len(good) + 1):
        P = [nothing(p, what, x, y, r, k) for k, p in enumerate(quarter(M, M.shot(name)))]
        out.append((one(P, str(n), folder, None), {"what": [len(KINDS) + 1]}))
    shutil.rmtree(home.parent)
    return out


def nothing(p, what, x, y, r, k):
    """Drawn as carefully as an effect, but nobody knows what it should be."""
    p, h, w = p.copy(), *p.shape[:2]
    X, Y, R, own, light = int(x * w), int(y * h), r * w, np.random.default_rng(5), (240, 235, 220)
    if what == "rings":
        for a, b in ((1., .26), (.8, .34)):
            cv2.ellipse(p, (X + 2 * k, Y), (int(R * a), int(R * b)), 4 * k, 0, 360, light, 1, cv2.LINE_AA)
    elif what == "arcs":
        for j in range(5):
            cv2.ellipse(p, (X + int(.5 * R * j), Y), (int(.4 * R), int(R)), 0, -60, 60 + 5 * k, light, 1, cv2.LINE_AA)
    elif what == "stripes":
        for j in range(6):
            cv2.line(p, (X + int(R * (j / 3 - 1)), Y - int(.7 * R)), (X + int(R * (j / 3 - 1)), Y + int(.5 * R) + 2 * k), light, 2, cv2.LINE_AA)
    else:
        for a in own.uniform(-1, 1, (7, 3)):
            cv2.ellipse(p, (int(X + R * a[0]), int(Y + .5 * R * a[1])), (int(4 + 9 * abs(a[2])), int(3 + 5 * abs(a[0]))), 90 * a[2], 0, 360, (200, 120, 190), -1, cv2.LINE_AA)
    return p
