"""Does screen.py lay a real clip rightly into a drawn screen? Every film for it is made on the spot, small and short. Two to four minutes on a busy computer.

    python3 scripts/toon/selftest_screen.py                  everything
    python3 scripts/toon/selftest_screen.py corners shot     only these. The names are the functions below"""
import os
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path[0] = str(Path(__file__).resolve().parents[1])
    import right_python
    right_python.go()
sys.dont_write_bytecode = True
import json
import subprocess
import tempfile
import time

import cv2
import numpy as np

from toon import screen as S
from toon.selftest_toon import BAD, check, told

W, H, N = 640, 360, 24
K = 1920 / W                                                   # a quad is told in points of a frame 1920 wide
DARK, WALL = (34, 30, 44), (150, 132, 108)
SAID = []
RED, GREEN, BLUE, YELLOW = (200, 60, 50), (70, 170, 80), (60, 80, 190), (220, 190, 70)


def film(file, draw, n=N, w=W, h=H):
    with S.Strip(file, w, h) as s:
        for f in range(n):
            s.put(np.ascontiguousarray(draw(f)).astype("u1"))
    return str(file)


def wall(quad=None, front=None):
    """A strip: a wall, on it a dark screen, before it a red ball with a soft edge. quad(f) and front(f) in points of this small frame."""
    def draw(f):
        im = np.full((H, W, 3), WALL, "f4") + (np.arange(W) % 40 < 3)[None, :, None] * -40
        if quad is not None:
            hole = cv2.fillConvexPoly(np.zeros((H, W), "u1"), np.round(np.asarray(quad(f), float).reshape(4, 2) * 16).astype("i4"), 255, cv2.LINE_AA, 4)[..., None] / 255.
            im = im * (1 - hole) + np.array(DARK) * hole
        if front is not None:
            a = ball(front(f))[..., None]
            im = im * (1 - a) + np.array(RED) * a
        return im + .5
    return draw


def ball(q, soft=3.):
    x, y, r = q
    v, u = np.mgrid[0:H, 0:W] + .5
    return np.clip((r - np.hypot(u - x, v - y)) / soft + .5, 0, 1)


