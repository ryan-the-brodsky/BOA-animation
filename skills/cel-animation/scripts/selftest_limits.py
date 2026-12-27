#!/usr/bin/env python3
"""Do the gates "stands" and "drawings" take their limits from the style of the film (gates/printed.py, style)? Four little films: one that holds its poses, one that stands dead, one that never rests, one with a single dead shot among good ones, each asked
as a film without a style, in a style that holds its poses, and in one that moves fully. About a minute, costs nothing."""
if __name__ == "__main__":
    import right_python; right_python.go()
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "gates")]
import cv2
import numpy as np

import filmcheck
import heat
import line
import printed
from material import Material

W, H, SHOTS, LONG = 640, 360, 6, 96                            # LONG: pictures of a shot
bad = 0


def ok(what, yes, more=""):
    global bad
    bad += not yes
    print(f"{'  good' if yes else '  BAD '}  {what}" + (f"   {str(more)[:700]}" if not yes else ""), flush=True)


def room(seed):
    g = np.random.default_rng(seed)
    x = np.full((H, W, 3), int(g.integers(150, 225)), np.uint8)
    for _ in range(26):
        a, b = g.integers(0, (W - 60, H - 40))
        cv2.rectangle(x, (int(a), int(b)), (int(a + g.integers(30, 190)), int(b + g.integers(20, 120))), tuple(int(v) for v in g.integers(70, 235, 3)), -1)
        cv2.rectangle(x, (int(a), int(b)), (int(a + 50), int(b + 34)), (40, 34, 30), 2)
    return x


def somebody(ground, t):
    """A figure of a third of the height. Every t is another drawing of it."""
    im, x = ground.copy(), int(300 + 70 * np.sin(t / 2))
    a = np.linspace(0, 2 * np.pi, 60, endpoint=False)
    k = 48 * (1 + .22 * np.sin(3 * a + t) + .16 * np.sin(2 * a - 1.7 * t))
    p = np.stack([x + k * np.cos(a), 200 + 1.4 * k * np.sin(a)], 1).astype(np.int32)
    cv2.fillPoly(im, [p], (70, 90, 190), cv2.LINE_AA)
    cv2.polylines(im, [p], True, (20, 20, 30), 3, cv2.LINE_AA)
    return im


def shot(k, new, long=LONG):
    """new(f): is picture f a new drawing?"""
    g, t, out = room(k), .7 * k, []
    for f in range(long):
        t += .55 * bool(f and new(f))
        out.append(somebody(g, t))
    return out


HOLDS = lambda f: f % 24 < 12 and f % 3 == 0                    # four drawings in twelve pictures, then twelve of rest
DEAD = lambda f: f == 30
ALWAYS = lambda f: True
FILMS = {"holds": [(HOLDS, LONG)] * SHOTS, "dead": [(DEAD, LONG)] * SHOTS, "never rests": [(ALWAYS, LONG)] * SHOTS, "one dead shot": [(HOLDS, LONG)] * 3 + [(DEAD, 2 * LONG)] + [(HOLDS, LONG)] * 4 + [(ALWAYS, LONG)] * 2}
measure = lambda id, a, b, c, rule="look", **more: {"id": id, "what": id, "unit": "", "low": a, "mid": b, "high": c, "n": 40, "of": "a test", "tool": "bodyshare.py", "rule": rule, **more}
STYLES = {"quiet": [measure("film.nothing", .24, .35, .6), measure("film.drawings", 1.6, 3.8, 7.5)], "lively": [measure("film.nothing", .01, .03, .11), measure("film.drawings", 10.5, 11., 11.9)],
          "strict": [measure("film.nothing", .24, .35, .9, "refuse", limit=[None, .6]), measure("film.drawings", 1.6, 3.8, 7.5, "refuse")], "unmeasured": [measure("film.nothing", None, None, None), measure("film.drawings", 1.6, 3.8, 7.5, "aim")]}


def film(home, new, fps=24):
    home.mkdir(parents=True)
    p = subprocess.Popen([filmcheck.FF, "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-crf", "12", "-preset", "fast", "-pix_fmt", "yuv420p", str(home / "m.mp4")], stdin=subprocess.PIPE)
    rows, at = ["shot,first,stop,scene"], 0
    for k, (q, long) in enumerate(new):
        rows.append(f"{k + 1},{at},{at + long},a")
        at += long
        for im in shot(k, q, long):
            p.stdin.write(im.tobytes())
    p.stdin.close()
    p.wait()
    (home / "about.json").write_text('{"title": "a test", "movie": "m.mp4"}')
    (home / "shots.csv").write_text("\n".join(rows) + "\n")
    return home


