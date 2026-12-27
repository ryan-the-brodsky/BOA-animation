#!/usr/bin/env python3
"""stylekit.py: a style of animation as a data picture that is measured first and guards every shot afterwards. The way there: styles/README.md.

  stylekit.py new NAME [FOLDER]                 an empty style kit, FOLDER/NAME (FOLDER: styles, where you stand)
  stylekit.py where KIT                         which step of the way comes next, and what is missing for it
  stylekit.py measure KIT                       reads the kept stills and the clips in KIT/bench and writes their ranges into KIT/profile.json
  stylekit.py show KIT [OUT.svg]                the whole data picture: every range, with number and reading error; OUT.svg draws the time and the print
  stylekit.py compare KIT KIT [OUT.svg]         two styles side by side, the numbers that separate them most come first
  stylekit.py still KIT PICTURE|FOLDER ...      do these drawings lie inside the style?
  stylekit.py film KIT MOVIE [FIRST LAST] [--json OUT.json] [--meant ID "why"]      does this film, or this shot? Ends with 1 if a number that refuses lies outside, or more than half of all numbers
  stylekit.py moments KIT LIST.csv              loud moments, columns at,to in seconds: how far apart, how long
  stylekit.py check KIT                         may this kit be used and handed on? Every range has its source, and nothing in it belongs to others
  stylekit.py pack KIT PLUGIN                   puts the kit as a skill into your own plugin, the folder PLUGIN; makes the plugin if there is none. bench/ stays here

KIT is a folder with profile.json, or a name: western-1940s lies in styles/, anime-elegant is a plugin of its own in the same repository (kits/anime-elegant).
In the profile every measure has: id, what, unit, low, mid, high, n (how many were measured), of (what), error (of the reading), tool, and rule:
  refuse   a film outside is not released: change the drawing, or change the limit in the profile, with the reason beside it. Is this film meant so? --meant film.body "the ball scene is one long dance": the reason is printed and stands in OUT.json
  look     outside is said, somebody has to know why
  aim      for whoever draws; no program can read it from a finished picture yet
low to high is what real work does. limit, if it is there, is where the gate closes: [least, most], and limit_why says why it is not simply low and high.
"""
if __name__ == "__main__":                                     # the Python that has the packages
    import sys
    from pathlib import Path
    sys.path.insert(1, str(Path(__file__).resolve().parent.parent))
    import right_python; right_python.go()
import csv
import datetime
import json
import re
import shutil
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
STYLES = HERE.parent.parent / "styles"
KITS = HERE.parents[3] / "kits"                                # kits that have become plugins of their own: kits/NAME/skills/NAME
sys.path[:0] = [p for p in (str(HERE), str(HERE.parent)) if p not in sys.path]
import stills
import votes

FOREIGN = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".mp4", ".mov", ".webm", ".mkv", ".m4v", ".wav", ".mp3", ".m4a", ".aac", ".flac", ".npz", ".npy"}
MOVIES = (".mp4", ".mov", ".webm", ".mkv", ".m4v")
RULES = ("refuse", "look", "aim")
WORDS = {"line.width": ("middle width of the drawn lines", "pixels at 1080 lines, read at 480"), "line.dark": ("how much darker a line is than its surroundings", "lightness 0 to 100"), "print.edge": ("width of an edge, sharp to soft", "pixels in a picture 768 wide"),
         "print.grain": ("restlessness of flat paint", "lightness"), "colour.mid": ("strength of colour, middle", "chroma"), "colour.high": ("strength of colour, strongest tenth", "chroma"), "colour.one": ("how much one hue rules", "% of the colour"),
         "light.low": ("lightness of the dark quarter", "0 to 100"), "light.mid": ("lightness of the middle", "0 to 100"), "light.high": ("lightness of the light quarter", "0 to 100"), "light.black": ("nearly black", "% of the picture"), "flat": ("perfectly flat paint", "% of the picture"),
         "film.body": ("a body moves", "share of the time"), "film.face": ("only a face moves", "share of the time"), "film.camera": ("only the camera moves", "share of the time"), "film.nothing": ("nothing moves at all", "share of the time"),
         "film.drawings": ("new drawings of a body", "a second"), "film.cuts": ("cuts", "a minute"), "move.pictures": ("one movement lasts", "pictures (24 a second)"), "move.drawings": ("one movement has", "drawings"), "move.rest": ("then the body rests for", "pictures"),
         "shot.body": ("a body moves in a single shot; middle and nine tenths of the time", "share of the shot")}


def stop(text):
    print("CANNOT RUN: " + text)
    raise SystemExit(2)