def fields(f):
    """The clip: four coloured fields, so that one sees at once whether it stands on its head."""
    im = np.zeros((H, W, 3), "u1")
    for (y, x), colour in zip(((0, 0), (0, 1), (1, 1), (1, 0)), (RED, GREEN, BLUE, YELLOW)):
        im[y * H // 2:(y + 1) * H // 2, x * W // 2:(x + 1) * W // 2] = colour
    return im


def steps(f):
    """A clip that says which of its pictures is shown: every one is a little lighter."""
    return np.full((H, W, 3), 20 + 9 * f, "u1")


def seen(file, *at):
    q = list(S.pictures(file))
    return [q[f].astype("f4") for f in at] if at else q


# -------------------------------------------------------------------- where it lies
def corners(d):
    a, b = np.array([170, 60, 470, 90, 450, 300, 150, 270.]), np.array([90, 40, 560, 70, 540, 330, 70, 310.])
    q = lambda f: a + (b - a) * f / (N - 1)
    strip, clip = film(d / "strip.mp4", wall(q)), film(d / "clip.mp4", fields)
    (d / "quad.json").write_text(json.dumps({"0": list(a * K), str(N - 1): list(b * K)}))
    S.lay(strip, clip, d / "out.mp4", str(d / "quad.json"), look="plain", grain=0)
    far, cover = 0, 1
    for f, im, old in zip((0, 11, 23), seen(d / "out.mp4", 0, 11, 23), seen(strip, 0, 11, 23)):
        p = q(f).reshape(4, 2)
        for i, colour in enumerate((RED, GREEN, BLUE, YELLOW)):
            x, y = np.round(p[i] + (p.mean(0) - p[i]) * .35).astype(int)
            far = max(far, float(np.abs(im[y - 3:y + 4, x - 3:x + 4].mean((0, 1)) - colour).max()))
        m = cv2.fillConvexPoly(np.zeros((H, W), "u1"), np.round(p * 16 - 8).astype("i4"), 1, cv2.LINE_8, 4) > 0
        new = np.abs(im - old).max(2) > 24
        cover = min(cover, (new & m).sum() / (new | m).sum())
    check("the four corners of the clip lie on the four corners of the screen, also while the camera moves", far < 9 and cover > .985, f"colours off by {far:.0f}, {cover:.1%} of the area")
    out = ((im - old)[~cv2.dilate(m.astype("u1"), np.ones((9, 9), "u1")).astype(bool)])
    check("outside the screen nothing changes", np.abs(out).mean() < .6, f"{np.abs(out).mean():.2f} of 255")
    say = lambda f: subprocess.run([S._tool("ffprobe"), "-v", "error", "-show_entries", "stream=codec_type,codec_name,profile,width,height,pix_fmt,color_range,color_space,color_primaries,color_transfer,time_base,has_b_frames,nb_read_packets",
                                    "-count_packets", "-of", "json", str(f)], capture_output=True, text=True).stdout
    check("as many pictures as the strip, the same settings, no sound: it can be joined", say(d / "out.mp4") == say(strip) and S.about(d / "out.mp4")["n"] == N and S.about(d / "out.mp4")["matrix"] == "bt709")
    out = [told(lambda: S.lay(strip, clip, d / "x.mp4", q, **more), SystemExit) for q, more in (("1,2,3", {}), ("0,0,9,0,9,9,0,9", dict(start=N)))]
    check("a wrong quad and a wrong beginning are told", "four corners" in out[0] and "nothing to do" in out[1] and not (d / "x.mp4").exists())


# -------------------------------------------------------------------- colours
def colours(d):
    """Films from other hands: with the new matrix and saying so, or with the old one and saying nothing."""
    q = [[0, 0], [1920, 0], [1920, 1080], [0, 1080]]
    strip, new = film(d / "strip.mp4", wall(), 4), film(d / "new.mp4", fields, 4)
    old = d / "old.mp4"
    subprocess.run([S._tool("ffmpeg"), "-v", "error", "-y", "-i", new, "-vf", "scale=in_color_matrix=bt709:out_color_matrix=bt601,format=yuv420p,setparams=colorspace=unknown:color_primaries=unknown:color_trc=unknown",
                    "-c:v", "libx264", "-crf", "8", str(old)], check=True)
    far = []
    for f in (new, old):
        S.lay(strip, f, d / "out.mp4", q, look="plain", grain=0)
        im = seen(d / "out.mp4", 2)[0]
        far.append(max(float(np.abs(im[H * y // 4, W * x // 4] - c).max()) for (y, x), c in zip(((1, 1), (1, 3), (3, 3), (3, 1)), (RED, GREEN, BLUE, YELLOW))))
    check("the clip keeps its colours, whichever way they were packed", max(far) < 9, f"off by {far[0]:.0f} and {far[1]:.0f} of 255")


# -------------------------------------------------------------------- what stands before the screen
def before(d):
    q = [120, 50, 520, 50, 520, 310, 120, 310]
    at = lambda f: (300 + 3 * f, 180, 60)
    white = film(d / "white.mp4", lambda f: np.full((H, W, 3), 235, "u1"))
    strip = film(d / "strip.mp4", wall(lambda f: q, at))
    film(d / "mask.mp4", lambda f: np.repeat(ball(at(f))[..., None] * 255, 3, 2))
    S.lay(strip, white, d / "out.mp4", [v * K for v in q], look="plain", grain=0, mask=d / "mask.mp4")
    got, a = seen(d / "out.mp4", 4, 20), [ball(at(f))[..., None] for f in (4, 20)]
    want = [np.array(RED) * v + 235 * (1 - v) for v in a]
    inside = cv2.erode(cv2.fillConvexPoly(np.zeros((H, W), "u1"), np.array(q).reshape(4, 2), 1), np.ones((9, 9), "u1")) > 0
    rim = [(v[..., 0] > .05) & (v[..., 0] < .95) & inside for v in a]
    off = max(float(np.abs(im - w)[inside].mean()) for im, w in zip(got, want))
    edge = max(float(np.abs(im - w)[m].mean()) for im, w, m in zip(got, want, rim))
    check("whoever stands before the screen stays before it, also while walking", off < 2, f"off by {off:.1f} of 255")
    check("no dark rim round him from the painted screen", edge < 14, f"off by {edge:.0f} at his edge")


# -------------------------------------------------------------------- when
def times(d):
    q = [120 * K, 50 * K, 520 * K, 50 * K, 520 * K, 310 * K, 120 * K, 310 * K]
    strip, clip = film(d / "strip.mp4", wall()), film(d / "clip.mp4", steps, 10)

    def shown(**more):
        S.lay(strip, more.pop("clip", clip), d / "out.mp4", q, look="plain", grain=0, **more)
        v = [im[150:200, 250:350].mean() for im in seen(d / "out.mp4")]
        return "".join("." if x > 114 else str(round((x - 20) / 9)) for x in v)      # the wall is lighter than every picture of the clip
    hold, loop, off = (shown(start=4, after=k, until=20) for k in ("hold", "loop", "off"))
    check("it begins and ends where it was told, and afterwards it holds, begins again or goes off", (hold, loop, off) == ("....0123456789999999....", "....0123456789012345....", "....0123456789.........."), f"{hold} {loop} {off}")
    each, later, both = shown(each=3), shown(clip_from=5 / 24, after="off"), shown(clip=[clip, clip], after="off")
    SAID.clear()
    shown(start=18)
    check("a clip that is longer than its strip is told", any("last 4 pictures are not seen" in q for q in SAID))
    line = f"{clip}:3-6@2+{clip}@10+{clip}:8"
    stands, off, begins = shown(clip=line), shown(clip=line, after="off"), shown(clip=line, after="loop")
    check("clips on a time line: only some of their pictures, each on its own picture of the strip, and what stands in between",
          (stands, off, begins) == ("..34555555" + "0123456789" + "8999", "..345....." + "0123456789" + "89..", "..34534534" + "0123456789" + "8901"), f"{stands} {off} {begins}")
    knows = {"moments": {"touch": 4, "knocks": [2, 7]}, "cuts": [0], "day": "today"}
    Path(clip).with_suffix(".json").write_text(json.dumps(knows))
    at = lambda what="touch", **more: S.when(24, "clip", what, **{"clip": clip, **more})
    got = at(start=4), at("knocks", start=4, each=2), at(start=4, after="loop", until=20), at(clip=line), at("cuts", start=9), at(start=22)
    check("a noise finds the moment of a clip, wherever and however often the clip runs", got == ([8], [8, 18], [8, 18], [3, 14], [9], []), got)
    try: no = at("tuch")
    except LookupError as e: no = str(e)
    Path(clip).with_suffix(".json").unlink(), (d / "clips.json").write_text(json.dumps({"clip": knows, "other": {}}))
    check("one list for the whole folder does it too, and a moment that the clip does not know is told", at(start=4) == [8] and "'cuts', 'touch', 'knocks'" in str(no), no)
    SAID.clear()
    shown(clip=[f"{clip}@0", f"{clip}@6"])
    wrong = [told(lambda: S.lay(strip, line, d / "x.mp4", q), SystemExit) for line in (f"{clip}:12", f"{clip}@10+{clip}@4", f"{d / 'nobody.mp4'}@3")]
    check("a clip that the next one cuts off, one that begins too late or too early, and one that does not exist are told",
          any("last 4 pictures are not seen, the next clip begins on 6" in q for q in SAID) and "nothing from 12" in wrong[0] and "nothing to do" in wrong[1] and "there is no" in wrong[2], str(SAID + wrong)[-300:])
    check("picture by picture, from the middle, and two clips one after the other", each == "".join(str(i) * 3 for i in range(8)) and later == "56789" + "." * 19 and both == "01234567890123456789....", f"{each} {later} {both}")


# -------------------------------------------------------------------- the looks
def looks(d):
    q = [120 * K, 50 * K, 520 * K, 60 * K, 510 * K, 310 * K, 110 * K, 300 * K]
    strip, clip = film(d / "strip.mp4", wall(lambda f: [v / K for v in q])), film(d / "clip.mp4", fields)
    for look in S.LOOKS:
        S.lay(strip, clip, d / "a.mp4", q, look=look)
        S.lay(strip, clip, d / "b.mp4", q, look=look)
        im = seen(d / "a.mp4", 12)[0]
        cells = [im[y - 25:y + 25, x - 40:x + 40].mean((0, 1)) for x, y in ((210, 115), (420, 120), (410, 245), (205, 240))]
        r, g, b, y = cells
        apart = r[0] > r[1:].max() + 40 and g[1] > max(g[0], g[2]) + 25 and b[2] > b[:2].max() + 35 and min(y[:2]) > y[2] + 50
        check(f"{look}: the clip can be read, and the same call gives the same film", apart and (d / "a.mp4").read_bytes() == (d / "b.mp4").read_bytes())
    old, m = seen(strip, 0)[0], cv2.fillConvexPoly(np.zeros((H, W), "u1"), np.round(np.reshape(q, (4, 2)) / K).astype("i4"), 1)
    for bare in (False, True):
        S.lay(strip, clip, d / "a.mp4", q, look="paper", bare=bare, grain=0)
        less = (old - seen(d / "a.mp4", 0)[0]).mean(2)
        edge = np.flatnonzero(m[H // 2]).max()
        right, up = less[H // 2, edge + 1:edge + 4].max(), np.abs(less[np.flatnonzero(m[:, W // 4]).min() - 5, W // 4])
        check("a print casts a hard shadow, to the lower right only" if not bare else "and none when something painted covers its edge", (right > 25) != bare and up < 4, f"{right:.0f} and {up:.0f} of 255 darker")
    S.lay(strip, clip, d / "stills.png", q, look="tv", stills=[0, 5, 9])
    im = cv2.imread(str(d / "stills.png"))
    check("stills are a sheet and no film", im is not None and im.shape == (H, W, 3))


# -------------------------------------------------------------------- a shot of the film machine
PLACE = '''"""A room with a screen on the wall, and a post before it."""
import skia as sk
SIZE = 1920, 1080
HEAD, EYE = 200, 500
LAYERS = [("wall", 1.4), ("near", .8)]
SCREEN = (600, 300, 1300, 340, 1280, 760, 580, 720)
SCREEN_LAYER = "wall"


def wall(c, state):
    c.drawRect(sk.Rect.MakeWH(1920, 1080), sk.Paint(Color=0xff96846c))
    p = sk.Path()
    p.addPoly([sk.Point(*SCREEN[i:i + 2]) for i in (0, 2, 4, 6)], True)
    c.drawPath(p, sk.Paint(Color=0xff221e2c, AntiAlias=True))


def near(c, state):
    c.drawRect(sk.Rect.MakeXYWH(820, -100, 90, 1300), sk.Paint(Color=0xffc83c32, AntiAlias=True))
'''


def shot(d):
    from night.film import Film
    (d / "places").mkdir()
    (d / "places" / "room.py").write_text(PLACE)
    (d / "film.json").write_text(json.dumps({"title": "Test", "frame": [1920, 1080], "fps": 24, "shots": [{"shot": "1", "place": "room", "frames": 12, "camera": [960, 540, 1900], "to": [900, 520, 1200]}]}))
    F = Film(d)
    F.print_shot(F.shot("1"), W)
    strip, clip = F.strip(F.shot("1"), W), film(d / "clip.mp4", fields)
    first = strip.read_bytes()
    S.of_shot(d, "1", clip, wide=W, look="plain", grain=0)
    once, note = strip.read_bytes(), strip.with_suffix(".txt").read_text()
    ims, old = seen(strip, 0, 11), seen(strip.parent / "bare" / strip.name, 0, 11)
    red = [(np.abs(o - RED).max(2) < 6) for o in old]
    check("a shot of the film machine: what stands before the screen stays, the clip goes with the camera", all((np.abs(a - o).max(2)[cv2.erode(m.astype("u1"), np.ones((5, 5), "u1")) > 0]).max() < 16 and m.sum() > 4000 for a, o, m in zip(ims, old, red)))
    out, grow = 0, lambda m, k: k(m.astype("u1"), np.ones((3, 3), "u1")) > 0
    for a, o, m in zip(ims, old, red):                         # the wall is farther away than the picture and moves less. The painted screen itself says where it is
        free = cv2.dilate(m.astype("u1"), np.ones((9, 9), "u1")) == 0      # not at the soft edge of the post, where both are mixed
        dark, new = (np.abs(o - DARK).max(2) < 40) & free, (np.abs(a - o).max(2) > 24) & free
        out = max(out, (grow(dark, cv2.erode) & ~new).sum() / dark.sum(), (new & ~grow(dark, cv2.dilate)).sum() / dark.sum())
    check("it covers exactly the painted screen, on the first picture and on the last", out < .002, f"{out:.2%} of its area are wrong by more than one pixel")
    import board
    Path(clip).with_suffix(".json").write_text('{"moments": {"touch": 4}}')
    scene = {"shots": [{"first": 88, "stop": 100, "clip": {"clip": str(clip), "start": 6, "look": "plain"}}, {"first": 100, "stop": 112, "clip": {"clip": str(clip), "start": 2}}],
             "sounds": [{"sound": "hit", "at": "touch of clip"}, {"sound": "door", "at": [90, 95]}], "music": [{"music": "sad", "from": 90, "to": 110, "hits": [104, ["touch of clip + 1", "hush"]]}]}
    noises, tunes = board.heard(scene, d / "boards" / "1.json")
    check("a storyboard hangs noises and hits on the moment of a clip", [q["at"] for q in noises] == [98, 106, 90, 95] and tunes[0]["hits"] == [14, [9, "hush"], [17, "hush"]], (noises, tunes))
    lost = []
    for text in ("tuch of clip", "touch of clap", "touch"):
        try: board.heard({**scene, "sounds": [{"sound": "hit", "at": text}]}, d / "boards" / "1.json"); lost.append("nothing was said")
        except board.Wrong as e: lost.append(str(e))
    check("and hears what is wrong: another moment, another clip, no clip at all", all(w in x for w, x in zip(("knows no moment 'tuch'", "no shot of this scene shows", '"feet of ann"'), lost)), lost)
    s = F.shot("1")
    one = lambda f, **more: S.into(F, s, clip, wide=W, look="plain", grain=0, single=f, **more)
    far = [float(np.abs(one(f).astype("f4") - im).mean()) for f, im in zip((0, 11), ims)]
    check("one picture alone has its clip too, without a print", max(far) < 2.5, f"off by {max(far):.2f} of 255 on average")
    plain = s.picture(3, W / F.w).toarray(colorType=S.sk.ColorType.kRGBA_8888_ColorType)[..., :3]
    check("before the clip begins it shows the painted screen", np.array_equal(one(3, start=6), plain) and not np.array_equal(one(8, start=6), s.picture(8, W / F.w).toarray(colorType=S.sk.ColorType.kRGBA_8888_ColorType)[..., :3]))
    S.of_shot(d, "1", clip, wide=W, look="plain", grain=0)
    check("a second run begins with the bare strip", strip.read_bytes() == once and (strip.parent / "bare" / strip.name).read_bytes() == first != once)
    SAID.clear()
    S.again(d)
    calm = strip.read_bytes() == once and "Still in: 1" in SAID[-1]
    F.print_shot(F.shot("1"), W, again=True)
    lost = strip.read_bytes() == first
    said = subprocess.run([sys.executable, "-B", S.__file__, "--film", str(d)], capture_output=True, text=True)
    check("printed anew, the clip is gone; --film FILM alone lays it in again as it was, and leaves alone what is right", calm and lost and strip.read_bytes() == once and "is in again: 1" in said.stdout, said.stdout[-90:] + said.stderr[-200:])
    check("the film machine keeps the finished strip", not F.print_shot(F.shot("1"), W) and strip.with_suffix(".txt").read_text() == note and strip.read_bytes() == once)
    table = json.loads((d / "film.json").read_text())
    waits = {**table, "shots": [{**table["shots"][0], "clip": {"clip": "nobody.mp4", "start": 4}}]}
    (d / "film.json").write_text(json.dumps(waits))
    said = subprocess.run([sys.executable, "-B", str(Path(S.__file__).parents[1] / "night" / "night.py"), "sheet", str(d), "1", "--out", str(d / "one.jpg")], capture_output=True, text=True)
    check("a clip that nobody has made yet does not stop a sheet: the painted screen is there, and it is said once", (d / "one.jpg").exists() and said.stderr.count("there is no nobody.mp4") == 1, said.stdout[-90:] + said.stderr[-200:])
    from night import checks
    named = [str(q) for q in checks.check(Film(d, waits))[0] if q.kind == "missing"]
    check("nor a check, which names it", any("nobody.mp4" in q for q in named), named)
    (d / "film.json").write_text(json.dumps(table))
    (d / "places" / "room.py").write_text(PLACE.replace("SCREEN_LAYER", "OTHER").replace("SCREEN =", "ELSE =").replace("*SCREEN", "*ELSE"))
    said = subprocess.run([sys.executable, "-B", S.__file__, "--film", str(d), "--shot", "1", clip, "--look", "plain", "--wide", str(W)], capture_output=True, text=True)
    check("a place that does not say where its screen is, is told, also from the command line", said.returncode and "does not say where its screen is" in said.stderr, said.stderr.strip()[-90:])


PARTS = {"corners": corners, "colours": colours, "before": before, "times": times, "looks": looks, "shot": shot}


def main(names):
    odd = [n for n in names if n not in PARTS]
    if odd:
        print(f"there is no part {', '.join(odd)}. There are: {', '.join(PARTS)}")
        return 2
    t = time.time()
    S.print = lambda *a, **k: SAID.append(" ".join(map(str, a)))      # what the tool says about every film is not shown here
    for n in names or PARTS:
        t0 = time.time()
        with tempfile.TemporaryDirectory() as d:
            PARTS[n](Path(d))
        print(f"       {n}: {time.time() - t0:.1f} s")
    print(f"{'ALL GOOD' if not BAD else 'WRONG: ' + '; '.join(BAD)}   {time.time() - t:.0f} s")
    return bool(BAD)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
