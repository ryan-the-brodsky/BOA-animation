#!/usr/bin/env python3
"""The gates that measure the printed film (gates/printed.py) on a small movie with one planted fault in each shot, and those that ask the film machine (gates/asked.py) on a changed copy of the example film.
Is every fault found in its own shot, and is nothing said about the healthy ones? About two minutes, costs nothing.    selftest_late.py [asked | printed | strips]"""
if __name__ == "__main__":
    import right_python; right_python.go()
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "gates")]
import filmcheck
import line
import material
from night import checks, film as machine

EXAMPLE = HERE.parent / "assets" / "example-film"
W, H = 640, 360
bad = 0


def ok(what, yes, more=""):
    global bad
    bad += not yes
    print(f"{'  good' if yes else '  BAD '}  {what}" + (f"   {str(more)[:700]}" if not yes else ""), flush=True)


# -------------------------------------------------------------------- a movie with planted faults
def blob(im, t, x, y, r=34, colour=(70, 90, 190)):
    """Something soft that bends: every phase t is another drawing."""
    a = np.linspace(0, 2 * np.pi, 60, endpoint=False)
    k = r * (1 + .22 * np.sin(3 * a + t) + .16 * np.sin(2 * a - 1.7 * t))
    p = np.stack([x + k * np.cos(a), y + 1.3 * k * np.sin(a)], 1).astype(np.int32)
    cv2.fillPoly(im, [p], colour, cv2.LINE_AA)
    cv2.polylines(im, [p], True, (20, 20, 30), 2, cv2.LINE_AA)
    cv2.circle(im, (int(x + 8 * np.sin(t)), int(y - 10)), 5, (240, 240, 240), -1, cv2.LINE_AA)
    return im


def acts(ground, n, on=1, still_from=10 ** 6, x=200, step=.2):
    """n pictures: somebody moves on every on-th picture, rests for half a second now and then, and stops for good at still_from"""
    out, t = [], 0.
    for f in range(n):
        if f % on == 0 and f < still_from and f % 60 < 48:
            t += step * on
        out.append(blob(ground.copy(), t, x + 60 * np.sin(t / 3), 200 + 14 * np.sin(t)))
    return out


def movie(home):
    src = filmcheck.Source(EXAMPLE / "out" / "the-last-stop_1920.mp4")
    G = src.grab([5, 200, 330, 470], W)
    a, b, c = G[5], G[200], G[330]
    near = lambda im, k: cv2.warpAffine(im, np.float32([[k, 0, -(k - 1) * W / 2 + 12], [0, k, -(k - 1) * H / 2]]), (W, H), flags=cv2.INTER_AREA)
    shots = {"good": acts(a, 72), "good too": acts(b, 72, x=420), "same picture": acts(near(b, 1.12), 72, x=430), "stands": acts(c, 130, still_from=30), "few drawings": acts(a, 96, on=6, x=460), "good three": acts(b, 60, on=2, x=150)}
    shots["too much"] = [blob(blob(blob(blob(c.copy(), .2 * f, 110, 100), .2 * f + 1, 300, 250), .2 * f + 2, 520, 110), .2 * f + 4, 520, 280) for f in range(300)]
    piece, slide = a[120:300, 40:140].copy(), []
    piece[:, :3] = piece[:, -3:] = 20
    for f in range(72):
        im = b.copy()
        x = 60 + 5 * max(0, min(f, 60) - 10)
        im[150:330, x:x + 100] = piece
        slide.append(im)
    shots["slides"] = slide
    pop = acts(c, 72, x=130)
    cv2.rectangle(pop[40], (480, 60), (540, 120), (30, 30, 220), -1)
    shots["pops"] = pop
    shots["good four"] = acts(b, 60, x=300)
    stray = acts(a, 72, x=320)
    stray[33] = shots["stands"][50].copy()
    shots["a picture of another shot"] = stray
    black = acts(c, 72, x=250)
    black[30] = black[31] = np.zeros_like(a)
    shots["black"] = black
    shots["flashes"] = [np.full_like(im, 235) if f % 5 < 2 and 12 < f < 60 else im for f, im in enumerate(acts(b, 72, x=200))]
    shots["two pictures"] = [a, a]
    shots["once"] = acts(c, 48, x=500)
    shots["twice"] = [im.copy() for im in shots["once"]]
    on = acts(b, 144, x=360)
    shots["good five"], shots["goes on"] = on[:72], on[72:]    # a border in the list of shots where nothing is cut
    home.mkdir(parents=True)
    (home / "about.json").write_text('{"title": "planted", "movie": "m.mp4"}')
    rows, at = ["shot,first,stop,scene,who,says,what"], 0
    p = subprocess.Popen([filmcheck.FF, "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", "24", "-i", "-", "-c:v", "libx264", "-crf", "12", "-preset", "fast", "-pix_fmt", "yuv420p", str(home / "m.mp4")], stdin=subprocess.PIPE)
    for k, (name, P) in enumerate(shots.items(), 1):
        rows.append(f"{k:03d},{at},{at + len(P)},,,,")
        at += len(P)
        for im in P:
            p.stdin.write(im.tobytes())
    p.stdin.close()
    p.wait()
    (home / "shots.csv").write_text("\n".join(rows) + "\n")
    return {n: f"{k:03d}" for k, n in enumerate(shots, 1)}