def folder(kit):
    for p in (Path(kit), STYLES / kit, KITS / kit / "skills" / kit):
        if (p / "profile.json").is_file():
            return p
    stop(f"'{kit}' is no style kit: there is no profile.json. Begin one with: stylekit.py new NAME")


def front(k):
    """The page that tells an agent when to use this kit: skill/SKILL.md while it grows, on top once it is packed; None if there is none."""
    return next((p for p in (k / "skill" / "SKILL.md", k / "SKILL.md") if p.is_file()), None)


def load(kit):
    p = folder(kit) / "profile.json"
    try:
        P = json.loads(p.read_text(encoding="utf-8"))
        ids = [m["id"] for m in P["measures"]]
    except (ValueError, KeyError, TypeError) as e:
        stop(f"{p} cannot be read: {e}")
    twice = {i for i in ids if ids.count(i) > 1}
    return P if not twice else stop(f"{p} has '{twice.pop()}' twice.")


def by_id(P):
    return {m["id"]: m for m in P["measures"]}


def save(kit, P):
    p = folder(kit) / "profile.json"
    head = json.dumps({k: v for k, v in P.items() if k != "measures"}, indent=1, ensure_ascii=False)[:-2]
    p.write_text(head + ',\n "measures": [\n' + ",\n".join("  " + json.dumps(m, ensure_ascii=False) for m in P["measures"]) + "\n ]\n}\n", encoding="utf-8")


def put(P, id, **new):
    """Writes what was measured, and leaves alone what a person has decided: rule, limit, limit_why."""
    m = by_id(P).get(id)
    if m is None:
        what, unit = WORDS.get(id, (id, ""))
        m = dict(id=id, what=what, unit=unit)
        P["measures"].append(m)
    m.update({k: round(v, 4) if isinstance(v, float) else v for k, v in new.items()})
    m.setdefault("rule", "look")


def number(v):
    return "-" if v is None else f"{v:.0f}" if abs(v) >= 100 else f"{v:.1f}" if abs(v) >= 10 else f"{v:.2f}".rstrip("0").rstrip(".") if v else "0"


def limits(m):
    """Between which values the gate lets a film through."""
    a, b = m.get("limit") or (m.get("low"), m.get("high"))
    return a, b


def inside(m, x):
    a, b = limits(m)
    e = m.get("error") or 0.
    return (a is None or x >= a - e) and (b is None or x <= b + e)


# ---------------------------------------------------------------- reading a film
def rate(movie):
    c = cv2.VideoCapture(str(movie))
    f, n = c.get(cv2.CAP_PROP_FPS), int(c.get(cv2.CAP_PROP_FRAME_COUNT))
    c.release()
    return f, n


def read_film(movie, a=0, b=10 ** 9):
    """(numbers of the whole, its shots, the raw parts for adding up). Only ordinary pictures at 24 a second are understood."""
    import bodyshare
    import motion
    if Path(movie).is_file():
        f, _ = rate(movie)
        if not 23. <= f <= 25.5:
            stop(f"'{movie}' runs at {f:.2f} pictures a second. Every count here means 24. Bring it there first, for example with ffmpeg -i IN -vf fps=24 OUT.mp4 (a television copy with repeated pictures: -vf fieldmatch,decimate).")
    R = motion.scan(str(movie), a, b)
    if R is None:
        stop(f"'{movie}' cannot be opened.")
    parts = motion.shots(R)
    L = [dict(bodyshare.shot(R, p, q), at=int(R["nr"][p])) for p, q in parts if q - p > 12]
    if not L:
        stop(f"'{movie}' has no shot longer than half a second.")
    T = bodyshare.total(L)
    N = {"film.body": T["body"], "film.face": T["face"], "film.camera": T["camera"], "film.nothing": T["nothing"], "film.drawings": T["a_second"]}
    if sum(len(s["moves"]) for s in L):
        N.update({"move.pictures": T["a_move"], "move.drawings": T["in_drawings"], "move.rest": T["rest"]})
    if len(parts) > 3:                                         # a single shot has no rhythm of cuts
        N["film.cuts"] = 60 * 24 * len(parts) / len(R["nr"])
    return N, L