work = Path(tempfile.mkdtemp(prefix="limits-")).resolve()
try:
    for n, m in STYLES.items():
        (work / "styles" / n).mkdir(parents=True)
        (work / "styles" / n / "profile.json").write_text(json.dumps({"name": n, "measures": m}))
    at = {n: film(work / "films" / n.replace(" ", "-"), q) for n, q in FILMS.items()}

    def asked(name, style="", home=None):
        """-> {gate: {shot: (weight, what it says)}}"""
        home = home or at[name]
        (home / "about.json").write_text(json.dumps({"title": "a test", "movie": "m.mp4", **({"style": f"../../styles/{style}"} if style else {})}))
        M = Material(home)
        return {g: {k: (r.get("weight", 0), r.get("say") or r.get("open")) for k, r in getattr(printed, g)(M, M.pieces("shot")).items()} for g in ("stands", "drawings")}

    R = asked("holds")
    ok("a film that holds its poses, asked like one that moves fully: nearly every shot is a fault. That is why the style decides", sum(w > 1 for w, _ in {**R["stands"], **R["drawings"]}.values()) >= SHOTS - 2, R)
    R = asked("holds", "quiet")
    ok("the same film in a style that holds its poses: not even a look", not R["stands"] and not R["drawings"], R)
    R = asked("holds", "lively")
    ok("the same film in a style that moves fully: it stands too long, and has too few drawings", R["stands"] and R["drawings"] and all("the style lively" in t for g in R.values() for _, t in g.values()) and "hold it down" in str(R["drawings"]), R)
    R = asked("dead", "quiet")
    ok("planted: a film that stands dead is named in the quiet style too, by both gates", len(R["stands"]) >= SHOTS // 2 and R["drawings"] and "stands still for" in R["stands"]["1"][1] and "at most 60 is usual in the style quiet" in R["stands"]["1"][1], R)
    ok('the profile says "look": a question and no fault', {w for g in R.values() for w, _ in g.values()} == {1}, R)
    R = asked("dead", "strict")
    ok('it says "refuse": a fault, and its limit counts, not the widest work', {w for g in R.values() for w, _ in g.values()} == {2} and "at most 60" in R["stands"]["1"][1], R)
    R = asked("one dead shot", "quiet")
    ok("planted: one dead shot among nine good ones. The film as a whole is all right, and only this shot is named: it stands longer than fits the style", set(R["stands"]) == {"4"} and "The whole film" not in R["stands"]["4"][1] and not R["drawings"], R)
    R = asked("never rests", "quiet")
    ok("planted: a film that never rests has too many drawings for the quiet style, and nothing that stands", not R["stands"] and R["drawings"] and "push it up" in str(R["drawings"]) and "like another style" in str(R["drawings"]), R)
    R = asked("never rests")
    ok("  asked without a style it is all right", not R["drawings"] and not R["stands"], R)
    ok("a style that has not measured its time, or keeps the number for whoever draws: asked like any other film", asked("holds", "unmeasured") == asked("holds"))

    home = at["holds"]
    M = lambda: Material(home)
    G = line.table()[1]["stands"]
    prints = lambda: [p.print for p in line.pieces(M(), G)]
    asked("holds")
    none = prints()
    ok("without a style the gate is the same piece as before", none == [p.print for p in M().pieces("shot")])
    asked("holds", "quiet")
    first = prints()
    f = work / "styles" / "quiet" / "profile.json"
    f.write_text(f.read_text().replace("0.35", "0.36"))
    ok("a style that is named, or measured anew, opens the gate again", first != none and prints() != first)
    kept = (home / "out/line/measured/share.json").stat().st_mtime_ns
    asked("holds", "lively")
    ok("another style measures nothing again: the film is the same", (home / "out/line/measured/share.json").stat().st_mtime_ns == kept)
    (home / "about.json").write_text(json.dumps({"title": "a test", "movie": "m.mp4"}))
    (home.parent / "line.json").write_text(json.dumps({"about": {"style": "../styles/quiet"}}))
    ok("said once for a series, above its films", M().style_file("profile.json") and M().style_file("profile.json").resolve() == f and not printed.stands(M(), M().pieces("shot")), M().style_file("profile.json"))
    (home.parent / "line.json").unlink()
    for name in "western-1940s", "anime-elegant":
        (home / "about.json").write_text(json.dumps({"title": "a test", "movie": "m.mp4", "style": name}))
        T = [printed.style(M(), x) for x in ("film.nothing", "film.drawings")]
        ok(f"the kit {name} is found by its name, with both numbers", all(T) and all(q["least"] < q["middle"] < q["most"] for q in T), T)
    thirty = film(work / "films" / "thirty", FILMS["holds"][:2], 30)
    R = asked("", "quiet", thirty)
    ok("30 pictures a second: the numbers of the style mean 24, so nobody has passed", all(w == 0 and "24 pictures a second" in t for g in R.values() for w, t in g.values()) and len(R["stands"]) == 2, R)
    ok("the longest stop is read between the rows of heat.py", heat.stop(.55) == 4. and heat.stop(.7) == 6. and heat.stop(.95) == 6. and 1. <= heat.stop(.1) <= 1.5 and heat.stop(0) == 1.)
finally:
    shutil.rmtree(work, ignore_errors=True)
print("ALL GOOD" if not bad else f"{bad} BAD")
sys.exit(bool(bad))