def printed(work):
    print("The printed film, any film")
    home = work / "movie"
    N = movie(home)
    M = material.Material(home)
    S, G = line.table()
    G = {n: g for n, g in line.wanted(M, G, line.words([])[0]).items() if g["kind"] == "program" and "gates/printed.py" in g.get("run", "")}
    ok("a foreign film has nine of these gates", len(G) == 9, list(G))
    broken = line.programs(M, G, [])
    ok("all of them run", not broken, broken)
    R = {n: line.results(M, n) for n in G}
    for gate, name, least in (("stands", "stands", 2), ("drawings", "few drawings", 2), ("toomuch", "too much", 2), ("slide", "slides", 1), ("glimpse", "pops", 1), ("stray", "a picture of another shot", 2), ("stray", "black", 2), ("stray", "two pictures", 2), ("stray", "twice", 2), ("lights", "flashes", 3)):
        r = R[gate].get(N[name], {})
        ok(f"planted: {name}. The gate {gate} names it, with a picture", r.get("weight", 0) >= least and r["say"] and Path(r["picture"]).exists(), r)
    k = f"{N['good too']}-{N['same picture']}"
    ok("planted: a cut to nearly the same picture", R["samecut"][k]["weight"] >= 1 and "larger by" in R["samecut"][k]["say"], R["samecut"][k])
    k = f"{N['good five']}-{N['goes on']}"
    ok("a border of the list where the picture goes on is no cut to nearly the same picture", not R["samecut"].get(k, {}).get("weight"), R["samecut"].get(k))
    ok("the sentence says when: minute, second, picture", "0:15+04" in R["stray"][N["pops"]]["say"] or "(0:" in R["stands"][N["stands"]]["say"])
    own = {"stands": {"stands"}, "drawings": {"few drawings", "slides", "stands"}, "toomuch": {"too much"}, "slide": {"slides"}, "glimpse": {"pops"}, "stray": {"a picture of another shot", "black", "two pictures", "twice"}, "lights": {"flashes"}}
    for gate, may in own.items():
        wrong = {n: R[gate][k]["say"] for n, k in N.items() if n not in may and R[gate][k]["weight"] > 1}
        ok(f"{gate}: no fault in a healthy shot", not wrong, wrong)
    healthy = [(g, n) for n, k in N.items() if n.startswith("good") for g in own if R[g][k]["weight"]]
    ok("the healthy shots: not even a look", not healthy, [(g, n, R[g][N[n]]["say"][:160]) for g, n in healthy])
    stamp = {f: f.stat().st_mtime_ns for f in (M.out / "measured").rglob("*.json")}
    line.programs(material.Material(home), G, [])
    ok("the second time nothing is measured again", stamp == {f: f.stat().st_mtime_ns for f in (M.out / "measured").rglob("*.json")})
    ok("in one file for one movie, however many gates ask", len([f for f in stamp if f.name == "stats.json"]) == 1)