def some_pictures(movie, a, b, many=24):
    """Numbers of pictures spread over the film, the middle of each."""
    c, out = cv2.VideoCapture(str(movie)), []
    n = int(c.get(cv2.CAP_PROP_FRAME_COUNT))
    for i in np.linspace(a, min(b, n - 1), many + 2)[1:-1].astype(int):
        c.set(cv2.CAP_PROP_POS_FRAMES, int(i))
        ok, im = c.read()
        if ok:
            out.append(stills.numbers(im))
    c.release()
    return {k: float(np.median(v)) for k in stills.KEYS if len(v := [N[k] for N in out if k in N]) >= max(2, len(out) // 3)}


def film(kit, movie, a=0, b=10 ** 9, out=None, meant={}):
    P, (N, L) = load(kit), read_film(movie, a, b)
    N.update(some_pictures(movie, a, b) if Path(movie).is_file() else {})
    rows, checks, shots_ = [], [], []
    for m in P["measures"]:
        x = N.get(m["id"])
        if x is None or m["rule"] == "aim" or m.get("mid") is None:
            continue
        ok = inside(m, x)
        checks.append(dict(id=m["id"], what=m["what"], value=round(x, 4), limit=limits(m), rule=m["rule"], ok=ok, **({"meant": meant[m["id"]]} if not ok and m["id"] in meant else {})))
        rows.append(f"{'ok     ' if ok else 'meant  ' if m['id'] in meant else 'REFUSED' if m['rule'] == 'refuse' else 'look   '} {m['what'][:46]:46s} {number(x):>6s}   allowed {number(limits(m)[0])} to {number(limits(m)[1])}, middle {number(m['mid'])}   {m['unit']}")
    one = by_id(P).get("shot.body")
    for s in L if one and one["rule"] != "aim" else []:
        ok = inside(one, s["body"])
        shots_.append(dict(first=s["at"], pictures=s["n"], body=round(s["body"], 3), ok=ok))
        if not ok:
            rows.append(f"{'REFUSED' if one['rule'] == 'refuse' else 'look   '} the shot from picture {s['at']}, {s['n'] / 24:.1f} s: a body moves for {s['body']:.0%} of it, allowed {number(limits(one)[1])}")
    out_ = [c for c in checks if not c["ok"] and "meant" not in c]
    refused = [c for c in out_ if c["rule"] == "refuse"] + [s for s in shots_ if not s["ok"] and one["rule"] == "refuse" and "shot.body" not in meant]
    other = len(checks) > 5 and 2 * len(out_) > len(checks)     # each number alone may lie at an edge; most of them outside is another style
    if not checks:
        stop(f"the profile of '{P['name']}' has no number that can be read from a film. Nothing was asked, so nothing has passed.")
    if out:
        Path(out).write_text(json.dumps(dict(film=str(movie), kit=P["name"], date=f"{datetime.date.today()}", **{"pass": not (refused or other)}, checks=checks, shots=shots_), indent=1, ensure_ascii=False), encoding="utf-8")
    print("\n".join(rows))
    for m in P["measures"]:
        if m["rule"] == "refuse" and m["id"] not in N and m["id"] != "shot.body":
            print(f"NOT ASKED here: {m['what']} ({m['tool']})")
    print((f"REFUSED: {len(refused)} numbers lie outside of what '{P['name']}' allows." if refused else f"REFUSED: {len(out_)} of {len(checks)} numbers lie outside of '{P['name']}': this is another style." if other else f"PASSES as '{P['name']}': {len(checks)} numbers asked, {sum(not c['ok'] for c in checks)} of them to look at.") + " This cannot tell: whether it is well drawn, and whether it is any good.")
    return 1 if refused or other else 0


def still(kit, names):
    P, files, bad, all_ = load(kit), stills.pictures(names), 0, []
    M = [m for m in P["measures"] if m["id"] in stills.KEYS and m.get("mid") is not None]
    if not M or not files:
        stop("no pictures, or the profile has no numbers for single pictures (stylekit.py measure KIT).")
    for f in files:
        im = stills.read(f)
        N, blind_ = stills.numbers(im), []
        all_.append(N)
        if "line.width" not in N and any(m["id"] == "line.width" for m in M):      # what cannot be read has not passed
            blind_ = ["no line can be read: there is none, or they are thicker than about 8 pixels at 1080 lines"] if im.shape[0] >= .95 * stills.LINES else [f"only {im.shape[0]} lines high, too small to read a line: not asked"]
        out = [(m, N[m["id"]]) for m in M if m["id"] in N and not (m.get("far") or [m["low"], m["high"]])[0] - (m.get("error") or 0) <= N[m["id"]] <= (m.get("far") or [m["low"], m["high"]])[1] + (m.get("error") or 0)]
        bad += bool(out or blind_ and im.shape[0] >= .95 * stills.LINES)
        print(f"{'OUTSIDE' if out or blind_ and im.shape[0] >= .95 * stills.LINES else 'inside '} {f.name}" + "".join("\n          " + b for b in blind_) + "".join(f"\n          {m['what']} {number(x)}, only one real still in fifty lies beyond {number(m['far'][0])} or {number(m['far'][1])}" if m.get("far") else f"\n          {m['what']} {number(x)}, {number(m['low'])} to {number(m['high'])}" for m, x in out))
    lean = 0
    for m in M if len(files) >= 8 else []:                     # each picture may lie at an edge, all together may not
        v = [N[m["id"]] for N in all_ if m["id"] in N]
        if len(v) >= 8 and not m["low"] <= np.median(v) <= m["high"]:
            lean += 1
            print(f"LOOK: all {len(v)} together: {m['what']} {number(float(np.median(v)))}, the middle of a set should lie between {number(m['low'])} and {number(m['high'])}")
    print(("LOOK: " if bad or lean else "OK: ") + f"{len(files)} pictures, {bad} outside. Heads, necks, arms and hands are asked by heads.py, outlines.py and handforms.py")
    return 1 if bad or lean else 0


# ---------------------------------------------------------------- measuring
def measure(kit):
    """Stills: a tenth and nine tenths of all kept ones. Clips: bench/clips/WORK/*.mp4, low and high are the calmest and the liveliest work."""
    k, P, did = folder(kit), load(kit), 0
    kept = votes.kept(k)
    if kept:
        A, D = [], {q: [] for q in stills.KEYS}
        for i, f in enumerate(kept):
            im = stills.read(k / "bench" / f)
            A.append(stills.numbers(im))
            if i % 4 == 0:                                     # every fourth is read twice
                B = stills.numbers(stills.again(im))
                [D[q].append(B[q] - A[-1][q]) for q in B if q in A[-1]]
        for q in stills.KEYS:
            v = [a[q] for a in A if q in a]
            if len(v) >= 10:
                a, b, c, d, e = (round(float(x), 3) for x in np.percentile(v, (2, 10, 50, 90, 98)))
                put(P, q, low=b, mid=c, high=d, far=[a, e], n=len(v), of=f"kept stills of {len({votes.work(f) for f in kept})} works", error=float(np.sqrt(np.mean(np.square(D[q])) / 2)) if len(D[q]) > 2 else None, tool="stills.py")
                did += 1
        print(f"stills: {len(kept)} read" + (", too few for ranges (10 at the very least, 30 is a beginning)" if len(kept) < 10 else ""))
    works = {}
    for f in sorted((k / "bench" / "clips").rglob("*")):
        if f.suffix.lower() in MOVIES:
            works.setdefault(f.parent.name if f.parent != k / "bench" / "clips" else f.stem.split("__")[0], []).append(f)
    if works:
        import bodyshare
        S = {w: [s for f in F for s in read_film(f)[1]] for w, F in works.items()}
        L = [s for x in S.values() for s in x]
        T, W = bodyshare.total(L), {w: bodyshare.total(x) for w, x in S.items()}
        for q, key in (("film.body", "body"), ("film.face", "face"), ("film.camera", "camera"), ("film.nothing", "nothing"), ("film.drawings", "a_second"), ("move.pictures", "a_move"), ("move.drawings", "in_drawings"), ("move.rest", "rest")):
            v = [float(t[key]) for t in W.values() if t["seconds"] >= 15 and (t[key] or not q.startswith("move."))] or [float(T[key])]          # a few seconds of one work are no manner of working
            put(P, q, low=min(*v, float(T[key])), mid=float(T[key]), high=max(*v, float(T[key])), n=len(L), of=f"shots, {T['seconds']:.0f} s, {len(works)} works; low and high are the calmest and the liveliest work", error=None, tool="bodyshare.py")
        o = sorted(L, key=lambda s: s["body"])                 # by time, not by shots: a long shot counts more
        t = np.cumsum([s["n"] for s in o]) / sum(s["n"] for s in o)
        at = lambda x: float(o[int(np.searchsorted(t, x))]["body"])
        put(P, "shot.body", low=0., mid=at(.5), high=at(.9), n=len(L), of=f"shots, {T['seconds']:.0f} s, {len(works)} works", error=None, tool="bodyshare.py")
        did += 9
        print(f"clips: {T['seconds']:.0f} s in {len(L)} shots from {len(works)} works: a body moves {T['body']:.0%} of the time, nothing {T['nothing']:.0%}" + ("" if len(works) >= 3 and T["seconds"] >= 100 else ". Three works and 100 seconds of ORDINARY scenes are the least that means anything"))
    if not did:
        stop(f"nothing to measure in {k / 'bench'}: stills/KIND/WORK__name.jpg, clips/WORK/name.mp4")
    P["measured"] = f"{datetime.date.today()}"
    save(kit, P)
    print(f"{did} ranges written into {k / 'profile.json'}. Rules and limits were left as they are.")
    return 0


# ---------------------------------------------------------------- looking at it
def table(P):
    print(f"{P['name']}: {P.get('one_line', '')}")
    last = ""
    for m in P["measures"]:
        g = m["id"].split(".")[0]
        print(("\n" if g != last and last else "") + f"  {m['id']:22s} {m['what'][:52]:52s} {number(m.get('low')):>6s} {number(m.get('mid')):>6s} {number(m.get('high')):>6s}  {m['unit'][:30]:30s} n {str(m.get('n') or '-'):>4s}  {m['rule']:6s}" + (f" limit {number(limits(m)[0])} to {number(limits(m)[1])}" if m.get("limit") else ""))
        last = g


SHARES = (("film.body", "a body moves", "#257de0", "#ffffff"), ("film.face", "only a face", "#00b894", "#191919"), ("film.camera", "only the camera", "#f2a600", "#191919"), ("film.nothing", "nothing", "#d9d8d3", "#191919"))


def picture(kits, file):
    """The data picture: how the time is spent, and where line, print and colour lie. One column of names, one of bars; light ground of its own, so that it reads in a dark page too."""
    P, x = [load(k) for k in kits], lambda s: str(s).replace("&", "&amp;").replace("<", "&lt;")
    o, y, left, wide = [], 40, 190, 560
    say = lambda s, a, b, size=14, c="#191919", at="start", w="400": o.append(f'<text x="{a:.1f}" y="{b:.1f}" font-size="{size}" fill="{c}" text-anchor="{at}" font-weight="{w}">{x(s)}</text>')
    T = [p for p in P if all(by_id(p).get(i, {}).get("mid") is not None for i, *_ in SHARES)]
    if T:
        say("How the time is spent", 24, y, 17, w="600")
        y += 14
        for p in T:
            v, a = [by_id(p)[i]["mid"] for i, *_ in SHARES], float(left)
            y += 16
            thin = []                                          # too narrow for a number inside: it stands to the right of the bar
            if len(P) > 1:
                say(p["name"], left - 12, y + 19, at="end")
            for q, (_, word, c, ink) in zip(v, SHARES):
                w = wide * q / sum(v)
                o.append(f'<rect x="{a + 1:.1f}" y="{y}" width="{max(0, w - 2):.1f}" height="28" rx="3" fill="{c}"/>')
                if w > 34:
                    say(f"{q / sum(v):.0%}", a + w / 2, y + 19, 13, ink, "middle")
                else:
                    thin.append(f"{q / sum(v):.0%}")
                a += w
            if thin:
                say(", ".join(thin), left + wide + 8, y + 19, 13, "#666666")
            y += 28
        y, a = y + 28, float(left)
        for _, word, c, _ in SHARES:
            o.append(f'<rect x="{a:.1f}" y="{y - 11}" width="12" height="12" rx="2" fill="{c}"/>')
            say(word, a + 18, y, 13, "#666666")
            a += 34 + 7.4 * len(word)
        y += 44
    ids = [i for i in ("film.drawings", "move.drawings", "move.pictures", "line.width", "print.edge", "print.grain", "colour.high", "light.mid") if all(by_id(p).get(i, {}).get("mid") is not None for p in P)]
    if ids:
        say("Where the other numbers lie", 24, y, 17, w="600")
        say("bar: what real work does, mark: its middle", 24, y + 20, 13, "#666666")
        y += 26
        for i in ids:
            M = [by_id(p)[i] for p in P]
            lo, hi = min(m["low"] for m in M), max(m["high"] for m in M)
            lo = 0. if lo < .5 * hi else lo - .25 * (hi - lo)
            at = lambda v: left + .62 * wide * (v - lo) / max(1e-9, hi - lo)
            y += 24
            say(f"{M[0]['what']}, {M[0]['unit']}", left, y, 13)
            for m, p in zip(M, P):
                a, b, mid = at(m["low"]), at(m["high"]), at(m["mid"])
                y += 18
                if len(P) > 1:
                    say(p["name"], left - 12, y + 1, 13, "#666666", "end")
                o.append(f'<rect x="{a:.1f}" y="{y - 9}" width="{max(3, b - a):.1f}" height="10" rx="4" fill="#c9c8c2"/><rect x="{mid - 2:.1f}" y="{y - 12}" width="4" height="16" rx="2" fill="#191919"/>')
                say(f"{number(m['mid'])}  ({number(m['low'])} to {number(m['high'])})", left + .62 * wide + 14, y + 1, 13)
        y += 16
    if not o:
        stop("there are no numbers yet that could be drawn.")
    Path(file).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 820 {y + 10:.0f}" font-family="system-ui, -apple-system, Segoe UI, sans-serif" role="img" aria-label="{x("Data picture of " + ", ".join(p["name"] for p in P))}"><rect width="820" height="{y + 10:.0f}" rx="8" fill="#ffffff"/>' + "".join(o) + "</svg>\n", encoding="utf-8")
    print(f"drawn: {file}")


def compare(a, b, file=None):
    A, B = load(a), load(b)
    X, Y = by_id(A), by_id(B)
    rows = []
    for i in X:
        m, q = X[i], Y.get(i)
        if q and None not in (m.get("mid"), q.get("mid")):
            half = lambda r: max(1e-9, (r["high"] - r["low"]) / 2)
            rows.append((abs(m["mid"] - q["mid"]) / ((half(m) + half(q)) / 2 + (m.get("error") or 0)), m, q))
    if not rows:
        stop(f"'{A['name']}' and '{B['name']}' have no number in common.")
    print(f"{'':50s} {A['name'][:22]:>22s} {B['name'][:22]:>22s}   apart")
    for d, m, q in sorted(rows, key=lambda r: -r[0]):
        s = lambda r: f"{number(r['mid'])} ({number(r['low'])} to {number(r['high'])})"
        print(f"{m['what'][:50]:50s} {s(m):>22s} {s(q):>22s}   {d:4.1f}" + ("  a different style already by this number" if d > 1.5 else ""))
    print(f"apart: distance of the middles in half widths of the ranges. Whoever wants to go from one to the other begins at the top. {len(X.keys() ^ Y.keys())} numbers stand in only one of the two.")
    if file:
        picture([a, b], file)
    return 0


def moments(kit, file):
    M = by_id(load(kit))
    if not M.get("loud.apart") or not M.get("loud.longest"):
        stop("the profile has no loud.apart and loud.longest (seconds).")
    apart, longest, last, bad, n = limits(M["loud.apart"])[0], limits(M["loud.longest"])[1], None, 0, 0
    with open(file, newline="", encoding="utf-8") as f:
        for r in sorted(csv.DictReader(f), key=lambda r: float(r["at"])):
            a, b, n = float(r["at"]), float(r["to"]), n + 1
            why = ([f"only {a - last:.0f} s after the one before, at least {apart:.0f}"] if last is not None and a - last < apart else []) + ([f"{b - a:.0f} s long, at most {longest:.0f}"] if b - a > longest else [])
            bad += bool(why)
            print(f"{int(a // 60)}:{a % 60:04.1f}  {b - a:4.1f} s   " + ("; ".join(why) or "ok"))
            last = a
    print(("REFUSED: " if bad else "OK: ") + f"{n} loud moments, {bad} against the law of this style")
    return 1 if bad else 0


# ---------------------------------------------------------------- a kit of your own
def new(name, where_="styles"):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", name):
        stop("the name may have small letters, numbers and - only: watercolour-noir")
    k = Path(where_) / name
    if k.exists():
        stop(f"'{k}' is there already.")
    shutil.copytree(STYLES / "template", k)
    for f in [q for q in k.rglob("*") if q.is_file()]:
        f.write_text(f.read_text(encoding="utf-8").replace("STYLE-NAME", name), encoding="utf-8")
    for d in ("stills", "clips"):
        (k / "bench" / d).mkdir(parents=True, exist_ok=True)
    (k / ".gitignore").write_text("bench/\n__pycache__/\n", encoding="utf-8")
    print(f"{k} is ready. It is a scaffold: it knows how a style is measured, and nothing yet about yours.")
    return where(k)


def where(kit):
    """The way of styles/README.md, step by step, read from what lies in the folder."""
    k, P = folder(kit), load(kit)
    M, S = by_id(P), votes.stills(k)
    F = k / "bench" / "picks.json"
    kept = votes.kept(k) if F.is_file() else []
    text = (k / "STYLE.md").read_text(encoding="utf-8") if (k / "STYLE.md").is_file() else ""
    J = lambda n: json.loads((k / n).read_text(encoding="utf-8")) if (k / n).is_file() else {}
    refs, H, O = J("references.json"), J("heads.json"), J("outlines.json")
    works = [w for w in refs.get("works", []) if w.get("title") and "<" not in w["title"]]
    clip = {p.parent.name for p in (k / "bench" / "clips").rglob("*") if p.suffix.lower() in MOVIES}
    rounds = [d for d in (k / "bench" / "rounds").glob("*") if list(d.glob("*/key.json"))]
    kits = [p for p in (k / "kit").rglob("*.py")]
    ranged = lambda *I: all(M.get(i, {}).get("mid") is not None for i in I)
    refusing = [m["id"] for m in P["measures"] if m["rule"] == "refuse" and m.get("mid") is not None]
    say = lambda s: re.findall(r"<[A-Z][^>\n]*>", s)
    steps = [("Say which style, in the client's words", bool(P.get("called")) and not say(P.get("called", "")) and len(works) >= 3, f"'called' in profile.json, and three works or more in references.json (now {len(works)})"),
             ("Collect stills: a general shelf and a project shelf", len(S) >= 100 or len(kept) >= 30, f"100 stills in bench/stills/KIND/WORK__name.jpg (now {len(S)}); then votes.py page"),
             ("The client picks", len(kept) >= 30, f"30 kept stills (now {len(kept)}); votes.py read KIT picks.json"),
             ("Lock ONE sub-style", bool(P.get("locked")), "'locked' in profile.json: which hand, in one sentence, and 'Hard rules' in STYLE.md"),
             ("Take the human process apart", "## How people draw it" in text and not say(text.split("## How people draw it")[-1].split("\n## ")[0]), "'How people draw it' in STYLE.md, from many step by step lessons, with their addresses"),
             ("Measure line, print and colour", ranged("line.width", "print.edge", "colour.mid"), "stylekit.py measure KIT"),
             ("Measure the heads", H.get("_", {}).get("heads", 0) >= 12 and H["_"].get("read_twice", 0) >= 3, "12 heads, 3 of them read twice; heads.py grid, store, ranges"),
             ("Measure necks and arms", bool(set(O) - {"_"}), "outlines.py ranges KIT, from bench/outlines.json. Hands: handforms.py ranges KIT, from bench/hands.json"),
             ("Measure the time, in ORDINARY scenes", ranged("film.body", "film.nothing", "shot.body"), f"clips of three works and 100 seconds in bench/clips/WORK/ (now {len(clip)} works); stylekit.py measure KIT"),
             ("Measure the mouths", ranged("mouth.shut", "mouth.changes"), "mouth.py on ten talking shots; mouth.shut and mouth.changes in profile.json"),
             ("Teach the drawing kit", bool(kits), "your drawing code in kit/, one construction for all heads, one law for the line"),
             ("Blind rounds: strangers rank yours among real frames", len(rounds) >= 2, f"blind.py place, one change, blind.py ab (rounds so far: {len(rounds)}); every result into decisions.md"),
             ("Close the gate", bool(refusing), "at least one measure with rule 'refuse' and a limit; then stylekit.py film in front of every export"),
             ("Make it a skill of your own", bool(front(k)) and not say(front(k).read_text(encoding="utf-8")), "fill skill/SKILL.md and put the folder into your own plugin")]
    first = next((i for i, s in enumerate(steps) if not s[1]), None)
    for i, (word, ok, need) in enumerate(steps):
        print(f"{'done' if ok else 'NEXT' if i == first else ' -  '} {i + 1:2d}  {word}" + ("" if ok else f": {need}"))
    print("OK: the kit has everything the way asks for. Whether it convinces, strangers say (step 12)." if first is None else f"What to do, and why in this order: {STYLES / 'README.md'}, step {first + 1}")
    return 0


def check(kit):
    k, P = folder(kit), load(kit)
    bad, open_ = [], []
    for f in sorted(q for q in k.rglob("*") if q.is_file()):
        rel = f.relative_to(k)
        if rel.parts[0] == "bench" or "__pycache__" in rel.parts:
            continue
        if f.suffix.lower() in FOREIGN:
            bad.append(f"{rel}: pictures, clips and sounds stay in bench/. A kit is handed on as numbers, words and code")
            continue
        t = f.read_text(encoding="utf-8", errors="ignore")
        if re.search(r"/Users/\w|/home/\w|[A-Z]:\\\w", t):
            bad.append(f"{rel}: a path of one computer")
        if re.search(r"[\w.+-]+@(?!users\.noreply)[\w-]+\.[a-z]{2,}", t):
            bad.append(f"{rel}: an e-mail address")
        if len(re.findall(r"data:(?:image|video|audio)/", t)):
            bad.append(f"{rel}: a picture, clip or sound written into the text")
        if left := re.findall(r"<[A-Z][^>\n]{3,}>", t) if f.suffix in (".md", ".json") else []:
            open_.append(f"{rel}: {len(left)} places are still to be filled in, the first: {left[0][:70]}")
    if (k / "bench").exists() and "bench/" not in ((k / ".gitignore").read_text(encoding="utf-8") if (k / ".gitignore").is_file() else ""):
        bad.append(".gitignore does not keep bench/ out: what lies there belongs to others")
    for m in P["measures"]:
        w = m.get("id", "?")
        if m.get("rule") not in RULES:
            bad.append(f"{w}: rule must be one of {', '.join(RULES)}")
        if m.get("limit") and not m.get("limit_why"):
            bad.append(f"{w}: a limit without a reason (limit_why)")
        if m.get("limit") and None not in m["limit"] and m["limit"][0] > m["limit"][1]:
            bad.append(f"{w}: the limit is upside down")
        if m.get("mid") is None:
            if not m.get("limit"):                             # a limit alone is a law: somebody has set it, nobody has measured it
                open_.append(f"{w}: not measured yet")
            continue
        for key in ("n", "of", "tool"):
            if not m.get(key):
                bad.append(f"{w}: a number without '{key}': nobody can say where it comes from")
        if None not in (m.get("low"), m.get("high")) and not m["low"] <= m["mid"] <= m["high"]:
            bad.append(f"{w}: the middle lies outside of low and high")
    if not any(m.get("rule") == "refuse" and m.get("mid") is not None for m in P["measures"]):
        open_.append("no measure refuses anything yet: a profile that only knows is not a guardrail")
    print("\n".join(["WRONG " + b for b in bad] + ["open  " + b for b in open_]) or "nothing wrong, nothing open")
    print(("LOOK: " if bad else "OK: ") + f"{len(P['measures'])} measures, {sum(m.get('mid') is not None for m in P['measures'])} with numbers, {len(bad)} wrong, {len(open_)} open")
    return 1 if bad else 0


def pack(kit, plugin):
    """The kit without its workbench as PLUGIN/skills/NAME, with its SKILL.md on top."""
    k, P, L = folder(kit), load(kit), Path(plugin)
    if check(kit):
        stop("what is WRONG above has to go first: a plugin is handed on.")
    at = L / "skills" / P["name"]
    if at.exists():
        stop(f"'{at}' is there already. Move it away first; I do not overwrite a kit.")
    text = front(k).read_text(encoding="utf-8") if front(k) else stop(f"'{k}' has no skill/SKILL.md: that page tells an agent when to use the kit.")
    shutil.copytree(k, at, ignore=shutil.ignore_patterns("bench", "skill", "__pycache__", ".DS_Store"))
    (at / "SKILL.md").write_text(text, encoding="utf-8")
    m, name = L / ".claude-plugin", re.sub(r"[^a-z0-9]+", "-", L.resolve().name.lower()).strip("-") or "my-styles"
    if not (m / "plugin.json").is_file():
        m.mkdir(exist_ok=True)
        (m / "plugin.json").write_text(json.dumps(dict(name=name, version="0.1.0", description="My own styles of animation, measured, for the cel-animation skill of BOA Animation"), indent=2) + "\n", encoding="utf-8")
        (m / "marketplace.json").write_text(json.dumps(dict(name=name, owner=dict(name=name), plugins=[dict(name=name, source="./", description="My own styles of animation")]), indent=2) + "\n", encoding="utf-8")
        print(f"new plugin: {L}")
    print(f"packed: {at}\nTry it in one session: claude --plugin-dir {L}\nKeep it: claude plugin marketplace add {L} && claude plugin install {name}@{name}")
    return 0


def main(argv):
    if not argv or argv[0] not in ("new", "where", "measure", "show", "compare", "still", "film", "moments", "check", "pack"):
        print(__doc__)
        return 2
    what, out, a, meant = argv[0], None, list(argv[1:]), {}
    while "--meant" in a:
        i = a.index("--meant")
        if len(a) < i + 3 or len(a[i + 2].split()) < 4:
            stop('--meant wants the number and the reason, in at least four words: --meant film.body "the ball scene is one long dance"')
        meant[a[i + 1]] = a[i + 2]
        del a[i:i + 3]
    if "--json" in a:
        i = a.index("--json")
        out = a[i + 1]
        del a[i:i + 2]
    need = dict(new=1, where=1, measure=1, show=1, compare=2, still=2, film=2, moments=2, check=1, pack=2)[what]
    if len(a) < need:
        stop(f"'{what}' needs {need} more word{'s' * (need > 1)}. stylekit.py without a word shows how.")
    if what == "show":
        table(load(a[0]))
        if len(a) > 1:
            picture([a[0]], a[1])
        return 0
    if what == "film":
        return film(a[0], a[1], *(int(v) for v in a[2:4]), out=out, meant=meant)
    if what == "still":
        return still(a[0], a[1:])
    return dict(new=new, where=where, measure=measure, compare=compare, moments=moments, check=check, pack=pack)[what](*a)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
