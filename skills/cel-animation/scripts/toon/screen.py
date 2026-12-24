#!/usr/bin/env python3
"""Lays a REAL clip into a drawn screen: a television, a cinema, a monitor, a photograph on a wall. What stands before the screen stays before it.

    python3 scripts/toon/screen.py --film FILM --shot 12 CLIP.mp4 --look tv                             a shot of film.json, see below
    python3 scripts/toon/screen.py --film FILM                                                          every clip once more whose shot was printed anew: always between print and join
    python3 scripts/toon/screen.py STRIP.mp4 CLIP.mp4 OUT.mp4 --quad x0,y0,x1,y1,x2,y2,x3,y3 --start 20 --look projector
    ... CLIP.mp4 SHEET.png --stills 0,40,80                                                             only look: a sheet with these pictures

A SHOT OF THE FILM MACHINE. The file of the place says where its screen is, and in which layer it is painted:
    SCREEN = (x0, y0, x1, y1, x2, y2, x3, y3)      upper left, upper right, lower right, lower left, in points of the PAINTING
    SCREEN_LAYER = "wall"
The camera may move, and all layers, people and things before that layer cover the clip by themselves, also a painted border with a crooked edge. Print the shot first
(night print). The bare strip is kept in out/strips/bare/, the finished one takes its place, so that `night join` takes it.
Whenever anything of a shot or of the machine changes, night print makes the strip anew, and its clip is gone without a word. So this program notes what it has laid in, beside the bare
strip (NAME_1920.json), and with --film FILM alone it does it again where it is missing. A clip that shall go for good: delete that note and print the shot again.
A place that has no SCREEN, or a sheet somewhere on its wall: --quad in points of the PAINTING, and --layer NAME, the layer on which it lies.

ANY OTHER STRIP. --quad in points of a frame 1920 wide. A camera that moves: a json with one quad for every picture ([[x0, y0, ... y3], null, ...], null = no screen),
or only keys, {"0": [...], "47": [...]}, even in between. A clip that fills the frame: --quad 0,0,1920,0,1920,1080,0,1080 --look plain. What stands before the screen:
    --mask M     a png or a strip: white, or if it has alpha opaque, where the screen is hidden

--start N        the picture of the strip on which the clip begins; before it the painted screen stays.   --clip-from S   begin at this second of the clip
--until N        the picture on which it ends.   --after hold | loop | off      when the clip is over: its last picture, from the beginning, the painted screen
--each N         every picture of the clip stands N pictures: 6 is "picture by picture".                  CLIP+CLIP       several clips, one after the other
CLIP:36-280@132  only its pictures 36 to 279, and it begins on picture 132 of the strip. Both parts are free: A.mp4@20+A.mp4@92+B.mp4:36@132 shows A twice and then B from
                 its picture 36. What stands in between: --after
--fit cover | contain | stretch     fill the screen and cut off what is too much (--focus x,y, 0 to 1: where to look) · all of it with dark bars · bend it
--look tv        a tube: rounded, a little curved, lines ruled by hand, weakly blue-grey, ink round the rim. Light that is painted on the dark glass stays on it, else a window is seen in it
       projector light on a cloth: soft uneven edge, dust, a scratch, a little flicker, warm. Where the film is black one sees the painted cloth, and its brush marks everywhere
       paper     a print that lies on something drawn, with a hard shadow          plain   only the perspective
--grain K        the tooth of the paper over the clip, 1 = full. Usual: what the film has ("paper" in its table), else that of the look
--bare           tv and projector without an edge and a rim of their own, paper without its shadow. Usual when something painted covers the edge of the screen all round

The new strip has exactly as many pictures as the old one and the same settings, so it can be joined without packing the film again.
Nothing depends on chance or on the clock: the same call gives the same film. In a program: from toon.screen import lay, of_shot, pictures, Strip"""
if __name__ == "__main__":                                     # the Python that has the packages
    import os, sys
    if {"-h", "--help"} & set(sys.argv[1:]): print(__doc__); sys.exit()      # at once: a film's own toon/ may queue as soon as it is loaded
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import right_python; right_python.go()
    if os.path.dirname(os.path.abspath(__file__)) in sys.path[1:2]: del sys.path[1]        # this folder itself: its files are toon.pen, toon.screen ... and never plain names
    _at = os.path.abspath((sys.argv + ["--film", "."])[(sys.argv + ["--film"]).index("--film") + 1])      # the folder of the film, as the film machine does it: a folder toon/ of its own wins
    while not os.path.exists(os.path.join(_at, "film.json")) and os.path.dirname(_at) != _at: _at = os.path.dirname(_at)
    if os.path.exists(os.path.join(_at, "film.json")): sys.path.append(_at)
import argparse
import itertools
import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
import skia as sk

from toon import pen
from toon.style import FIELD, S

STILLS = {".png", ".jpg", ".jpeg"}


# -------------------------------------------------------------------- films in and out
def about(file):
    """What a film or a picture is: w, h, n pictures, fps, the matrix of its colours, alpha."""
    file = Path(file)
    if not file.exists():
        raise SystemExit(f"there is no {file}")
    if file.suffix.lower() in STILLS:
        im = cv2.imread(str(file), cv2.IMREAD_UNCHANGED)
        return dict(w=im.shape[1], h=im.shape[0], n=1, fps=24., matrix="bt709", alpha=im.ndim == 3 and im.shape[2] == 4, still=True)
    r = subprocess.run([_tool("ffprobe"), "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries", "stream=width,height,r_frame_rate,nb_read_packets,color_space,pix_fmt",
                        "-of", "json", str(file)], capture_output=True, text=True)
    if r.returncode or not json.loads(r.stdout).get("streams"):
        raise SystemExit(f"{file} cannot be read as a film: {r.stderr.strip()[-300:]}")
    q = json.loads(r.stdout)["streams"][0]
    a, b = map(int, q["r_frame_rate"].split("/"))
    # A film that somebody made from single pictures without saying so has the old matrix, whatever its size: that is what ffmpeg takes. Players guess, and guess wrong
    matrix = "bt709" if q.get("color_space") == "bt709" else "bt601"
    return dict(w=q["width"], h=q["height"], n=int(q["nb_read_packets"]), fps=a / b, matrix=matrix, alpha=any(k in q["pix_fmt"] for k in ("rgba", "argb", "bgra", "abgr", "yuva", "ya8", "gbrap")), still=False)