def strips(work):
    """A film joined from strips by copying: one strip is another one."""
    import measured
    print("One new strip in an old film")
    home = work / "movie-2"
    movie(home)
    d = work / "strips"
    d.mkdir()
    for k, at in enumerate((0, 72, 274, 370)):
        subprocess.run([filmcheck.FF, "-nostdin", "-y", "-v", "error", "-ss", f"{at / 24:.4f}", "-i", str(home / "m.mp4"), "-frames:v", "48", "-c:v", "libx264", "-bf", "0", "-crf", "16", "-preset", "fast", str(d / f"p{k}.mp4")], check=True)
    (d / "about.json").write_text('{"title": "strips", "movie": "m.mp4"}')
    (d / "shots.csv").write_text("shot,first,stop,scene,who,says,what\n" + "".join(f"{s},{a},{a + 48},,,,\n" for s, a in (("a", 0), ("b", 48), ("c", 96))))

    def join(*parts):
        (d / "list").write_text("".join(f"file p{k}.mp4\n" for k in parts))
        subprocess.run([filmcheck.FF, "-nostdin", "-y", "-v", "error", "-f", "concat", "-i", str(d / "list"), "-c", "copy", str(d / "m.mp4")], check=True)
        K = measured.kept(material.Material(d))
        return K.measure()["files"], K.M.small()
    (one, before), (two, after) = join(0, 1, 2), join(0, 3, 2)
    ok("a new strip in the middle: this shot is measured anew, the two others are not", [one[s] == two[s] for s in "abc"] == [True, False, True], (one, two))
    ok("and the small pictures are those of the new film", len(after) == 144 and (before[:48] == after[:48]).all() and not (before[48:96] == after[48:96]).all())
    # what the new print has lost against the one before it: the same three strips, and the one in the middle goes on, stands still, or jumps
    import against
    ground = np.full((H, W, 3), (150, 170, 180), np.uint8)
    goes = acts(ground, 48)
    for k, P in {4: goes, 5: goes[:6] + [goes[5]] * 42, 6: goes[:24] + [np.roll(q, 90, 1) for q in goes[24:]], 7: [np.roll(q, 3, 1) for q in goes]}.items():
        p = subprocess.Popen([filmcheck.FF, "-nostdin", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", "24", "-i", "-", "-c:v", "libx264", "-bf", "0", "-crf", "16", "-preset", "fast", "-pix_fmt", "yuv420p", str(d / f"p{k}.mp4")], stdin=subprocess.PIPE)
        p.communicate(b"".join(q.tobytes() for q in P))

    def after_print(*parts):
        join(*parts)
        M = material.Material(d)
        return against.lost(M, M.pieces("shot"))
    after_print(0, 4, 2)
    still = after_print(0, 5, 2)
    shown = [Path(r["picture"]).exists() for r in still.values()]      # the picture of the next print takes its place
    back, jumps, near = after_print(0, 4, 2), after_print(0, 6, 2), after_print(0, 7, 2)
    ok("against the last print: what moved and stands still now is named, in this shot only, with a picture", list(still) == ["b"] and "nothing much moves" in still["b"]["say"] and shown == [True], still)
    ok("what moves again is no fault", not back, back)
    ok("a jump that was not there is named, with its picture", list(jumps) == ["b"] and "jumps at picture 24" in jumps["b"]["say"], jumps)
    ok("the same movement a little to the side: nothing", not near, near)
    ok("of a film of which there is only the file it is a question, not a fault", all(r["weight"] == 1 and "Was that wanted?" in r["say"] for r in (still["b"], jumps["b"])), (still, jumps))
    K = measured.kept(material.Material(d))
    f = K.d / "shots.json"
    I = json.loads(f.read_text())
    f.write_text(json.dumps({**I, "prints": {s: next(p.print for p in K.M.pieces("shot") if p.key == s) for s in "abc"}}))
    join(0, 5, 2)
    M = material.Material(d)
    P = [type(p)(p.key, p.shots, I["files"] and json.loads(f.read_text())["prints"][p.key], p.seconds, p.about) for p in M.pieces("shot")]
    R = against.lost(M, P)
    ok("nobody has touched this shot, and it stands still: a fault, and the sentence says where to look", R["b"]["weight"] == 2 and "shared part" in R["b"]["say"], R)


# -------------------------------------------------------------------- the example film, changed
def asked(work):
    import asked as gate
    print("The film machine's own questions")
    home = work / "film"
    shutil.copytree(EXAMPLE, home)
    table = json.loads((home / "film.json").read_text())

    def look(what, change=lambda T: None):
        T = json.loads(json.dumps(table))
        change({s["shot"]: s for s in T["shots"]})
        (home / "film.json").write_text(json.dumps(T))
        M = material.Material(home)
        return what(M, M.pieces("cut" if what is gate.cuts else "shot"))
    R = look(gate.shots)
    ok("the example film: no fault in a shot", not [r for r in R.values() if r["weight"] > 1], R)
    C = look(gate.cuts)
    ok("the example film: no fault at a cut", not C, C)

    def closer(S):
        x, y, w = S["102"]["camera"]
        S["102"]["camera"] = [x, y, round(w * .6)]
    R = look(gate.shots, closer)
    ok("planted: the camera is much closer than the form says", R.get("102", {}).get("weight") == 2 and "planned was" in R["102"]["say"], R.get("102"))
    ok("and no other shot is named for it", not [k for k, r in R.items() if k != "102" and r["weight"] > 1], R)
    f = home / "boards" / "1-stop.json"
    whole = f.read_text()
    b = json.loads(whole)
    b["states"]["start"]["ben"]["posture"] = "sits"
    f.write_text(json.dumps(b))
    R = look(gate.shots)
    f.write_text(whole)
    ok("planted: the storyboard says he sits, the drawing stands", "says that ben sits" in R.get("102", {}).get("say", "") and R["102"]["weight"] == 2, R.get("102"))
    C = look(gate.cuts, lambda S: S["104"].update(people=[p for p in S["104"]["people"] if p["who"] != "ben"], says=[]))
    ok("planted: somebody is missing when the wide picture comes back after two other places", "ben was there" in C.get("103-104", {}).get("say", ""), C)

    F = lambda change: (lambda T: (change({s["shot"]: s for s in T["shots"]}), machine.Film(home, T))[1])(json.loads(json.dumps(table)))

    class Spots:                                               # three pictures of one scene: a place, another one, the first again
        def __init__(self, **k): self.__dict__.update(k)
    f = F(lambda S: None)
    places = {}
    s = f.shot("101").layout(checks.SMALL)
    first, known, _ = checks.between(f, None, s, {}, places)
    known = {**known, "cup": ("thing", (s.camera.x, s.camera.y), 1.)}
    checks.remember(places, first, known)
    other, spots, _ = checks.between(f, first, f.shot("102").layout(checks.SMALL), known, places)
    checks.remember(places, other, spots)
    _, _, said = checks.between(f, other, f.shot("104").layout(checks.SMALL), spots, places)
    cup = [q for q in said if "cup" in q.text]
    ok("planted: a cup stood in the first picture, and is gone in the third. A thing doesn't walk away: a fault", len(cup) == 1 and cup[0].kind == "gone" and cup[0].sure, [q.text for q in said])

    # what let a whole shot through
    def long(S, lives):
        S["101"].update(frames=420, says=[], sounds=[{"sound": "bell", "at": k} for k in range(40, 420, 48)])
        for p in S["101"]["people"]:
            p.pop("changes", None)
            if p["who"] in lives:
                p["lives"] = True
    for lives, found in ((), True), (("ben",), True), (("ann", "ben"), False):
        g = F(lambda S: long(S, lives))
        s = g.shot("101").layout(checks.SMALL)
        q = checks.only_faces(s)
        ok(f"{'both live' if len(lives) > 1 else 'one of two lives' if lives else 'nobody lives'}: the still body {'is found' if found else 'is no question'}", bool(q) == found, q)
    e = checks.events(F(lambda S: long(S, ())).shot("101"))
    ok("eight bells are nothing new in the picture", max(b - a for a, b in zip(e, e[1:])) > 200, e)

    steps, checks.body_steps = checks.body_steps, lambda s, p: list(range(2, s.n, 5)) if p.who == "ben" else []
    R = look(gate.fidget, lambda S: S["101"].update(says=[{"who": "ann", "says": "Was that the last bus of the evening, or is there another one?", "at": 30}]))
    checks.body_steps = steps
    ok("planted: a listener who never stops moving", "ben" in R.get("101", {}).get("say", "") and R["101"]["weight"] == 1, R)
    ok("in the example film nobody fidgets", not look(gate.fidget))

    # a yes against a measured fault
    G = work / "drawings"
    (G / "people").mkdir(parents=True)
    cv2.imwrite(str(G / "people" / "flat.png"), np.full((400, 200, 4), 200, np.uint8))
    (G / "people" / "flat.json").write_text('{"head": {"crown": [100, 20], "chin": [100, 90]}}')
    night = lambda *a: subprocess.run([sys.executable, "-B", str(HERE / "night" / "night.py"), *map(str, a)], capture_output=True, text=True)
    r = night("yes", G, "flat")
    ok("a yes to a drawing with a measured fault is not written", r.returncode == 1 and "no yes was written" in r.stdout and not (G / "approved.json").exists(), r.stdout + r.stderr)
    r = night("yes", G, "flat", "only seen far away from behind")
    ok("with a reason it is, and the reason stands there", r.returncode == 0 and "far away" in (G / "approved.json").read_text(), r.stdout + r.stderr)


work = Path(tempfile.mkdtemp(prefix="late-"))
for part in (asked, printed, strips):
    if len(sys.argv) < 2 or part.__name__ in sys.argv[1:]:
        part(work)
print("ALL GOOD" if not bad else f"{bad} BAD   {work}")
if not bad:
    shutil.rmtree(work)
sys.exit(bool(bad))
