#!/usr/bin/env python3
"""Do the two measuring programs see what they should? Makes four tiny films with known cuts, movements and faults and has them read. About ten seconds.
    python selftest_measure.py"""
if __name__ == "__main__":
    import right_python; right_python.go()
import csv, json, os, subprocess, sys, tempfile
from pathlib import Path
import cv2
import numpy as np

HERE, FF = Path(__file__).resolve().parent, os.environ.get("FFMPEG", "ffmpeg")
bad = []


def ok(what, true, seen=""):
    print(("ok    " if true else "WRONG ") + what + ("" if true else f"   seen: {seen}"))
    if not true: bad.append(what)


def film(path, pictures):
    h, w = pictures[0].shape[:2]
    p = subprocess.Popen([FF, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", "24", "-i", "-", "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", str(path)], stdin=subprocess.PIPE)
    for x in pictures: p.stdin.write(x.tobytes())
    p.stdin.close(); p.wait()


def room(seed, w=640, h=360, light=205):
    """A painted ground with a few hard edges: enough for the eye of the programs to hold on to."""
    g = np.random.default_rng(seed); x = np.full((h, w, 3), light, np.uint8)
    for _ in range(26):
        a, b = g.integers(0, (w - 60, h - 40)); c = tuple(int(v) for v in g.integers(70, 235, 3)); cv2.rectangle(x, (int(a), int(b)), (int(a + g.integers(30, 190)), int(b + g.integers(20, 120))), c, -1)
        cv2.rectangle(x, (int(a), int(b)), (int(a + 50), int(b + 34)), (40, 34, 30), 2)
    return x


def run(name, *words):
    r = subprocess.run([sys.executable, "-B", str(HERE / name), *map(str, words)], capture_output=True, text=True); return r.returncode, r.stdout + r.stderr


with tempfile.TemporaryDirectory() as box:
    box = Path(box); one = []
    a, b, wide = room(1), room(2, light=120), room(3, w=900, light=165)
    for i in range(48):                                        # 2 seconds: somebody crosses on twos, 12 drawings, then rests
        x = a.copy(); k = min(i // 2, 12); cv2.circle(x, (90 + 34 * k, 210), 46, (30, 40, 190), -1); cv2.circle(x, (90 + 34 * k, 210), 46, (20, 20, 20), 3); one.append(x)
    one += [b] * 60                                            # 2.5 seconds: nothing moves
    one += [wide[:, 3 * i:3 * i + 640] for i in range(36)]     # 1.5 seconds: the camera goes along
    film(box / "one.mp4", one); code, said = run("filmstats.py", box / "one.mp4", "--name", "one", "--out", box); got = json.loads((box / "one.json").read_text()) if (box / "one.json").exists() else {}
    warm = {h: run("filmstats.py", box / "one.mp4", "--name", "one-" + h, "--out", box, "--heat", h)[1] for h in ("quiet", "wild")}
    ok("the heat of the scene judges how long nothing moves", "LOOK for a scene that is wild" in warm["wild"] and "OK for a scene that is quiet" in warm["quiet"] and "at most 70" in warm["quiet"], warm["quiet"][-300:])
    import movement; late = dict(pushes=[], peak=5, rest=5)
    ok("after a movement a quiet scene may wait longer than a wild one", not movement.verdict(late, "quiet")[1] and movement.verdict(late, "wild")[1] and movement.verdict(late)[1] and run("movement.py", box / "one.mp4", 0, 40, "heat=hot")[0] == 2)
    rows = (box / "one.shots.csv").read_text().splitlines() if (box / "one.shots.csv").exists() else []; head = rows[0].split(",") if rows else []
    ok("two cuts, three shots", len(rows) == 4, said[-300:])
    S = list(csv.DictReader(rows)); long = next((k for k in head if k in ("seconds", "length_s", "s", "length")), None)
    ok("their lengths: 2, 2.5 and 1.5 seconds", long and [round(float(q[long]), 1) for q in S] == [2.0, 2.5, 1.5], (head, S[:1]))
    q = got.get("shots", [{}] * 3); ok("twelve drawings on twos in the first shot, then a rest", q[0].get("new_drawn") in (12, 13, 14) and got["holds"]["2"] >= 20 and max(q[0]["rests"] or [0]) >= 18, q[0])
    ok("nothing moves in the second", q[1].get("still") == 60 and not q[1]["moves"], q[1]); ok("the camera of the third is a pan, and not a movement", [m["kind"] for m in q[2].get("moves", [])] == ["pan"], q[2])

    edge = []; band = np.repeat(np.random.default_rng(4).integers(40, 90, (1, 92, 1)), 7, 1).astype(np.uint8)[:, :640]      # three rows at the upper edge that go light and dark over the whole width
    for i in range(30): x = np.full((360, 640, 3), 205, np.uint8); cv2.rectangle(x, (200, 150), (330, 300), (120, 90, 60), -1); x[:3] = band + (130 if (i // 3) % 2 else 0); edge.append(x)
    film(box / "edge.mp4", edge); code, said = run("filmstats.py", box / "edge.mp4", "--name", "edge", "--out", box); ok("something flat that changes along the whole edge of the picture does not end the program", code == 0 and (box / "edge.json").exists(), (code, said[-200:]))

    y, X = np.mgrid[0:270, 0:480]; lines = room(5, 480, 270, 190); grain = lambda s: cv2.GaussianBlur(np.random.default_rng(s).normal(0, 1, (270, 480)).astype(np.float32), (0, 0), 6)
    lay = lambda x, d: np.clip(x.astype(np.float32) + (d[..., None] if d.ndim == 2 else d), 0, 255).astype(np.uint8)
    lamp = ((X > 280) & (y < 150)).astype(np.float32)
    film(box / "lamp.mp4", [lay(lines, lamp * 6 * np.sin(i / 12 * 2 * np.pi)) for i in range(72)])
    code, said = run("strobe.py", box / "lamp.mp4"); ok("light that pumps is found", code == 1 and " 0 places where light" not in said, said)
    G = [grain(s) for s in range(12)]; G = [g / g.std() * 5 for g in G]
    film(box / "paper.mp4", [lay(lines, G[i // 4 % 12] * (X < 260)) for i in range(72)])
    code, said = run("strobe.py", box / "paper.mp4", f"sheet={box / 'paper.jpg'}"); ok("paper that jumps is found, with a picture of it", code == 1 and " 0 places where the paper" not in said and (box / "paper.jpg").exists(), said)
    calm = []
    for i in range(72): x = lay(lines, G[0]); cv2.circle(x, (60 + 5 * (i // 2), 180), 30, (30, 40, 190), -1); calm.append(x)
    film(box / "calm.mp4", calm); code, said = run("strobe.py", box / "calm.mp4"); ok("a calm film with a moving ball is left alone", code == 0, said)
    lit = lambda on, share: (lambda x: (x.__setitem__((slice(None), slice(0, int(640 * share))), 235 if on else 25), x)[1])(np.full((360, 640, 3), 25, np.uint8))
    film(box / "strobe.mp4", [lit(i % 4 < 2, 1.) for i in range(72)]); film(box / "small.mp4", [lit(i % 4 < 2, .2) for i in range(72)]); film(box / "slow.mp4", [lit(i % 12 < 6, 1.) for i in range(72)])
    code, said = run("flashtest.py", box / "strobe.mp4"); ok("six flashes a second are too much", code == 1 and "TOO MUCH" in said and "6 flashes" in said, said)
    code, said = run("flashtest.py", box / "small.mp4", box / "slow.mp4", box / "calm.mp4"); ok("a fifth of the picture, two a second, a calm film: all fine", code == 0 and "TOO MUCH" not in said, said)
    bars = lambda i: np.repeat(np.where((np.arange(640) + 10 * i) // 20 % 2, 200, 40).astype(np.uint8)[None, :, None], 360, 0).repeat(3, 2)
    half = lambda on: (lambda x: (x.__setitem__((slice(None), slice(0, 320)), 235 if on else 25), x)[1])(np.full((360, 640, 3), 25 if on else 235, np.uint8))
    film(box / "bars.mp4", [bars(i) for i in range(72)]); film(box / "halves.mp4", [half(i % 4 < 2) for i in range(72)])
    code, said = run("flashtest.py", box / "bars.mp4"); ok("a camera that glides past window bars is no flash", code == 0, said)
    code, said = run("flashtest.py", box / "halves.mp4"); ok("left and right that flash in turn are too much", code == 1 and "6 flashes" in said, said)
    from material import Material
    (box / "about.json").write_text(json.dumps({"title": "four to three", "movie": "square.mp4"})); film(box / "square.mp4", [cv2.resize(x, (640, 480)) for x in one])
    m = Material(box); ask = [(m.shots()[0]["shot"], f) for f in (0, 9, 30)]; first, again = m.pictures(ask, 428), m.pictures(ask, 428)
    ok("a shot that is read as a whole gives the same pictures as single ones, in the same size", all(first[k].shape == again[k].shape and (first[k] == again[k]).all() for k in ask), [(first[k].shape, again[k].shape) for k in ask])
print(f"{len(bad)} wrong" if bad else "all right"); raise SystemExit(bool(bad))