def _told(line, home):
    """A time line as words again, with names of files that hold from everywhere."""
    out = []
    for q in line:
        for i, c in enumerate(q["clips"]):
            p = c["file"].resolve() if c["file"].exists() else c["file"]      # nobody has made it yet: it keeps the name it was told by
            p = p.relative_to(home.resolve()) if home.resolve() in p.parents else p
            part = "" if c["first"] is None and c["stop"] is None else f":{c['first'] or 0}" + ("" if c["stop"] is None else f"-{c['stop']}")
            out.append(f"{p}{part}" + ("" if i else f"@{q['at']}"))
    return out


def _tool(name):
    from night import sound
    return sound.tool(name)


def pictures(file, first=0, last=None, size=None, alpha=False, matrix=None):
    """The pictures first ... last of a film (or the one picture of a png), one after the other, as rgb or rgba. size: (w, h), scaled well."""
    q = about(file)
    w, h = size or (q["w"], q["h"])
    if q["still"]:
        im = cv2.imread(str(file), cv2.IMREAD_UNCHANGED)
        im = (im / 257).astype("u1") if im.dtype == np.uint16 else im
        im = cv2.cvtColor(im, cv2.COLOR_GRAY2BGR) if im.ndim == 2 else im
        im = im[..., [2, 1, 0, 3]] if im.shape[2] == 4 else np.dstack([im[..., ::-1], np.full(im.shape[:2], 255, "u1")])
        im = cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA if w < q["w"] else cv2.INTER_CUBIC) if (w, h) != (q["w"], q["h"]) else im
        yield im if alpha else im[..., :3].copy()
        return
    k = 4 if alpha else 3
    pick = f"select='between(n,{first},{q['n'] if last is None else last})'," if first or last is not None else ""
    vf = f"{pick}scale={w}:{h}:flags=lanczos+accurate_rnd+full_chroma_int:in_color_matrix={matrix or q['matrix']}:in_range=tv,format={'rgba' if alpha else 'rgb24'}"
    p = subprocess.Popen([_tool("ffmpeg"), "-nostdin", "-v", "error", "-i", str(file), "-map", "0:v:0", "-vf", vf, "-fps_mode", "passthrough", "-f", "rawvideo", "-"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        n = first
        while last is None or n <= last:
            data = p.stdout.read(w * h * k)
            if len(data) < w * h * k:
                said = p.stderr.read().decode().strip()
                if p.wait():
                    raise SystemExit(f"{file} breaks off at picture {n}: {said[-300:]}")
                break
            yield np.frombuffer(data, "u1").reshape(h, w, k).copy()
            n += 1
    finally:                                                   # whoever has seen enough stops here, and ffmpeg need not complain about it
        p.stdout.close()
        p.stderr.close()
        p.terminate()
        p.wait()


class Strip:
    """Writes a film with the settings of the film machine, so that it can be joined with printed shots.    with Strip("a.mp4") as film: film.put(rgb)"""

    def __init__(self, file, w=1920, h=1080, fps=24):
        from night.film import encoder
        self.file, self.w, self.h, self.n = Path(file), w, h, 0
        self.file.parent.mkdir(parents=True, exist_ok=True)
        self.part = self.file.with_name(self.file.stem + ".part.mp4")
        cmd = encoder(w, h, round(fps), self.part)
        cmd[cmd.index("-pix_fmt") + 1] = "rgb24"
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)

    def put(self, rgb):
        if rgb.shape != (self.h, self.w, 3):
            raise ValueError(f"{self.file.name}: a picture of {rgb.shape[1]} x {rgb.shape[0]} in a film of {self.w} x {self.h}")
        try:
            self.p.stdin.write(np.ascontiguousarray(rgb, "u1").tobytes())
        except BrokenPipeError:
            raise SystemExit(f"ffmpeg could not write {self.file}: {self.p.stderr.read().decode()[-400:]}") from None
        self.n += 1

    def __enter__(self):
        return self

    def __exit__(self, kind, *_):
        try:
            self.p.stdin.close()
        except BrokenPipeError:
            pass
        said, bad = self.p.stderr.read().decode(), self.p.wait()
        if kind or bad:                                        # nothing half finished is left behind
            self.part.unlink(missing_ok=True)
            if not kind:
                raise SystemExit(f"ffmpeg could not write {self.file}: {said[-400:]}")
            return False
        self.part.replace(self.file)
        return False


def cues(clip, start=0, clip_from=0., home=None):
    """The clips on the time line of the strip: [{"at": 132, "clips": [{"file", "first", "stop"}, ...]}, ...]. Clips in one entry follow each other without a gap.
    clip: a file, "A.mp4+B.mp4" or a list of such. home: a second folder where they are looked for."""
    def found(q):
        return next((p for p in (Path(q), *([Path(home) / q] if home else [])) if p.is_file()), None)
    line = []
    for told in [clip] if isinstance(clip, (str, Path)) else clip:
        for part in [str(told)] if found(told) else str(told).split("+"):
            file, first, stop, at = (part, None, None, None) if found(part) else re.fullmatch(r"(.*?)(?::(\d+)(?:-(\d+))?)?(?:@(\d+))?", part).groups()
            if at is not None or not line:
                line.append(dict(at=start if at is None else int(at), clips=[]))
            line[-1]["clips"].append(dict(file=found(file) or Path(file), first=None if first is None else int(first), stop=None if stop is None else int(stop)))
    q = line[0]["clips"][0]
    if q["first"] is None and clip_from:
        q["first"] = round(clip_from * about(q["file"])["fps"])
    return line


class Reel:
    """Clips on the time line of a strip, asked for picture by picture. Only one picture is held at a time: a minute of film would not fit into the memory."""

    def __init__(self, line, end, after="hold", each=1):
        self.line, self.after, self.each, self.wide = line, after, each, lambda q: 1.
        self.cue, self.at, self.now, self.run = None, -1, None, None
        for q, then in zip(line, [q["at"] for q in line[1:]] + [end]):
            if not 0 <= q["at"] < then:
                raise SystemExit(f"nothing to do: {q['clips'][0]['file'].name} would begin on picture {q['at']} of the strip and end before {then}")
            for c in q["clips"]:
                c["told"] = about(c["file"])
                c["first"], c["stop"] = c["first"] or 0, min(c["stop"] or c["told"]["n"], c["told"]["n"])
                if c["stop"] <= c["first"]:
                    raise SystemExit(f"{c['file'].name} has {c['told']['n']} pictures: there is nothing from {c['first']} on" + (f" and before {c['stop']}" if c["stop"] < c["told"]["n"] else ""))
            q["n"], q["then"] = sum(c["stop"] - c["first"] for c in q["clips"]), then

    def _roll(self, clips):
        while True:
            for c in clips:
                k = min(1., self.wide(c["told"]))              # never read larger than it is seen
                yield from pictures(c["file"], c["first"], c["stop"] - 1, size=tuple(max(2, round(c["told"][s] * k)) for s in "wh"))
            if self.after != "loop":
                return

    def picture(self, f):
        """What is on the screen in picture f of the strip: a picture, or None for the painted screen. f never gets smaller."""
        cue = max((k for k, q in enumerate(self.line) if q["at"] <= f), default=None)
        if cue is None:
            return None
        q = self.line[cue]
        i = (f - q["at"]) // self.each
        if self.after == "off" and i >= q["n"]:
            return None
        if cue != self.cue:
            self.cue, self.at, self.run = cue, -1, self._roll(q["clips"])
        while self.at < i:
            new = next(self.run, None)
            if new is None:                                    # it is over: its last picture stands
                break
            self.now, self.at = new, self.at + 1
        return self.now

    def names(self, q=None):
        return " + ".join(c["file"].name for q in ([q] if q else self.line) for c in q["clips"])

    def unseen(self):
        """A sentence for every clip that is cut off by the next one or by the end."""
        for q in self.line:
            late = q["n"] * self.each - (q["then"] - q["at"])
            if late > 0 and self.after != "loop":
                yield f"{self.names(q)} is too long for its place: the last {late} pictures are not seen, " + ("the strip is over" if q is self.line[-1] else f"the next clip begins on {q['then']}")


def moments(file):
    """What happens in a clip on which of its pictures: {"touch": [44], "knocks": [61, 70]}. It stands beside the clip, in jump-2.json: {"moments": {"touch": 44, "knocks": [61, 70]}},
    or for all clips of a folder in clips.json, under their names: {"jump-2": {"moments": {"touch": 44}}}. Lists of pictures beside "moments", as "cuts": [0, 40], count too."""
    file, q = Path(file), {}
    for f, name in (file.with_suffix(".json"), None), (file.with_name("clips.json"), file.stem):
        if f.is_file():
            q = json.loads(f.read_text(encoding="utf-8"))
            q = q.get(name, {}) if name else q
            break
    lists = {k: v for k, v in q.items() if isinstance(v, list) and v and all(isinstance(x, int) for x in v)}
    return {k: v if isinstance(v, list) else [v] for k, v in {**lists, **q.get("moments", {})}.items()}


def when(n, name, moment, clip, start=0, clip_from=0., until=None, after="hold", each=1, home=None, **_):
    """On which pictures of a strip of n pictures does one see this moment of the clip called name? A storyboard hangs noises on it, "at": "touch of jump-2", and they come along when the clip begins elsewhere or is cut anew."""
    reel, out = Reel(cues(clip, start, clip_from, home), n if until is None else min(n, until), after, each), []
    for q in reel.line:
        for again in range(0, q["then"] - q["at"], q["n"] * each) if after == "loop" else (0,):
            at = q["at"] + again
            for c in q["clips"]:
                if name in (c["file"].stem, c["file"].name):
                    if moment not in (known := moments(c["file"])):
                        raise LookupError(f"the clip {name} knows no moment {moment!r}. It knows: {', '.join(map(repr, known)) or 'none'} ({c['file'].stem}.json or clips.json beside it)")
                    out += [k for m in known[moment] if c["first"] <= m < c["stop"] and (k := at + (m - c["first"]) * each) < q["then"]]
                at += (c["stop"] - c["first"]) * each
    return out


def runs(n, clip, start=0, clip_from=0., until=None, after="hold", each=1, home=None, **_):
    """[(first, stop), ...]: the pictures of a strip of n pictures in which something moves on the screen. For those who ask whether a shot stands still."""
    q = Reel(cues(clip, start, clip_from, home), n if until is None else min(n, until), after, each)
    return [(c["at"], c["then"] if after == "loop" else min(c["then"], c["at"] + c["n"] * each)) for c in q.line]


# -------------------------------------------------------------------- where the screen is
def corners(told, n):
    """The quad for each of n pictures: a list of 4 x 2 arrays, or None where there is no screen."""
    if isinstance(told, str):
        told = json.loads(Path(told).read_text(encoding="utf-8")) if told.endswith(".json") else [float(v) for v in told.replace(";", ",").split(",")]

    def one(q):
        if q is None:
            return None
        q = np.asarray(q, float)
        if q.size != 8:
            raise SystemExit(f"a quad has four corners, x0,y0,x1,y1,x2,y2,x3,y3: upper left, upper right, lower right, lower left. This has {q.size} numbers")
        return q.reshape(4, 2)
    if isinstance(told, dict):
        keys = sorted((int(k), one(v).ravel()) for k, v in told.items())
        at, v = [k for k, _ in keys], np.array([q for _, q in keys])
        return [np.array([np.interp(f, at, v[:, i]) for i in range(8)]).reshape(4, 2) for f in range(n)]
    some = next((q for q in told if q is not None), None)
    if some is None:
        raise SystemExit("there is no quad in this list")
    if np.size(some) <= 2:
        return [one(told)] * n
    rows = [one(q) for q in told]
    return (rows + rows[-1:] * n)[:n]


def through_camera(shot, points, away=1.):
    """The corners, given in points of the painting, for every picture of a shot of the film machine (after shot.layout(1))."""
    m, out = shot.camera.paint(), []
    first = m.mapPoints([sk.Point(float(x), float(y)) for x, y in np.asarray(points, float).reshape(4, 2)])
    for f in range(shot.n):
        out.append(np.array([(q.x(), q.y()) for q in shot.camera.matrix(away, shot.camera.u(f)).mapPoints(first)]))
    return out


# -------------------------------------------------------------------- drawing on a clear sheet
def drawn(w, h, draw, k=1.):
    """A clear sheet of w x h points with k pixels for a point, painted by draw(c): its colours (not multiplied) and its alpha, 0 to 1."""
    s = sk.Surface.MakeRasterN32Premul(max(1, round(w * k)), max(1, round(h * k)))
    c = s.getCanvas()
    c.clear(0)
    c.scale(k, k)
    draw(c)
    a = s.makeImageSnapshot().toarray(colorType=sk.ColorType.kRGBA_8888_ColorType).astype("f4")
    alpha = a[..., 3:] / 255
    return np.where(alpha > 0, a[..., :3], 0), alpha


def tube(w, h, n=5.6, belly=.010):
    """The shape of a picture tube: round corners, sides that swell a little, no two corners quite the same."""
    t = np.linspace(0, 2 * math.pi, 65)[:-1] + .02
    c, s = np.cos(t), np.sin(t)
    x, y = np.sign(c) * np.abs(c) ** (2 / n), np.sign(s) * np.abs(s) ** (2 / n)
    q = np.stack([x * (1 + belly * (1 - y * y)), y * (1 + belly * (1 - x * x))], 1) / (1 + belly)
    for i, (a, b) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        near = np.exp(-((q[:, 0] - a) ** 2 + (q[:, 1] - b) ** 2) / .12)
        q -= near[:, None] * (.004 + .012 * pen.rnd(7, i)) * np.array([a, b])
    return pen.Shape((q + 1) / 2 * (w, h), None, True)


def wobble(f, k, slow=9.):
    """Smooth noise in time, about -1 to 1."""
    return float(pen.noise(np.array([f / slow + 17.3 * k]), k % 4)[0])


# -------------------------------------------------------------------- the looks
LUMA = np.array([.299, .587, .114], "f4")


class Plain:
    """Only the clip. Every look works on a flat sheet of w x h pixels that is then laid into the four corners. p: pixels of this sheet for one point of the frame.
    under: the empty screen as it is painted, on the same sheet, without whoever stands before it. It is taken once, on the first picture: whoever walks past leaves no trace."""
    over, beyond = None, 0.                                    # beyond: so many points it goes over the four corners of the screen
    casts = 0.                                                 # a hard shadow to the lower right: how far, as a share of the width

    def __init__(self, w, h, p, bare=False, under=None):
        self.w, self.h, self.p, self.bare, self.under = w, h, p, bare, under
        self.mask = np.ones((h, w, 1), "f4") if bare else self.shape()
        self.make()

    def shape(self):
        return np.ones((self.h, self.w, 1), "f4")

    def make(self):
        pass

    def on_sheet(self, draw):
        a, b = drawn(self.w / self.p, self.h / self.p, draw, self.p)
        k = lambda q: cv2.copyMakeBorder(q, 0, max(0, self.h - q.shape[0]), 0, max(0, self.w - q.shape[1]), cv2.BORDER_REPLICATE).reshape(max(self.h, q.shape[0]), max(self.w, q.shape[1]), -1)[:self.h, :self.w]
        return k(a), k(b)

    def shift(self, f):
        return 0., 0.

    def light(self, a, f):
        """The clip as it looks on this screen. a: rgb."""
        return a

    def picture(self, a, f):
        a = self.light(a.astype("f4"), f)
        return a if self.over is None else a * (1 - self.over[1]) + self.over[0] * self.over[1]


class Paper(Plain):
    """A print on something that is drawn: the paint below shows through where the print is light."""
    casts = .008

    def make(self):
        y = self.under.mean(2, keepdims=True)
        self.shade = np.clip(y / max(1., float(np.percentile(y, 80))), .55, 1.04) * np.array([1., .985, .945], "f4")

    def light(self, a, f):
        return a * self.shade


class Tv(Plain):
    """An old tube, as a background painter would do it."""

    def shape(self):
        self.edge = tube(self.w / self.p, self.h / self.p)
        return self.on_sheet(lambda c: c.drawPath(pen.path(self.edge), sk.Paint(AntiAlias=True, Color=0xffffffff)))[1]

    def make(self):
        w, h, p = self.w / self.p, self.h / self.p, self.p
        whole, tube_ = pen.box(-2, -2, w + 4, h + 4), tube(w, h)
        edge = whole if self.bare else self.edge
        # light that the painter has put on the dark glass stays on it when the set is on
        y = cv2.GaussianBlur(self.under @ LUMA, (0, 0), 1.2 * self.p)
        dark, top = np.percentile(y[self.h // 10:-self.h // 10, self.w // 10:-self.w // 10], (50, 98))      # not at the rim: there the case may look in
        self.glint = np.clip((y - dark - 8) / (top - dark - 8), 0, 1)[..., None] * .24 if top > dark + 26 else None      # what is fainter is not light but the cloudiness of the paint
        # the glass is curved: what is straight swells a little, most at the rim
        y, x = np.mgrid[0:self.h, 0:self.w].astype("f4")
        u, v = (x + .5) / self.w * 2 - 1, (y + .5) / self.h * 2 - 1
        k = (1 + .05 * (u * u + v * v)) / 1.05
        self.mx, self.my = (u * k + 1) / 2 * self.w - .5, (v * k + 1) / 2 * self.h - .5
        step = max(4.4, h / 96)

        def ruled(c):                                          # lines ruled by hand: each has its own weight, some break off; they follow the curve of the glass
            for i in range(int(h / step) + 2):
                y0, d = i * step + step * .2 * (pen.rnd(3, i) - .5), step * .26
                bow = (y0 / h - .5) * h * .022
                q = [(-4, y0 + bow + d * (pen.rnd(5, i) - .5)), (w * .33, y0 - bow * .4 + d * (pen.rnd(6, i) - .5) * .6), (w * .7, y0 - bow * .4), (w + 4, y0 + bow + d * (pen.rnd(8, i) - .5))]
                a, b = (0, 1) if pen.rnd(9, i) < .7 else (.02 + .2 * pen.rnd(10, i), 1) if pen.rnd(11, i) < .5 else (0, .8 + .15 * pen.rnd(12, i))
                line = pen.shape(q).line()
                line = line[int(a * len(line)):max(4, int(b * len(line)))]
                pen.ink(c, line, step * (.40 + .16 * pen.rnd(4, i)), "night", i, (.25, .25), .22, second=0)

        def glass(c):
            with pen.inside(c, edge):
                ruled(c)
                # the shade of the case on the glass: ONE shape with one edge, above and at the left, for the light comes from there
                e = tube_.line()
                pen.wash(c, sk.Op(pen.path(edge), pen.path(e * (.972, .950) + np.array([w * .022, h * .040])), sk.PathOp.kDifference_PathOp), "night", .62)
                if self.glint is None:                         # a window is seen in the glass: a broad bar and a narrow one, from the upper edge down to the left one
                    for j, (y0, x0, x1, y1, a) in enumerate(((.27, .165, .285, .52, .19), (.62, .340, .384, .72, .15))):
                        bent = [w * .012 * (pen.rnd(21, j, i) - .5) for i in (0, 1)]      # no edge is ruled
                        pen.wash(c, pen.Shape(np.array([(-.02 * w, y0 * h), (x0 / 2 * w + bent[0], y0 / 2 * h), (x0 * w, -.02 * h), (x1 * w, -.02 * h), (x1 / 2 * w + bent[1], y1 / 2 * h), (-.02 * w, y1 * h)]), [1, 0, 1, 1, 0, 1], True), "white", a)
            if not self.bare:
                pen.outline(c, edge, max(3.2, h * .010), "ink", 5)
        self.over = self.on_sheet(glass)
        # a lighter bar wanders down the tube, as on every television that is filmed
        t = np.arange(self.h) / self.h
        wave = [pen.noise(np.arange(self.w) / (60 * p) + q, 1) * .010 for q in (1.3, 5.1)]
        self.bar = lambda f: 1 + .06 * ((np.mod(t[:, None] - f / 74. + wave[0][None], 1) < .17) & (np.mod(t[:, None] - f / 74. + wave[1][None], 1) < .2)).astype("f4")[..., None]

    def light(self, a, f):
        a = cv2.remap(a, self.mx, self.my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        y = (a @ LUMA)[..., None]
        a = a * .76 + y * np.array([.90, 1.0, 1.07], "f4") * .24                    # a quarter of the colour is gone, what is left is cool
        a = 22 + a * .93 * np.array([.955, 1.0, 1.04], "f4")                       # black is the grey of the tube
        a = a * self.bar(f) * (1 + .012 * wobble(f // 2, 1, 1.7))
        return a if self.glint is None else a + (255 - a) * self.glint


class Projector(Plain):
    """Light on a painted cloth in a dark room. Light only adds: where the film is black one sees the cloth."""
    beyond = 1.8                                               # the edge of a painted cloth is never quite straight: nothing of it may look out

    def edge(self):
        """1 where the light falls. A soft edge, masked by a hand: never quite straight, the corners a little round."""
        w, h = self.w / self.p, self.h / self.p
        y, x = ((q.astype("f4") + .5) / self.p for q in np.mgrid[0:self.h, 0:self.w])
        n = lambda v, k: (2.1 * pen.noise(v / 170 + k, 0) + .9 * pen.noise(v / 37 + 3 * k, 1)).astype("f4")
        r = 13.
        dx = np.minimum(x - 4 - n(y[:, 0], 1.7)[:, None], w - 4 - x - n(y[:, 0], 4.2)[:, None])
        dy = np.minimum(y - 4 - n(x[0], 7.9)[None], h - 4 - y - n(x[0], 11.3)[None])
        d = np.where((dx < r) & (dy < r), r - np.hypot(np.minimum(dx - r, 0), np.minimum(dy - r, 0)), np.minimum(dx, dy))
        t = np.clip(d / 6.5 + .2, 0, 1)
        return (t * t * (3 - 2 * t))[..., None]

    def make(self):
        w, h = self.w / self.p, self.h / self.p
        cloth = self.on_sheet(lambda c: pen.wash(c, pen.box(-9, -9, w + 18, h + 18), "paper"))[0].mean(2)
        # the brush marks and seams of the painted cloth show through the light
        y = self.under @ LUMA
        soft = cv2.GaussianBlur(y, (0, 0), 22 * self.p)
        seams = (y + 24) / (soft + 24) - 1                     # for its brightness a dark cloth varies seven times as much as a pale one: that would look like stains on every face
        i, j = self.h // 10, self.w // 10
        seams *= min(1., .024 / max(1e-6, float(seams[i:-i, j:-j].std())))
        self.marks = (np.clip(1 + seams, .9, 1.08) * np.clip(1 + (cloth / max(1., cloth.mean()) - 1) * 1.6, .86, 1.1))[..., None].astype("f4")
        if not self.bare:
            self.marks = self.marks * self.edge()
        # the cloth without the film: a dark one as it is painted. A pale one is painted in full light, and that is taken away
        self.cloth = self.under * np.interp(soft, (45, 90), (1, .07))[..., None].astype("f4")
        self.specks = {}

    def dirt(self, f):
        """What lies in the gate at this moment. A speck stays two pictures, a hair longer; most of the time there is nothing."""
        g, w, h = f // 2, self.w / self.p, self.h / self.p
        here = [("speck", g * 4 + i) for i in range(3) if pen.rnd(41, g, i) < .17]
        hair, run = f // 31, f // 97
        if pen.rnd(43, hair) < .45 and f % 31 < 9 + 14 * pen.rnd(44, hair):
            here.append(("hair", hair, g % 2))
        if pen.rnd(45, run) < .7 and f % 97 > 30:
            here.append(("scratch", run, g))
        if not here:
            return None

        def draw(c):
            for kind, i, *more in here:
                x, y = w * (.05 + .9 * pen.rnd(51, i)), h * (.06 + .88 * pen.rnd(52, i))
                if kind == "speck":
                    r, t = 1.6 + 5. * pen.rnd(53, i) ** 3, np.linspace(0, 2 * math.pi, 8)[:-1]
                    far = lambda s: r * (.6 + .8 * np.array([pen.rnd(s, i, j) for j in range(7)]))
                    c.drawPath(pen.path(pen.Shape(np.stack([x + np.cos(t) * far(54), y + np.sin(t) * far(55)], 1), None, True)), pen.solid("ink" if pen.rnd(56, i) < .7 else "white", .8))
                elif kind == "hair":                          # it hangs into the picture from the edge and trembles
                    x, s, up = w * (.12 + .76 * pen.rnd(57, i)), 1 if pen.rnd(58, i) < .5 else -1, pen.rnd(59, i) < .6
                    y, L, m = 0 if up else h, h * (.05 + .07 * pen.rnd(60, i)) * (1 if up else -1), more[0]
                    pen.ink(c, pen.shape([(x, y), (x + s * 9 + m, y + L * .4), (x + s * 26, y + L * .75 + m), (x + s * 20 + 2 * m, y + L)]).line(), 2.1, "ink", i, (.2, 1), .75, second=0)
                else:                                          # a scratch stands upright, wanders slowly and breaks off
                    x, a = w * (.15 + .7 * pen.rnd(61, i)) + 5 * wobble(more[0], 3, 7), pen.rnd(62, i, more[0] // 3)
                    pen.ink(c, np.array([(x, h * max(0, a - .35)), (x + 1.2, h * (a * .5 + .3)), (x + .4, h * min(1, a + .55))]), 1.5, "white", i, (.6, .6), .34, second=0)
        key = tuple(here)
        if key not in self.specks:
            self.specks.clear()                                # each stays for two pictures and never comes back
            self.specks[key] = self.on_sheet(draw)
        return self.specks[key]

    def shift(self, f):
        return .75 * wobble(f, 0, 11) + .25 * wobble(f, 2, 2.3), .6 * wobble(f, 1, 8) + .3 * wobble(f, 3, 1.9)      # the film lies loosely in the gate

    def light(self, a, f):
        flicker = 1 + .022 * wobble(f // 2, 2, 1.4) + .010 * wobble(f, 1, 13)
        a = a * np.array([1.0, .972, .885], "f4") * self.marks * flicker
        a = self.cloth + a * (1 - self.cloth / 255)
        dirt = self.dirt(f)
        return a if dirt is None else a * (1 - dirt[1]) + dirt[0] * dirt[1]


LOOKS = dict(tv=Tv, projector=Projector, paper=Paper, plain=Plain)


# -------------------------------------------------------------------- laying it in
def fitted(w, h, wide, high, fit, focus):
    """The matrix from a sheet wide x high to a clip w x h: which part of the clip is seen."""
    kx, ky = w / wide, h / high
    if fit != "stretch":
        kx = ky = (min if fit == "cover" else max)(kx, ky)
    fx, fy = focus if fit == "cover" else (.5, .5)
    return np.array([[kx, 0, (w - wide * kx) * fx + kx / 2 - .5], [0, ky, (h - high * ky) * fy + ky / 2 - .5]], "f8")


class Screen:
    """One drawn screen during a whole strip. lay(frame, picture of the clip, quad, f) gives the finished frame."""

    def __init__(self, quads, w, h, look="tv", fit="cover", focus=(.5, .5), grain=1., bare=False):
        self.w, self.h, self.fit, self.focus, self.grain, self.beyond = w, h, fit, focus, grain, LOOKS[look].beyond * w / FIELD[0]
        far = lambda a, b: float(np.linalg.norm(a - b))
        a, b = np.max([((far(q[1], q[0]) + far(q[2], q[3])) / 2, (far(q[3], q[0]) + far(q[2], q[1])) / 2) for q in quads if q is not None], 0)      # as large as it gets while the camera moves
        k = 2. if a < 500 else 1.5 if a < 900 else 1.25        # the sheet is finer than what one sees of it: then nothing sparkles when the camera moves
        self.sw, self.sh = max(16, round(a * k)), max(16, round(b * k))
        self.look, self.make = None, lambda under: LOOKS[look](self.sw, self.sh, k * w / FIELD[0], bare, under)
        self.flat = np.array([[0, 0], [self.sw, 0], [self.sw, self.sh], [0, self.sh]], "f4")

    def wide(self, q):
        """How much smaller a clip may be read, so that it has about the points of the sheet."""
        m = fitted(q["w"], q["h"], self.sw, self.sh, self.fit, self.focus)
        return 1.15 / min(m[0, 0], m[1, 1])

    def lay(self, frame, clip, quad, f, front=None, ground=None):
        """front: 0 to 1, how much of each point is hidden by what stands before the screen. ground: colour of the painted screen."""
        if self.beyond:
            quad = quad + np.sign(quad - quad.mean(0)) * self.beyond
        x0, y0 = np.maximum(np.floor(quad.min(0)).astype(int) - 4, 0)
        x1, y1 = np.minimum(np.ceil(quad.max(0)).astype(int) + 4, (self.w, self.h))
        if x1 - x0 < 2 or y1 - y0 < 2:
            return frame
        old = frame[y0:y1, x0:x1].astype("f4")
        # a pixel is a little square with its middle at .5: the corners of the sheet lie on the corners of the quad, not on the middles of pixels
        half = np.array([[1, 0, .5], [0, 1, .5], [0, 0, 1]])
        m = np.linalg.inv(half) @ cv2.getPerspectiveTransform(self.flat, (quad - (x0, y0)).astype("f4")) @ half
        size, sheet_size = (int(x1 - x0), int(y1 - y0)), (self.sw, self.sh)
        if self.look is None:
            empty = old if front is None or ground is None else np.where(cv2.dilate(front[y0:y1, x0:x1], np.ones((3, 3), "u1"))[..., None] > .02, ground, old).astype("f4")
            self.look = self.make(cv2.warpPerspective(empty, np.linalg.inv(m), sheet_size, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE))
        if self.look.casts and not self.look.bare:
            frame = self.shadow(frame, quad + np.linalg.norm(quad[1] - quad[0]) * self.look.casts * np.array([1., 1.1]), front)
            old = frame[y0:y1, x0:x1].astype("f4")
        a = fitted(clip.shape[1], clip.shape[0], self.sw, self.sh, self.fit, self.focus)
        dx, dy = self.look.shift(f)
        a[:, 2] += (a[:, 0] * dx + a[:, 1] * dy) * self.look.p
        sheet = cv2.warpAffine(clip, a, sheet_size, flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_CONSTANT if self.fit == "contain" else cv2.BORDER_REPLICATE, borderValue=(8, 8, 10))
        new = cv2.warpPerspective(self.look.picture(sheet, f).astype("f4"), m, size, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        mask = np.clip(cv2.warpPerspective(self.look.mask.astype("f4"), m, size, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0), 0, 1).reshape(size[1], size[0], 1)
        if self.grain:                                         # the tooth of the sheet goes on through the clip exactly where it is in the rest of the frame
            y = new @ LUMA
            new += (pen._sheet(self.w, self.h)[y0:y1, x0:x1] * np.interp(y, (0, 45, 130, 205, 255), (.3, 1, 1, .5, .4)).astype("f4") * self.grain)[..., None]
        if front is not None:                                  # whoever stands before it has a soft outline, and in it some of the painted screen: that is exchanged for the clip
            a = front[y0:y1, x0:x1, None].astype("f4")
            if ground is None:
                mask = mask * (1 - a)
            else:
                new = np.clip(old - (1 - a) * ground, 0, 255 * a) * (a > .015) + (1 - a) * new
                mask = np.where(a > .985, 0, mask)
        out = frame.copy()
        out[y0:y1, x0:x1] = np.clip(old * (1 - mask) + new * mask + .5, 0, 255).astype("u1")
        return out

    def shadow(self, frame, quad, front):
        m = np.zeros((self.h, self.w), "u1")
        cv2.fillConvexPoly(m, np.round(quad * 16).astype("i4"), 255, cv2.LINE_AA, 4)
        x, y, w, h = cv2.boundingRect(m)
        at = np.s_[y:y + h, x:x + w]
        m = m[at].astype("f4") / 255 * .45
        if front is not None:
            m *= 1 - front[at]
        out = frame.copy()
        out[at] = np.clip(frame[at] * (1 - m[..., None]) + np.array([int(pen.hexa("night")[i:i + 2], 16) for i in (0, 2, 4)], "f4") * m[..., None] + .5, 0, 255).astype("u1")
        return out


def _hides(im):
    """A picture of what stands in front: its alpha if it has one, or how white it is."""
    return (im[..., 3] if im.shape[2] == 4 and im[..., 3].min() < 250 else im[..., :3].max(2)).astype("f4") / 255


def _covered(front, quad, w, h):
    """How much of the edge of the screen lies behind something painted."""
    t = np.linspace(0, 1, 60, endpoint=False)[:, None]
    p = np.vstack([quad[i] * (1 - t) + quad[(i + 1) % 4] * t for i in range(4)])
    inwards = p + (quad.mean(0) - p) / np.maximum(1, np.linalg.norm(quad.mean(0) - p, axis=1, keepdims=True)) * 1.5
    x, y = np.round(inwards).astype(int).T
    ok = (x >= 0) & (y >= 0) & (x < w) & (y < h)
    return float((front[y[ok], x[ok]] > .5).mean()) if ok.any() else 1.


class Painted:
    """One painted picture of a shot, read like a printed strip of which only this one is asked for."""

    def __init__(self, n, fps, at, rgb):
        self.at, self.rgb, self.told = at, rgb, dict(w=rgb.shape[1], h=rgb.shape[0], n=n, fps=fps)


def lay(strip, clip, out, quad, start=0, clip_from=0., look="tv", mask=None, until=None, after="hold", each=1, fit="cover", focus=(.5, .5), grain=None, bare=None, stills=None, fronts=None, home=None):
    """The whole job, with the words of the head of this file. clip: see cues. fronts(f): what stands before the screen in picture f, 0 to 1."""
    one = isinstance(strip, Painted)
    A = strip.told if one else about(strip)
    w, h, n = A["w"], A["h"], A["n"]
    quads = [None if q is None else q * (w / FIELD[0]) for q in corners(quad, n)]
    end = n if until is None else min(n, until)
    if after not in ("hold", "loop", "off"):
        raise SystemExit(f"after: hold, loop or off, not {after!r}")
    reel = Reel(cues(clip, start, clip_from, home), end, after, each)
    start = reel.line[0]["at"]
    film = M = held = screen = None
    if mask:
        M = about(mask)
        film = pictures(mask, size=(w, h), alpha=M["alpha"])
        held = _hides(next(film)) if M["still"] else None
        film = itertools.islice(film, strip.at, None) if one and held is None else film
    want = None if stills is None else sorted({min(n - 1, max(0, int(v))) for v in stills})
    shown, ground, laid = [], None, 0
    sink = None if want is not None else Strip(out, w, h, A["fps"])
    try:
        for f, frame in [(strip.at, strip.rgb)] if one else enumerate(pictures(strip, last=want[-1] if want else None)):
            front = held if held is not None else _hides(next(film)) if film else None
            on = quads[f] is not None and start <= f < end
            if on and (want is None or f in want):
                front = fronts(f) if fronts is not None else front
                if front is not None and ground is None:       # the colour of the painted screen, where nobody stands before it
                    area = cv2.fillConvexPoly(np.zeros((h, w), "u1"), np.round(quads[f]).astype("i4"), 1) > 0
                    free = area & (front < .02)
                    ground = np.median(frame[free], 0).astype("f4") if free.sum() > 200 else None
                if screen is None:
                    hidden = front is not None and _covered(front, quads[f], w, h) > .7
                    screen = Screen(quads, w, h, look, fit, focus, S.grain if grain is None else grain, hidden if bare is None else bare)
                    reel.wide = screen.wide
                new = reel.picture(f)
                if new is not None:
                    frame = screen.lay(frame, new, quads[f], f, front, ground)
                    laid += 1
            if want is None:
                sink.put(frame)
            elif f in want:
                shown.append((f, frame))
    except BaseException:
        if sink:
            sink.p.kill()
            sink.__exit__(True)
        raise
    if one:
        return shown[0][1]
    for told in reel.unseen():
        print(told)
    if want is not None:
        cols = 1 if len(shown) == 1 else 2
        cells = []
        for f, im in shown:
            im = cv2.resize(im, (round(w / cols), round(h / cols)), interpolation=cv2.INTER_AREA) if cols > 1 else im.copy()
            for ink, thick in (((0, 0, 0), 5), ((255, 255, 255), 2)):
                cv2.putText(im, str(f), (14, 34), 0, .9, ink, thick)
            cells.append(im)
        cells += [np.zeros_like(cells[0])] * (-len(cells) % cols)
        cv2.imwrite(str(out), np.vstack([np.hstack(cells[i:i + cols]) for i in range(0, len(cells), cols)])[..., ::-1])
        print(f"{out}: pictures {', '.join(str(f) for f, _ in shown)} of {n}")
        return
    sink.__exit__(None)
    if about(out)["n"] != n:
        raise SystemExit(f"{out} has {about(out)['n']} pictures, the strip has {n}")
    print(f"{out}: {n} pictures, on {laid} of them {reel.names()} ({look})")


# -------------------------------------------------------------------- a shot of the film machine
def of_shot(home, name, clip, wide=1920, **more):
    """The clip in a printed shot of a film folder."""
    from night.film import Film
    film = Film(home)
    return into(film, film.shot(name), clip, wide, **more)


def into(film, shot, clip, wide=1920, screen=None, layer=None, out=None, single=None, **more):
    """The clip in a printed shot: camera, screen and everything before it come from the film machine. out: only with stills=[...], a sheet.
    single: the number of one picture. It is painted, gets its clip and comes back as numbers (h, w, 3). Nothing has to be printed for it.
    The film machine itself can call this at the end of print_shot. A second run begins with the bare strip."""
    from night.drawing import open_code
    home, name, strip = film.home, shot.name, film.strip(shot, wide)
    if single is None and not strip.exists():
        raise SystemExit(f"shot {name} is not printed yet: {strip} is missing. First: night.py print {home} {name}")
    note = dict(clip=_told(cues(clip, more.pop("start", 0), more.pop("clip_from", 0.), home), home), screen=None if screen is None else np.ravel(screen).tolist(), layer=layer, **more)
    if note.get("mask"):
        note["mask"] = more["mask"] = str(Path(note["mask"]).resolve())
    clip, more["home"] = note["clip"], home
    shot.arrange(wide / film.w)
    place = shot.place
    code = open_code(place.file, film.home) if place.file and place.file.suffix == ".py" else None
    screen = screen if screen is not None else getattr(code, "SCREEN", place.told.get("screen"))
    layer = layer or getattr(code, "SCREEN_LAYER", place.told.get("screen_layer")) or place.layers[place.last_far][0]
    if screen is None:
        raise SystemExit(f"place {place.name} does not say where its screen is: SCREEN = (x0, y0, x1, y1, x2, y2, x3, y3) in points of the painting, or --quad")
    if layer not in place.away:
        raise SystemExit(f"place {place.name} has no layer {layer!r}. It has: {', '.join(n for n, _ in place.layers)}")
    if np.size(screen) != 8:
        raise SystemExit(f"place {place.name}: SCREEN has four corners, eight numbers. It has {np.size(screen)}")
    quads = [q * (FIELD[0] / film.w) for q in through_camera(shot, screen, place.away[layer])]
    order = [n for n, _ in place.layers].index(layer) * 10     # the film machine paints in this order: a layer every ten steps, people and things between them
    items = [q for q in shot.items if q.order > order]
    last = [None, None]

    def fronts(f):
        k = (round(shot.camera.u(f), 5) if shot.camera.moves else 0,) + tuple(q.key(f) for q in items)
        if k != last[0]:
            last[:] = k, shot.picture(f, wide / film.w, only=items).toarray()[..., 3].astype("f4") / 255
        return last[1]
    more.update(fronts=fronts if items else None, grain=film.paper if more.get("grain") is None else more["grain"])
    if single is not None:
        rgb = np.ascontiguousarray(shot.picture(single, wide / film.w).toarray(colorType=sk.ColorType.kRGBA_8888_ColorType)[..., :3])
        return lay(Painted(shot.n, film.fps, single, rgb), clip, None, quads, **{**more, "stills": [single]})
    if more.get("stills") is not None:
        bare = strip.parent / "bare" / strip.name
        return lay(bare if _ours(strip, bare) else strip, clip, out, quads, **more)
    bare = strip.parent / "bare" / strip.name                  # a second run begins with the bare strip, unless the shot was printed again in the meantime
    if not _ours(strip, bare):
        bare.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(strip, bare)
    lay(bare, clip, strip, quads, **more)
    bare.with_suffix(".txt").write_text(_mark(strip))
    if "clip" in shot.row:                                     # the row of the shot says it, and the film machine does it at every print: nothing to remember
        bare.with_suffix(".json").unlink(missing_ok=True)
    else:
        bare.with_suffix(".json").write_text(json.dumps(note, indent=1), encoding="utf-8")


def again(home):
    """Every clip that was laid into a shot of this film, once more where the shot was printed anew in the meantime."""
    from night.film import Film
    film, kept, gone = Film(home), [], []
    for note in sorted((film.out / "strips" / "bare").glob("*.json")):
        name, wide = note.stem.rsplit("_", 1)
        strip = note.parent.parent / f"{note.stem}.mp4"
        if name not in [s.name for s in film.shots] or not strip.exists():
            print(f"{name}: there is no such shot any more, or it is not printed in {wide}. Nothing done")
        elif _ours(strip, note.with_suffix(".mp4")):
            kept.append(name)
        else:
            into(film, film.shot(name), wide=int(wide), **json.loads(note.read_text(encoding="utf-8")))
            gone.append(name)
    print(f"the clip was missing and is in again: {', '.join(gone) or 'nowhere'}. Still in: {', '.join(kept) or 'nowhere'}")


def _mark(file):
    return f"{file.stat().st_size} {file.stat().st_mtime_ns}"


def _ours(strip, bare):
    """Is this strip one that already has its clip? Then the bare one is beside it."""
    note = bare.with_suffix(".txt")
    return bare.exists() and note.exists() and note.read_text() == _mark(strip)


def main(words):
    p = argparse.ArgumentParser(prog="screen.py", usage="screen.py --film FILM --shot NAME CLIP.mp4 ...   or   screen.py --film FILM   or   screen.py STRIP.mp4 CLIP.mp4 OUT.mp4 --quad ...", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("files", nargs="*", help=argparse.SUPPRESS)
    for name, kind in (("quad", str), ("film", str), ("shot", str), ("layer", str), ("start", int), ("clip-from", float), ("until", int), ("after", str), ("each", int), ("look", str), ("mask", str), ("fit", str), ("focus", str), ("grain", float), ("stills", str), ("wide", int)):
        p.add_argument(f"--{name}", type=kind, help=argparse.SUPPRESS, **(dict(choices=tuple(LOOKS)) if name == "look" else dict(choices=("hold", "loop", "off")) if name == "after" else dict(choices=("cover", "contain", "stretch")) if name == "fit" else {}))
    p.add_argument("--bare", action="store_true", default=None, help=argparse.SUPPRESS)
    a = vars(p.parse_args(words))
    files, shot, film, quad, layer, wide = (a.pop(k) for k in ("files", "shot", "film", "quad", "layer", "wide"))
    more = {k: v for k, v in a.items() if v is not None}
    if "focus" in more:
        more["focus"] = tuple(float(v) for v in more["focus"].split(","))
    if "stills" in more:
        more["stills"] = [int(v) for v in more["stills"].split(",")]
    home = Path(film or ".").resolve()
    home = next((q for q in (home, *home.parents) if (q / "film.json").exists()), home)
    if film is not None and shot is None and not files:
        return again(home)
    if shot is not None:
        if len(files) != (2 if "stills" in more else 1):
            p.error("--shot NAME CLIP.mp4, or to look first: --shot NAME CLIP.mp4 SHEET.png --stills 0,40,80")
        return of_shot(home, shot, files[0], wide or 1920, screen=None if quad is None else corners(quad, 1)[0], layer=layer, out=files[1] if len(files) > 1 else None, **more)
    if len(files) != 3 or quad is None:
        p.error("STRIP.mp4 CLIP.mp4 OUT.mp4 --quad x0,y0,x1,y1,x2,y2,x3,y3   or   --shot NAME CLIP.mp4")
    return lay(files[0], files[1], files[2], quad, **more)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
