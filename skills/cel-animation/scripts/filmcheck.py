#!/usr/bin/env python3
"""filmcheck: look at a finished animated film. It reads pictures and sound only, so any drawing program will do.

  filmcheck.py all     SOURCE OUTDIR            every check below once, but not focus; the pictures you need, and a form to fill in (up to 5 minutes of film)

  filmcheck.py sheet   SOURCE OUT.jpg FRAMES [w=480 cols=4 rows=6 box=x,y,w,h every=N shots=LIST.csv]
  filmcheck.py drawings SOURCE [SHOTS.csv] OUT.jpg [from=N to=N least=1.0 w=400 cols=6 rows=6 only=CHANGED.csv]
  filmcheck.py pair    A B OUT.jpg FRAMES [offset=0 w=480 cols=4 box=x,y,w,h]
  filmcheck.py shots   SOURCE OUT.csv
  filmcheck.py joins   SOURCE SHOTS.csv OUT.jpg [w=300 cols=3]
  filmcheck.py pops    SOURCE [SHOTS.csv] OUT.csv OUT.jpg [top=16]
  filmcheck.py steps   SOURCE [SHOTS.csv] OUT.csv OUT.jpg [top=24 still=8 from=N to=N old=OUT-OF-THE-LAST-VERSION.csv]
  filmcheck.py slides  SOURCE [SHOTS.csv] OUT.csv OUT.jpg [top=12]
  filmcheck.py stiff   SOURCE [SHOTS.csv] OUT.csv OUT.jpg [top=12 from=N to=N]
  filmcheck.py life    SOURCE [SHOTS.csv] OUT.jpg [w=480 cols=4 rows=5]
  filmcheck.py flicker SOURCE [SHOTS.csv] [top=8 out=OUT.csv]
  filmcheck.py focus   SOURCE [SHOTS.csv] OUT.csv OUT.jpg [top=12 box=x,y,w,h from=N to=N]      by itself, on the print: a minute for each minute of film
  filmcheck.py holds   SOURCE [SHOTS.csv] [min=2.0]
  filmcheck.py accents SOUND [LINES.csv] [OUT.csv] [fps=24 from=N to=N]
  filmcheck.py movie   FILE [frames=N fps=24 size=1920x1080 loud=-14 peak=-1 captions=yes sound=no]
  filmcheck.py same    FILE PART [PART ...]
  filmcheck.py changed OLD NEW [SHOTS.csv] OUT.csv OUT.jpg [top=24 from=N to=N offset=0]
  filmcheck.py changed OLD NEW OUT.csv OUT.jpg near=yes [top=8 from=N to=N offset=0]      one shot after a repair, picture by picture
  filmcheck.py blind   SOURCE OUTDIR FRAMES [w= box=x,y,w,h key=FILE.csv shuffle=yes]
  filmcheck.py first   SOURCE OUTDIR [words=FILM.srt|WORDS.csv about="scene 3 of 7" ask=MINE.txt shots=LIST.csv every=N from=N to=N w=470 cols=4 rows=5 key=FILE.md]

SOURCE  a movie file, or a folder of numbered pictures (0001.png ...). Folders count as 24 pictures a second; say fps=25 if not.
FRAMES  numbers and ranges, e.g.  120 130-160 200-400/10   (a-b/step, last one included)  or  all
        Movies count from 0. Folders use the numbers in the file names.
SOUND   a movie or a sound file, best with the voices alone. LINES.csv has the columns first,stop and, if you like, text.
LIST    what 'shots' writes, or a list made by hand: a csv with the columns first,stop (stop = the frame after the last one).

Every command ends with 0 = nothing found, 1 = something to look at, 2 = it could not run.
"""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import csv
import io
import json
import os
import re
import subprocess
import sys
import tempfile
from bisect import bisect_left, bisect_right
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
from fractions import Fraction
from pathlib import Path

try:
    import cv2
    import numpy as np
except ImportError as e:
    print(f"CANNOT RUN: this Python has no '{e.name}'. Use a Python that has numpy and opencv (package opencv-python-headless).")
    raise SystemExit(2)

cv2.setNumThreads(1)                                           # these pictures are small; more threads only wait for each other
FF, FP = os.environ.get("FFMPEG", "ffmpeg"), os.environ.get("FFPROBE", "ffprobe")
PICTURES = (".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff", ".bmp")
DARK, GOLD, RED = (20, 16, 20), (140, 230, 255), (70, 70, 255)


def stop(text):
    """The question could not be answered at all."""
    print("CANNOT RUN: " + text)
    raise SystemExit(2)


def run(cmd, **kw):
    try:
        return subprocess.run([str(c) for c in cmd], capture_output=True, stdin=subprocess.DEVNULL, **kw)
    except FileNotFoundError:
        stop(f"the program '{cmd[0]}' is not installed or not on the path.")


# ------------------------------------------------------------------ reading a film
class Source:
    """A movie or a folder of numbered pictures. read() gives every picture in order; grab() gives a few exact ones."""

    def __init__(s, path, fps=None):
        s.path, s.notes = Path(path), []
        if s.path.is_dir():
            s._folder(fps)
        elif s.path.is_file():
            s._movie()
        else:
            stop(f"there is no file or folder '{path}'.")

    def _folder(s, fps):
        s.kind, groups = "folder", {}
        for p in s.path.iterdir():
            m = re.fullmatch(r"(.*?)(\d+)", p.stem)
            if m and p.suffix.lower() in PICTURES and not p.name.startswith("."):
                groups.setdefault((m[1], p.suffix.lower()), {})[int(m[2])] = p
        if not groups:
            stop(f"no numbered pictures ({', '.join(x[1:] for x in PICTURES)}) in the folder '{s.path.name}'.")
        key = max(groups, key=lambda k: len(groups[k]))
        s.files = dict(sorted(groups[key].items()))
        if len(groups) > 1:
            s.notes.append(f"the folder holds {len(groups)} different series; only the longest is read ('{key[0]}...{key[1]}', {len(s.files)} pictures)")
        s.numbers = list(s.files)
        gaps = np.diff(s.numbers)
        s.missing = []
        if len(gaps) and gaps.max() > 1:
            if gaps.min() == gaps.max():
                s.notes.append(f"the pictures are numbered in steps of {gaps[0]}")
            else:
                s.missing = sorted(set(range(s.numbers[0], s.numbers[-1] + 1)) - set(s.numbers))
                s.notes.append(f"PICTURES ARE MISSING in the folder: {brief(s.missing)}")
        s.fps = Fraction(str(fps or 24))
        im = load(s.files[s.numbers[0]])
        s.h, s.w = im.shape[:2]
        s.count = len(s.numbers)

    def _movie(s):
        s.kind = "movie"
        r = run([FP, "-v", "error", "-show_streams", "-show_format", "-show_chapters", "-of", "json", s.path], text=True)
        try:
            s.info = json.loads(r.stdout)
            v = next(x for x in s.info["streams"] if x["codec_type"] == "video" and not x.get("disposition", {}).get("attached_pic"))
        except (ValueError, KeyError, StopIteration):
            stop(f"'{s.path.name}' cannot be read as a movie. {last(r.stderr)}")
        s.video = v
        turn = next((abs(int(d["rotation"])) for d in v.get("side_data_list", []) if "rotation" in d), 0)
        s.w, s.h = (v["height"], v["width"]) if turn % 180 == 90 else (v["width"], v["height"])
        rate = lambda k: Fraction(v.get(k, "0/1")) if not v.get(k, "0/0").endswith("/0") else Fraction(0)
        real, mean = rate("r_frame_rate"), rate("avg_frame_rate")
        s.fps = mean or real or Fraction(24)
        s.steady = bool(real and mean and abs(real / mean - 1) < 1e-3)
        s.late = float(v.get("start_time", 0) or 0) - float(s.info["format"].get("start_time", 0) or 0)
        if not s.steady:
            s.notes.append("the frame times are uneven; frame numbers here count the pictures, not the clock")
        n = v.get("nb_frames")
        if not n:
            n = run([FP, "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", s.path], text=True).stdout.strip().strip(",") or 0
        s.count = int(n)
        s.numbers = range(s.count)

    def size(s, w, box=None):
        bw, bh = box[2:] if box else (s.w, s.h)
        return int(w), max(2, round(int(w) * bh / bw))

    def check_box(s, box):
        if box and (len(box) != 4 or min(box) < 0 or min(box[2:]) < 2 or box[0] + box[2] > s.w or box[1] + box[3] > s.h):
            stop(f"box={','.join(map(str, box))} does not fit. The picture is {s.w} wide and {s.h} high; box is left,top,width,height in those pixels.")

    def _pipe(s, w, h, start=0, only=None, box=None):
        """Pictures from frame `start` on (movie). only: offsets from start that are wanted."""
        vf = []
        if only is not None:
            vf.append("select='" + "+".join(f"eq(n\\,{i})" for i in only) + "'")
        if box:
            vf.append(f"crop={box[2]}:{box[3]}:{box[0]}:{box[1]}:exact=1")
        vf.append(f"scale={w}:{h}:flags={'area' if w <= (box[2] if box else s.w) else 'bicubic'},setsar=1,format=bgr24")
        seek = ["-ss", f"{(start - .5) / float(s.fps) + s.late:.6f}"] if start else []
        cmd = [FF, "-nostdin", "-v", "error", "-threads", "3", *seek, "-i", str(s.path), "-map", "0:v:0", "-vf", ",".join(vf), "-fps_mode", "passthrough"]
        cmd += (["-frames:v", str(len(only))] if only is not None else []) + ["-f", "rawvideo", "-"]
        try:
            p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, bufsize=w * h * 3 * 2)
        except FileNotFoundError:
            stop(f"the program '{FF}' is not installed or not on the path.")
        try:
            while True:
                b = p.stdout.read(w * h * 3)
                if len(b) < w * h * 3:
                    break
                yield np.frombuffer(b, np.uint8).reshape(h, w, 3)
        finally:
            p.stdout.close()
            p.terminate()
            p.wait()

    def read(s, w, h=None, start=None, end=None):
        """Every picture, small: (number, picture). start, end: only the numbers from start to end - 1."""
        h = h or s.size(w)[1]
        if s.kind == "movie":
            for n, im in enumerate(s._pipe(w, h, start or 0), start or 0):
                if end is not None and n >= end:
                    return
                yield n, im
            return

        def one(n):
            return n, fit(load(s.files[n]), w, h)
        with ThreadPoolExecutor(2) as pool:                    # a short queue, so that a long film does not fill the memory
            q = deque()
            for n in s.numbers:
                if start is not None and n < start or end is not None and n >= end:
                    continue
                q.append(pool.submit(one, n))
                if len(q) > 6:
                    yield q.popleft().result()
            while q:
                yield q.popleft().result()

    def grab(s, frames, w, box=None):
        """A few exact pictures: {number: picture}. Numbers that do not exist are left out."""
        w, h = s.size(w, box)
        want = sorted(f for f in set(frames) if (f in s.files if s.kind == "folder" else 0 <= f < s.count))
        if s.kind == "folder":
            cut = lambda a: a[box[1]:box[1] + box[3], box[0]:box[0] + box[2]] if box else a
            with ThreadPoolExecutor(2) as pool:
                return dict(pool.map(lambda f: (f, fit(cut(load(s.files[f])), w, h)), want))
        runs = []
        for f in want:
            if runs and f - runs[-1][-1] <= 40 and len(runs[-1]) < 60 or runs and not s.steady:
                runs[-1].append(f)
            else:
                runs.append([f])

        def go(r):
            a = r[0] if s.steady else 0
            return list(zip(r, s._pipe(w, h, a, [f - a for f in r], box)))
        with ThreadPoolExecutor(2) as pool:
            return {f: im for r in pool.map(go, runs) for f, im in r}


def packets(movie, stream="v:0"):
    """[(is it a key picture, fingerprint)] of the packed pictures of a movie in the order in which they are seen ("a:0": of its sounds). Nothing is decoded: half a second for a quarter of an hour"""
    r = run([FP, "-v", "error", "-select_streams", stream, "-show_packets", "-show_data_hash", "md5", "-show_entries", "packet=pts,flags,data_hash", "-of", "csv=p=0", movie], text=True).stdout
    try:
        P = sorted((int(q[0]), "K" in q[1], q[2]) for q in (x.split(",") for x in r.splitlines()) if len(q) >= 3)
    except ValueError:
        return []
    return [(k, m) for _, k, m in P]


def load(p):
    """A picture file as 8-bit colour. See-through parts are laid on white."""
    a = cv2.imread(str(p), cv2.IMREAD_UNCHANGED)
    if a is None:
        stop(f"the picture '{Path(p).name}' cannot be opened.")
    if a.dtype != np.uint8:
        a = (a / 257).astype(np.uint8) if a.dtype == np.uint16 else np.clip(a * 255, 0, 255).astype(np.uint8)
    if a.ndim == 2:
        a = cv2.cvtColor(a, cv2.COLOR_GRAY2BGR)
    if a.shape[2] == 4:
        k = a[..., 3:].astype(np.float32) / 255
        a = (a[..., :3] * k + 255 * (1 - k)).astype(np.uint8)
    return a


def fit(a, w, h):
    return a if a.shape[:2] == (h, w) else cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA if w <= a.shape[1] else cv2.INTER_CUBIC)


def last(t):
    t = (t or "").strip().splitlines()
    return t[-1][:160] if t else ""


def brief(ns, most=8):
    """5, 7-9, 12 ... """
    out = []
    for n in ns:
        if out and n == out[-1][1] + 1:
            out[-1][1] = n
        else:
            out.append([n, n])
    t = ", ".join(str(a) if a == b else f"{a}-{b}" for a, b in out[:most])
    return t + (f" and {len(out) - most} more places" if len(out) > most else "")


def clock(s, f):
    """The time of frame f, counted from the first picture."""
    t = (f - s.numbers[0]) / float(s.fps)
    return f"{int(t // 60)}:{t % 60:04.1f}"


# ------------------------------------------------------------------ the command line
def options(args, known):
    pos, opt = [], {}
    for a in args:
        m = re.fullmatch(r"-{0,2}([a-z]+)=(.*)", a)
        if m and not Path(a).exists():
            if m[1] not in known:
                stop(f"there is no option '{m[1]}='. Options here: {', '.join(k + '=' for k in known) or 'none'}.")
            opt[m[1]] = m[2]
        elif a.startswith("--"):
            stop(f"write options as name=value, for example cols=4, not '{a}'.")
        else:
            pos.append(a)
    return pos, opt


def number(opt, k, default, kind=float):
    try:
        return kind(opt.get(k, default))
    except ValueError:
        stop(f"{k}= needs a number, not '{opt[k]}'.")


def get_box(opt):
    if "box" not in opt:
        return None
    try:
        return [int(v) for v in opt["box"].split(",")]
    except ValueError:
        stop("box= needs four whole numbers: left,top,width,height.")


def frames_of(tokens, src, every=0):
    """The numbers behind '120 130-160/5 all'."""
    out = []
    for t in (x for a in tokens for x in a.split(",") if x):
        m = re.fullmatch(r"(\d+)(?:-(\d+))?(?:/(\d+))?", t)
        if t == "all" or re.fullmatch(r"all/\d+", t):
            out += list(src.numbers)[::int(t[4:] or 1) if "/" in t else every or 1]
        elif m:
            a, b = int(m[1]), int(m[2] or m[1])
            if b < a:
                stop(f"'{t}' runs backwards.")
            out += range(a, b + 1, int(m[3] or 0) or every or 1)
        else:
            stop(f"'{t}' is not a frame number or a range like 130-160/5.")
    return out


def out_file(path, *ext):
    p = Path(path)
    if p.suffix.lower() not in ext:
        stop(f"'{path}' should end in {' or '.join(ext)}. Look at the order of the words in the command.")
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def tell(found, line, rows=(), blind="", src=None, more=()):
    """The answer, in the same shape every time. Returns the exit code."""
    gone = brief(src.missing) if src and getattr(src, "missing", None) else ""
    if gone and not found:
        line = f"pictures are missing in the folder: {gone}. Apart from that: {line}"
    print(("LOOK: " if found or gone else "OK: ") + line)
    for r in rows:
        print("  " + r)
    for r in more:
        print(r)
    for n in (src.notes if src else ()):
        print("Note: " + n + ".")
    if blind:
        print("This cannot tell: " + blind)
    return 1 if found or gone else 0


# ------------------------------------------------------------------ pictures side by side
def label(im, text, color=GOLD, at=(0, 0)):
    k = .55 if im.shape[1] >= 260 else .42
    (tw, th), _ = cv2.getTextSize(text, 0, k, 1)
    x, y = at
    cv2.rectangle(im, (x, y), (x + tw + 9, y + th + 9), DARK, -1)
    cv2.putText(im, text, (x + 4, y + th + 4), 0, k, color, 1, cv2.LINE_AA)
    return im


def tiles(cells, cols):
    """One picture out of many of the same size."""
    cells = [cv2.copyMakeBorder(c, 0, 4, 0, 4, cv2.BORDER_CONSTANT, value=DARK) for c in cells]
    while len(cells) % cols:
        cells.append(np.full_like(cells[0], 20))
    return np.vstack([np.hstack(cells[i:i + cols]) for i in range(0, len(cells), cols)])


def write(path, im):
    if max(im.shape[:2]) > 16000:
        stop("the sheet would be too large. Ask for fewer pictures, or make them smaller with w=.")
    if not cv2.imwrite(str(path), im, [cv2.IMWRITE_JPEG_QUALITY, 90]):
        stop(f"cannot write '{path}'.")


def pages(out, cells, cols, rows):
    """Writes OUT.jpg, or OUT-1.jpg, OUT-2.jpg ... when there are too many pictures for one sheet."""
    k, names = cols * rows, []
    for i in range(0, len(cells), k):
        p = out if len(cells) <= k else out.with_name(f"{out.stem}-{i // k + 1}{out.suffix}")
        write(p, tiles(cells[i:i + k], cols))
        names.append(p)
    return names


def files(ps):
    return str(ps[0]) if len(ps) == 1 else f"{ps[0]} to {ps[-1].name} ({len(ps)} sheets)"


def sheet(args):
    pos, opt = options(args, ("w", "cols", "rows", "box", "every", "shots", "fps"))
    if len(pos) < 2:
        stop("sheet needs: SOURCE OUT.jpg FRAMES")
    src, out, box = Source(pos[0], opt.get("fps")), out_file(pos[1], ".jpg", ".jpeg", ".png"), get_box(opt)
    src.check_box(box)
    every, names = number(opt, "every", 0, int), {}
    F = frames_of(pos[2:], src, every)
    if "shots" in opt:
        L = read_shots(opt["shots"], src)
        if not F:
            F = [(a + b) // 2 for a, b, _ in L]
        names = {f: next((n for a, b, n in L if a <= f < b), "") for f in F}
    if not F:
        F = list(src.numbers)[::every] if every else stop("say which frames: numbers like 120 130-160/5, or every=24 for the whole film.")
    if len(F) > 480:
        stop(f"that would be {len(F)} pictures. At most 480; take a larger step, for example {pos[2] if len(pos) > 2 else 'all'}/{len(F) // 200 + 1}.")
    cols = number(opt, "cols", min(4, len(F)), int)
    w = number(opt, "w", 480, int)
    got = src.grab(F, w, box)
    w, h = src.size(w, box)
    cells = []
    for f in F:
        im = got[f].copy() if f in got else np.full((h, w, 3), 60, np.uint8)
        cells.append(label(im, f"{f}" + (f"  shot {names[f]}" if names.get(f) else "") + ("" if f in got else "  no such frame")))
    ps = pages(out, cells, cols, number(opt, "rows", 6, int))
    gone = [f for f in F if f not in got]
    return tell(gone, f"{len(F) - len(gone)} pictures on {files(ps)}." + (f" {len(gone)} frames do not exist: {brief(gone)}. The film has {src.numbers[0]} to {src.numbers[-1]}." if gone else ""), src=src,
                blind="anything between the frames shown. A hand can jump there." if len(F) > 1 and min(np.diff(sorted(set(F))), default=1) > 2 else "")


def drawings(args):
    """Every new drawing once, in order, with the time it stays: the way an animator reads a movement."""
    pos, opt = options(args, ("from", "to", "least", "w", "cols", "rows", "shots", "fps", "only"))
    if len(pos) == 3:
        opt["shots"] = pos.pop(1)
    if len(pos) != 2:
        stop("drawings needs: SOURCE [SHOTS.csv] OUT.jpg")
    src, out = Source(pos[0], opt.get("fps")), out_file(pos[1], ".jpg", ".jpeg", ".png")
    w, h = src.size(number(opt, "w", 400, int))
    least, cols, rows = number(opt, "least", 1.) / 100, number(opt, "cols", 6, int), number(opt, "rows", 6, int)
    A, B = (number(opt, k, 0, int) if k in opt else None for k in ("from", "to"))
    spans, firsts = [(A, B)], set()
    if "only" in opt:                                          # a list from 'changed': each changed stretch, with half a second before and after
        if A is not None or B is not None:
            stop("only= brings its own frames; leave out from= and to=.")
        try:
            with open(opt["only"], newline="") as fh:
                L = [{k: int(r[k]) for k in ("first", "stop", "first_changed", "last_changed")} for r in csv.DictReader(fh)]
        except (OSError, KeyError, ValueError):
            stop(f"only= needs the list that 'changed' writes. '{opt['only']}' is not one.")
        if not L:
            stop(f"'{opt['only']}' is empty: no shot has changed, so there is nothing to read.")
        half = round(float(src.fps) / 2)
        spans, firsts = [(max(r["first"], r["first_changed"] - half), min(r["stop"], r["last_changed"] + 1 + half)) for r in L], {r["first"] for r in L}
    kept, T, N, ends = [], [], [], {}
    for a, b in spans:
        old, at = None, 0
        for f, im in src.read(w, h, a, b):
            g = cv2.resize(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), (240, max(2, round(240 * h / w))), interpolation=cv2.INTER_AREA).astype(np.int16)
            d = 1. if old is None else float((np.abs(g - old) > 10).mean())
            if d > .35 or f - at >= 2 and d > least or f - at >= 3 * float(src.fps):      # another picture at once, a new drawing on twos, or a long hold once more
                kept.append((f, cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 90])[1]))
                old, at = g, f
            T.append(thumb(im))
            N.append(f)
        if N:
            ends[len(kept) - 1] = N[-1] + 1
    if not N:
        stop("not one picture could be read.")
    cuts = firsts if firsts else {a for a, _, _ in read_shots(opt["shots"], src)} if "shots" in opt else {N[i] for i, _ in find_cuts(T)} | {N[0]}
    again = {a for a, _ in spans} - cuts if firsts else set()
    names, k = [], cols * rows
    for i in range(0, len(kept), k):
        cells = []
        for j, (f, b) in enumerate(kept[i:i + k], i):
            im, stays = cv2.imdecode(b, 1), (ends[j] if j in ends else kept[j + 1][0]) - f
            label(im, str(f))
            if stays >= 5:
                label(im, f"stays {stays}", (255, 255, 255), (w - (92 if w >= 260 else 74), 0))
            if f in cuts or f in again:
                cv2.rectangle(im, (0, 0), (5, h), RED if f in cuts else (255, 170, 60), -1)
            cells.append(im)
        names.append(out if len(kept) <= k else out.with_name(f"{out.stem}-{i // k + 1:03d}{out.suffix}"))
        write(names[-1], tiles(cells, cols))
    return tell([], f"{len(kept)} drawings in {len(N)} frames, on {files(names)}.",
                [f"Read it like a text. Number on the left: the frame on which the drawing appears; on the right: how many frames it stays, if it is 5 or more; red bar: a new shot" + ("; blue bar: the same shot, but the drawings before it are left out." if again else ".")],
                f"changes smaller than {least * 100:g} per cent of the picture: a mouth in a wide shot, a blink. Take least=0.3 for those. A camera move gives a new picture every second frame.", src)


def pair(args):
    pos, opt = options(args, ("w", "cols", "rows", "box", "offset", "fps"))
    if len(pos) < 4:
        stop("pair needs: A B OUT.jpg FRAMES")
    A, B, out, box = Source(pos[0], opt.get("fps")), Source(pos[1], opt.get("fps")), out_file(pos[2], ".jpg", ".jpeg", ".png"), get_box(opt)
    k = number(opt, "offset", 0, int)
    A.check_box(box)
    F = frames_of(pos[3:], A)
    if len(F) > 120:
        stop(f"that would be {len(F)} pairs. At most 120; take a larger step.")
    w = number(opt, "w", 480, int)
    boxb = box and [round(v * r) for v, r in zip(box, (B.w / A.w, B.h / A.h) * 2)]
    ga, gb, (w, h) = A.grab(F, w, box), B.grab([f + k for f in F], w, boxb), A.size(w, box)
    cells, diff, gone = [], [], []
    for f in F:
        a, b = ga.get(f), gb.get(f + k)
        if a is None or b is None:
            gone.append(f)
        else:
            b = fit(b, w, h)
            d = cv2.absdiff(*(cv2.blur(cv2.cvtColor(x, cv2.COLOR_BGR2GRAY), (5, 5)) for x in (a, b))).max()
            diff.append((int(d), f))
        g = lambda x: np.full((h, w, 3), 60, np.uint8) if x is None else x.copy()
        cells.append(np.vstack([label(g(a), f"A {f}" + (" missing" if a is None else "")), np.full((3, w, 3), 90, np.uint8), label(g(b), f"B {f + k}" + (" missing" if b is None else ""), (200, 255, 170))]))
    ps = pages(out, cells, number(opt, "cols", min(4, len(F)), int), number(opt, "rows", 3, int))
    alike = [f for d, f in diff if d <= 12]
    return tell(gone, f"{len(F) - len(gone)} pairs on {files(ps)}. A is above, B below.", [f"{len(alike)} of them look the same in A and B" + (f": {brief(alike)}" if alike else "")]
                + ([f"missing in one of the two: A {brief(gone)}"] if gone else []), "which of the two is better. It only puts them next to each other.", A)


# ------------------------------------------------------------------ shots
def read_shots(path, src):
    """[(first, stop, name)] from our own list or one made by hand. 'stop' is the frame after the last one."""
    p = Path(path)
    if not p.is_file():
        stop(f"there is no shot list '{path}'.")
    text = p.read_text(encoding="utf-8-sig")
    rows = [r for r in csv.reader(text.splitlines(), delimiter=max(",;\t", key=text.count)) if any(c.strip() for c in r) and not r[0].startswith("#")]
    if not rows:
        stop(f"the shot list '{path}' is empty.")
    low = [c.strip().lower() for c in rows[0]]
    whole = lambda c: bool(re.fullmatch(r"\d+", c.strip()))
    pick = lambda *ks: next((i for k in ks for i, c in enumerate(low) if c == k), next((i for k in ks for i, c in enumerate(low) if c.startswith(k)), None))
    if any(whole(c) for c in rows[0]):                         # no headings: numbers only
        nums = [i for i, c in enumerate(rows[0]) if whole(c)]
        a, b, n, body = (nums[0], nums[1] if len(nums) > 1 else None, None, rows)
        if len(nums) > 2:
            stop(f"the shot list '{path}' needs a first line that names its columns: shot,first,stop")
    else:
        a, b, n, body = pick("first", "in", "start", "from", "begin"), pick("stop", "last", "end", "out", "to"), pick("name", "shot", "title", "heading"), rows[1:]
        if a is None:
            stop(f"the shot list '{path}' needs a column 'first' and a column 'stop'. It has: {', '.join(rows[0])}")
    out = []
    try:
        for i, r in enumerate(body):
            out.append([int(r[a]), int(r[b]) if b is not None and r[b].strip() else None, r[n].strip() if n is not None and n < len(r) else str(i + 1)])
    except (ValueError, IndexError):
        stop(f"line {i + 2} of the shot list '{path}' has no whole frame numbers: {','.join(r)}")
    out.sort(key=lambda r: r[0])
    end = src.numbers[-1] + 1
    touch = [y[0] - x[1] for x, y in zip(out, out[1:]) if x[1] is not None]
    inclusive = sum(t == 1 for t in touch) > sum(t == 0 for t in touch) if touch else b is not None and low[b].startswith("last")
    for i, r in enumerate(out):
        r[1] = (out[i + 1][0] if i + 1 < len(out) else end) if r[1] is None else r[1] + inclusive
    if inclusive:
        src.notes.append("the shot list gives the last frame of every shot, not the stop frame; read that way")
    if out[-1][1] > end or out[0][0] < src.numbers[0]:
        stop(f"the shot list runs from {out[0][0]} to {out[-1][1]}, but the film has the frames {src.numbers[0]} to {end - 1}. Is it the list of another film?")
    if any(x[1] > y[0] for x, y in zip(out, out[1:])) or any(r[1] <= r[0] for r in out):
        stop(f"the shots in '{path}' overlap or are empty.")
    if out[-1][1] < end or out[0][0] > src.numbers[0]:
        src.notes.append(f"the shot list covers {out[0][0]} to {out[-1][1] - 1}; the film has {src.numbers[0]} to {end - 1}")
    return [tuple(r) for r in out]


THUMB = (64, 36)


def thumb(im):
    return cv2.resize(im, THUMB, interpolation=cv2.INTER_AREA)


def alike(a, b):
    """1 = the same lines in the same places, whatever the light; 0 = nothing in common."""
    e = []
    for x in (a, b):
        g = cv2.cvtColor(x, cv2.COLOR_BGR2GRAY).astype(np.float32)
        g -= cv2.GaussianBlur(g, (0, 0), 3)
        e.append(g / (cv2.GaussianBlur(g * g, (0, 0), 5) ** .5 + 2))
    return float((e[0] * e[1]).sum() / ((e[0] ** 2).sum() * (e[1] ** 2).sum() + 1e-6) ** .5)


def find_cuts(T):
    """Places i where picture i belongs to another shot than i-1. T: small pictures in order. -> [(i, sure)]"""
    n = len(T)
    if n < 2:
        return []
    G = np.stack([cv2.GaussianBlur(t, (3, 3), 0) for t in T]).astype(np.int16)
    far = lambda i, j: float(np.abs(G[i] - G[j]).max(2).mean())

    def tone(i):
        q = (T[i].reshape(-1, 3) >> 5).astype(int)
        return np.bincount(q[:, 0] * 64 + q[:, 1] * 8 + q[:, 2], minlength=512) / len(q)
    d = np.array([0.] + [far(i, i - 1) for i in range(1, n)])
    out = []
    for i in range(1, n):
        if d[i] < 7:
            continue
        around = [d[j] for j in range(max(1, i - 6), min(n, i + 7)) if j != i]
        busy = float(np.median(sorted(around)[-4:])) if around else 0.
        # a flash or a stray picture comes back to where it was; a cut does not
        back = min([far(i - 1, j) for j in range(i + 1, min(n, i + 5))] + [far(i, j) for j in range(max(0, i - 5), i - 1)] + [99.])
        if back < .35 * d[i]:
            continue
        if alike(T[i - 1], T[i]) > .75:                         # the same picture in another light
            continue
        colours = float(np.abs(tone(i) - tone(i - 1)).sum() / 2)          # 0 the same colours, 1 none in common
        changed = float((np.abs(G[i] - G[i - 1]).max(2) > 18).mean())
        score = min(d[i] / (busy * 1.6 + 4), 4) * (.35 + colours) * (.4 + changed)
        out.append((i, score))
    keep = []
    for i, sc in sorted(out, key=lambda r: -r[1]):
        if sc >= .62 and not any(abs(i - k) < 2 for k, _ in keep):
            keep.append((i, sc))
    return [(i, sc >= .95) for i, sc in sorted(keep)]


def slow_changes(T, cuts):
    """Dissolves: the pictures between two different ones are mixtures of both. -> [(first, last)]"""
    G, out, n = [cv2.resize(t, (32, 18), interpolation=cv2.INTER_AREA).astype(np.float32) for t in T], [], len(T)
    edges = [0] + [c for c, _ in cuts] + [n]
    for a0, b0 in zip(edges, edges[1:]):
        i = a0
        while i + 8 < b0:
            hit = None
            for L in (8, 16, 32):
                j = i + L
                if j >= b0:
                    break
                A, D = G[i], G[j] - G[i]
                e = float(np.abs(D).mean())
                if e < 18:
                    continue
                ks, res = [], []
                for m in range(1, L):
                    k = float(((G[i + m] - A) * D).sum() / (D * D).sum())
                    ks.append(k)
                    res.append(float(np.abs(G[i + m] - A - k * D).mean()) / e)
                if max(res) < .16 and max(np.diff([0, *ks, 1])) < .45 and min(np.diff([0, *ks, 1])) > -.08 and .15 < ks[L // 2 - 1] < .85:
                    hit = (i, j)
            if hit:
                if out and hit[0] <= out[-1][1] + 2:
                    out[-1] = (out[-1][0], hit[1])
                else:
                    out.append(hit)
                i = hit[1]
            else:
                i += 2
    return out


def shots_from(T, src):
    c = [i for i, _ in find_cuts(T)]
    e = [0, *c, len(T)]
    num = list(src.numbers[:len(T)]) + [src.numbers[len(T) - 1] + 1]
    return [(num[a], num[b], str(k + 1)) for k, (a, b) in enumerate(zip(e, e[1:]))]


def shots(args):
    pos, opt = options(args, ("fps",))
    if len(pos) != 2:
        stop("shots needs: SOURCE OUT.csv")
    src, out = Source(pos[0], opt.get("fps")), out_file(pos[1], ".csv")
    T, N = [], []
    for f, im in src.read(256):
        T.append(thumb(im))
        N.append(f)
    if not T:
        stop("not one picture could be read.")
    C = find_cuts(T)
    sure = {i: s for i, s in C}
    e = [0, *sure, len(T)]
    N.append(N[-1] + 1)
    with open(out, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["shot", "first", "stop", "frames", "start_time", "sure"])
        for k, (a, b) in enumerate(zip(e, e[1:])):
            w.writerow([k + 1, N[a], N[b], N[b] - N[a], clock(src, N[a]), "yes" if sure.get(a, True) else "doubtful"])
    maybe = [N[i] for i, s in C if not s]
    short = [(N[a], N[b]) for a, b in zip(e, e[1:]) if b - a <= 5 and len(e) > 2]
    slow = [(N[a], N[b]) for a, b in slow_changes(T, C)]
    rows = ([f"doubtful cuts, look with 'joins': {brief(maybe, 20)}"] if maybe else [])
    rows += [f"very short shot, {b - a} frames: {a}-{b - 1}. A stray picture?" for a, b in short[:6]]
    rows += [f"slow change of scene or light between {a} and {b}; not counted as a cut" for a, b in slow[:8]]
    n = len(e) - 1
    return tell(maybe or short, f"{n} shot{'s' * (n > 1)} in {len(T)} frames, written to {out}.", rows,
                "a dissolve, a wipe or a camera move that ends in another place from one long shot; and a cut between two nearly equal pictures. Correct the list by hand: columns first and stop are enough.", src,
                ["First frames: " + ", ".join(str(N[a]) for a in e[:-1][:40]) + (" ..." if n > 40 else "")])


def joins(args):
    pos, opt = options(args, ("w", "cols", "rows", "fps"))
    if len(pos) != 3:
        stop("joins needs: SOURCE SHOTS.csv OUT.jpg")
    src, out = Source(pos[0], opt.get("fps")), out_file(pos[2], ".jpg", ".jpeg", ".png")
    L = read_shots(pos[1], src)
    if len(L) < 2:
        return tell(False, "only one shot in the list, so there are no joins.", src=src)
    P = [(x[1] - 1, y[0], x[2], y[2]) for x, y in zip(L, L[1:])]
    got = src.grab([f for a, b, *_ in P for f in (a, b)], number(opt, "w", 300, int))
    cells, light, alike = [], [], []
    for a, b, s, t in P:
        if a not in got or b not in got:
            continue
        x, y = got[a], got[b]
        g = [cv2.cvtColor(v, cv2.COLOR_BGR2GRAY).astype(float) for v in (x, y)]
        light.append((abs(g[0].mean() - g[1].mean()), a, b, g[0].mean(), g[1].mean(), s, t))
        if np.abs(cv2.blur(g[0], (9, 9)) - cv2.blur(g[1], (9, 9))).mean() < 5:
            alike.append((a, b, s, t))
        cells.append(cv2.copyMakeBorder(np.hstack([label(x.copy(), f"{s} end, {a}"), np.full((x.shape[0], 2, 3), 255, np.uint8), label(y.copy(), f"{t} start, {b}", (200, 255, 170))]), 0, 4, 0, 10, cv2.BORDER_CONSTANT, value=DARK))
    ps = pages(out, cells, number(opt, "cols", min(3, len(cells)), int), number(opt, "rows", 8, int))
    pct = lambda v: f"{v / 2.55:.0f}%"
    rows = [f"almost the same picture on both sides of the cut {a} | {b}, shot {s} to {t}: is it a cut at all, or a jump?" for a, b, s, t in alike[:8]]
    rows += [f"light goes from {pct(p)} to {pct(q)} at {a} | {b}, shot {s} to {t}: meant?" for d, a, b, p, q, s, t in sorted(light, reverse=True)[:4] if d > 45]
    return tell(alike, f"{len(cells)} joins on {files(ps)}. Left: last picture of a shot. Right: first picture of the next.", rows,
                "whether people, doors and glasses are in the right place. Look at every pair and ask: same clothes, same side, same time of day?", src)


# ------------------------------------------------------------------ things that are there for one drawing only
WINDOW = {}


def moved(a, b):
    """How far the whole picture b has slid against a, if it has. Small grey pictures."""
    if a.shape not in WINDOW:
        WINDOW[a.shape] = cv2.createHanningWindow(a.shape[::-1], cv2.CV_32F)
    (dx, dy), _ = cv2.phaseCorrelate(a, b, WINDOW[a.shape])
    return (2 * dx, 2 * dy) if .2 < abs(dx) + abs(dy) < a.shape[1] / 5 else None


def far_apart(a, b):
    """The largest difference of the three colours, pixel by pixel."""
    r, g, b = cv2.split(cv2.absdiff(a, b))
    return cv2.max(cv2.max(r, g), b)


def jump(x, p, box, reach=26):
    """If the thing in the box of x is also in p, a little to the side: how far, in pixels. Else None."""
    l, t, r, b = box
    l0, t0 = max(0, l - reach), max(0, t - reach)
    here, there = x[t:b, l:r], p[t0:b + reach, l0:r + reach]
    if min(here.shape[:2]) < 8 or here.std() < 6:
        return None
    m = cv2.matchTemplate(there, here, cv2.TM_CCOEFF_NORMED)
    _, v, _, (px, py) = cv2.minMaxLoc(m)
    return float(np.hypot(px + l0 - l, py + t0 - t)) if v > .86 else None


def slide(a, t):
    return cv2.warpAffine(a, np.float32([[1, 0, t[0]], [0, 1, t[1]]]), a.shape[1::-1], borderMode=cv2.BORDER_REPLICATE)


class Pops:
    """Fed with every picture in order; keeps the last few drawings and remembers each patch that came and went."""
    CELL = 5                                                   # pixels of the 480 wide picture

    def __init__(s, fps, w, h):
        s.fps, s.long, s.w, s.h = fps, max(2, round(float(fps) / 3)), w, h
        s.D, s.found, s.at, s.steps = deque(maxlen=5), [], [], []

    def cells(s, a, b):
        return cv2.resize(far_apart(a, b), (s.w // s.CELL, s.h // s.CELL), interpolation=cv2.INTER_AREA)

    def against(s, p, x):
        """How much x differs from p, cell by cell, and p itself; a move of the whole camera is taken out."""
        P, a = p[1], s.cells(p[1], x[1])
        if (a > 14).mean() > .35 and (m := moved(p[2], x[2])):
            P2 = slide(P, m)
            a2 = s.cells(P2, x[1])
            if a2.mean() < .6 * a.mean():
                return P2, a2
        return P, a

    def feed(s, i, im):
        x = cv2.GaussianBlur(im, (3, 3), 0)
        if s.D and np.count_nonzero(far_apart(x, s.D[-1][1]) > 12) < 6:
            return False                                       # the same drawing, held
        s.D.append((i, x, cv2.cvtColor(cv2.resize(x, (s.w // 2, s.h // 2), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY).astype(np.float32), len(s.at)))
        s.at.append(i)
        D = s.D
        s.steps.append(s.against(D[-2], D[-1]) if len(D) > 1 else (None, np.zeros((s.h // s.CELL, s.w // s.CELL), np.uint8)))
        if len(D) >= 3:
            s.test(D[-3], D[-2], D[-1])
        if len(D) >= 4 and D[-1][0] - D[-3][0] <= max(2, s.long // 2):
            s.test(D[-4], D[-3], D[-1], D[-2])
        if len(s.steps) > 6:
            s.steps[-6] = (None, s.steps[-6][1])               # the pictures are not needed any more
        return True

    def test(s, p, x, q, x2=None):
        """p before, x the suspect (x2: its second drawing), q after."""
        if q[0] - x[0] > s.long:
            return
        P, a = s.steps[x[3]]
        (Q, b), X = s.against(q, x), x[1]
        gone = np.minimum(a, b)
        if x2 is not None:                                     # two drawings long: both have to differ from what is around them
            gone = np.minimum(gone, s.cells(x2[1], Q))
        if np.count_nonzero(gone > 14) < 3:
            return
        back = s.cells(P, Q)
        calm = back < np.maximum(6, gone // 4)
        for least in (14, 40):                                 # the second time only what stands out, so that it is not lost among small movements around it
            hit = ((gone > least) & calm).astype(np.uint8)
            if hit.sum() >= 3:
                s.places(hit, gone, back, p, x, q, X, P)

    def places(s, hit, gone, back, p, x, q, X, P):
        c = s.CELL
        n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(hit, np.ones((3, 3), np.uint8)))
        for k in range(1, n):
            l, t, w, h, _ = st[k]
            here = (lab[t:t + h, l:l + w] == k) & (hit[t:t + h, l:l + w] > 0)
            if here.sum() < 3:
                continue
            m = max(2, max(w, h) // 3)                         # the neighbourhood: if it changed for good as well, this is only movement
            y0, y1, x0, x1 = max(0, t - m), t + h + m, max(0, l - m), l + w + m
            stay = 1 - float(back[y0:y1, x0:x1].sum()) / float(gone[y0:y1, x0:x1].sum() + 1e-6)
            if stay < .45:
                continue
            v = gone[t:t + h, l:l + w][here]
            s.found.append(dict(i=x[0], after=q[0], before=p[0], n=x[3], m=q[3], weight=float(v.sum()) * stay, size=float(v.mean()), share=float(hit.mean()), cut=(l, t, w, h), here=here,
                                box=(int(l * c), int(t * c), int((l + w) * c), int((t + h) * c)), jump=jump(X, P, (l * c, t * c, (l + w) * c, (t + h) * c))))

    def restless(s, r):
        """0 = the place was quiet before and after; 1 = it changes as much all the time, so one more change is no surprise."""
        l, t, w, h = r["cut"]
        v = []
        for j in (r["n"] - 3, r["n"] - 2, r["n"] - 1, r["m"] + 1, r["m"] + 2, r["m"] + 3):
            near = 0 < j < len(s.at) and min(abs(s.at[j] - r["i"]), abs(s.at[j] - r["after"])) <= 2 * s.long
            v.append(float(s.steps[j][1][t:t + h, l:l + w][r["here"]].mean()) if near else 0.)
        return min(1., (sorted(v[:3])[1] + sorted(v[3:])[1]) / 2 / r["size"])

    def others(s, r, a, b):
        """How many other drawings, within a second and a half and between the pictures a and b, change the same place as much. A mouth or an eye has many."""
        l, t, w, h = r["cut"]
        n, far = 0, 4 * s.long
        for ways in (range(r["n"] - 1, 0, -1), range(r["m"] + 1, len(s.at))):
            for j in ways:
                if not max(a + 1, r["i"] - far) <= s.at[j] < min(b, r["after"] + far):
                    break
                n += float(s.steps[j][1][t:t + h, l:l + w][r["here"]].mean()) > .4 * r["size"]
        return n


def overlap(a, b):
    w, h = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    return max(w, 0) * max(h, 0) / max(1, min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1])))


def pops_of(P, N, L):
    """What stands out of everything that Pops has collected. N: the numbers of the pictures, and one more; L: the shots. Strongest first."""
    first = [a for a, _, _ in L]
    shot = lambda f: max((k for k, a in enumerate(first) if a <= f), default=0)
    k, G = P.k, []                                             # one entry for one place in one shot
    for r in P.found:                                          # a surprise counts more than one of many moves, a leap more than a tremble
        q = L[shot(N[r["before"]])]
        r["others"] = P.others(r, q[0] - N[0], q[1] - N[0])
        r["weight"] *= (1 - P.restless(r)) * (.5 if r["jump"] is not None and r["jump"] * k < 14 else 1) / (1 + .5 * r["others"])
    for r in sorted(P.found, key=lambda r: -r["weight"]):
        f, g = N[r["i"]], N[r["after"]]
        if shot(N[r["before"]]) != shot(g):
            continue
        r |= dict(frame=f, lasts=r["after"] - r["i"], shot=shot(f))
        for q in G:
            if q["shot"] == r["shot"] and (abs(q["frame"] - f) <= 3 or overlap(q["box"], r["box"]) > .5 and abs(q["frame"] - f) < 10 * P.fps):
                q["all"].add(f)
                break
        else:
            r["all"] = {f}
            G.append(r)
    for q in G:                                                # a thing that blinks or shakes all the time is less of a surprise
        near = [f for f in q["all"] if abs(f - q["frame"]) > 3]
        q["times"] = 1 + len(near)
        q["rank"] = q["weight"] / (1 + .5 * min(len(near), 6))
        q["what"] = "whole picture" if q["share"] > .45 else f"again and again ({q['times']}x)" if q["times"] > 3 else f"jumps {q['jump'] * k:.0f} px and comes back" if q["jump"] else "in a place that changes often (a mouth, an eye?)" if q["others"] > 2 else "comes and goes"
    return sorted((q for q in G if q["rank"] >= 60), key=lambda q: -q["rank"])

def pops_row(q, k, name):
    b = [round(v * k) for v in q["box"]]
    return [round(q["rank"]), q["frame"], q["lasts"], name, b[0], b[1], b[2] - b[0], b[3] - b[1], q["what"], " ".join(map(str, sorted(q["all"] - {q["frame"]})[:20]))]


def pops(args):
    pos, opt = options(args, ("top", "shots", "fps"))
    if len(pos) == 4:
        opt["shots"] = pos.pop(1)
    if len(pos) != 3:
        stop("pops needs: SOURCE [SHOTS.csv] OUT.csv OUT.jpg")
    src, out, jpg = Source(pos[0], opt.get("fps")), out_file(pos[1], ".csv"), out_file(pos[2], ".jpg", ".jpeg", ".png")
    if out.exists() and not out.read_text(errors="replace").startswith("rank,"):
        stop(f"'{out}' exists and is not a list of pops. It could be your shot list, so it is not overwritten. The order is: SOURCE SHOTS.csv OUT.csv OUT.jpg")
    w, h = src.size(480)
    P, T, N = Pops(src.fps, w, h), [], []
    for f, im in src.read(w, h):
        P.feed(len(N), im)
        T.append(thumb(im))
        N.append(f)
    if not N:
        stop("not one picture could be read.")
    L = read_shots(opt["shots"], src) if "shots" in opt else shots_from(T, src)
    N.append(N[-1] + 1)
    k = P.k = src.w / w
    G = pops_of(P, N, L)
    with open(out, "w", newline="") as fh:
        c = csv.writer(fh)
        c.writerow("rank,strength,frame,lasts_frames,shot,x,y,width,height,what,also_at".split(","))
        for i, q in enumerate(G):
            c.writerow([i + 1, *pops_row(q, k, L[q["shot"]][2])])
    top = G[:number(opt, "top", 16, int)]
    if top:
        pops_sheet(src, top, N, k, jpg)
    elif jpg.exists():
        jpg.unlink()
    rows = [f"{i + 1}. frame {q['frame']} ({clock(src, q['frame'])}), {q['lasts']} frame{'s' * (q['lasts'] > 1)}, {q['what']}, at x {round((q['box'][0] + q['box'][2]) / 2 * k)} y {round((q['box'][1] + q['box'][3]) / 2 * k)}, strength {q['rank']:.0f}" for i, q in enumerate(top[:12])]
    line = f"{len(G)} place{'s' * (len(G) > 1)} where something is there for a moment only. {f'The strongest {len(top)} are' if len(top) > 1 else 'It is'} on {jpg}: before, during, after." if G else f"nothing comes and goes within one drawing ({len(P.at)} drawings read)."
    return tell(G, line, rows, "a fault from something meant. Blinks, sparks, lightning, impacts and shaking look the same to it. It misses things that vanish and stay away (that is what steps is for), lines thinner than about 5 pixels of a 1920 wide picture, and faults inside a fast zoom.", src,
                [f"All {len(G)} are in {out}."] if len(G) > len(rows) else [])


def pops_sheet(src, top, N, k, jpg):
    """Three pictures for every suspect, close up, with the place marked."""
    cells = []
    for i, q in enumerate(top):
        f = [N[q["i"] - 1], N[q["i"]], N[q["after"]]]
        x0, y0, x1, y1 = [v * k for v in q["box"]]
        w = min(src.w, max(src.w * .3, (x1 - x0) * 1.9, (y1 - y0) * 1.9 * src.w / src.h))
        h = w * src.h / src.w
        x, y = min(max((x0 + x1 - w) / 2, 0), src.w - w), min(max((y0 + y1 - h) / 2, 0), src.h - h)
        box = [int(x) // 2 * 2, int(y) // 2 * 2, int(w) // 2 * 2, int(h) // 2 * 2]
        got = src.grab(f, 310, box)
        s, row = 310 / box[2], []
        for j, g in enumerate(f):
            im = got[g].copy() if g in got else np.full((src.size(310, box)[1], 310, 3), 60, np.uint8)
            if j == 1:
                a, b = (int((x0 - box[0]) * s) - 3, int((y0 - box[1]) * s) - 3), (int((x1 - box[0]) * s) + 3, int((y1 - box[1]) * s) + 3)
                cv2.rectangle(im, a, b, RED, 1)
            row.append(cv2.copyMakeBorder(label(im, (f"#{i + 1}  " if j == 0 else "") + str(g)), 0, 0, 0, 2, cv2.BORDER_CONSTANT, value=DARK))
        cells.append(cv2.copyMakeBorder(fit(np.hstack(row), 936, 176), 0, 4, 0, 8, cv2.BORDER_CONSTANT, value=DARK))
    write(jpg, tiles(cells, min(2, len(cells))))


# ------------------------------------------------------------------ things that are suddenly there, or gone, and stay like that
class Steps:
    """Fed with every picture in order. Looks for places that stood still, changed within one drawing, and stand still again."""
    CELL = 5

    def __init__(s, still, w, h):
        s.q, s.size, s.L, s.found = still, (w // s.CELL, h // s.CELL), deque(maxlen=2 * still + 1), []

    def feed(s, i, im):
        x = cv2.GaussianBlur(im, (3, 3), 0)
        m = cv2.resize(far_apart(s.L[-1][2], x), s.size, interpolation=cv2.INTER_AREA) if s.L else np.zeros(s.size[::-1], np.uint8)
        s.L.append((i, m, x, not s.L or (m > 14).mean() > .5))         # the last one: a new scene, or a flash. Nothing is compared across it
        if len(s.L) > s.q:
            s.judge(len(s.L) - 1 - s.q)

    def end(s):
        for c in range(max(1, len(s.L) - s.q), len(s.L) - 1):
            s.judge(c)

    def judge(s, c):
        i, m, X, wall = s.L[c]
        if c < 1 or wall:
            return
        loud = np.full_like(m, 5)
        for way in (range(c - 1, max(-1, c - 1 - s.q), -1), range(c + 1, min(len(s.L), c + 1 + s.q))):
            n = 0
            for j in way:
                if s.L[j][3]:
                    break
                loud, n = np.maximum(loud, s.L[j][1]), n + 1
            if n < min(4, s.q):                                # one drawing held for two or three frames is no stillness
                return
        hit = ((m > 20) & (m // 4 >= loud - 1)).astype(np.uint8)
        if hit.sum() < 3 or (m > 14).mean() > .45:
            return
        n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(hit, np.ones((3, 3), np.uint8)))
        places = []
        for k in range(1, n):
            l, t, w, h, _ = st[k]
            here = (lab[t:t + h, l:l + w] == k) & (hit[t:t + h, l:l + w] > 0)
            if here.sum() >= 3:
                places.append((float(m[t:t + h, l:l + w][here].sum()), tuple(int(v) * s.CELL for v in (l, t, l + w, t + h))))
        if places:
            places.sort(reverse=True)
            B, P = [b for _, b in places], s.L[c - 1][2]
            whole = tuple(f(b[e] for b in B) for e, f in enumerate((min, min, max, max)))
            plain, turned = s.fits(P, X, whole)
            twin = turned >= .5 and turned >= plain + .2       # that is how a cut-out turns round
            s.found.append(dict(i=i, weight=sum(v for v, _ in places), box=whole if twin else B[0], boxes=[whole] if twin else B, what=("is the same drawing mirrored", 0) if twin else s.name(P, X, B[0])))

    def name(s, P, X, box):
        l, t, r, b = box
        a, z = (float(cv2.Laplacian(cv2.cvtColor(q[t:b, l:r], cv2.COLOR_BGR2GRAY), cv2.CV_32F).std()) for q in (P, X))
        if max(a, z) > 1.5 * min(a, z):                        # lines on one side, an empty wall on the other
            return ("is gone", 0) if a > z else ("is suddenly there", 0)
        d = jump(X, P, box)
        if d is None or d < 1.5 and s.fits(P, X, box)[0] < .6:
            return ("is another drawing", 0)
        return ("moves", d) if d >= 1.5 else ("changes its light or colour", 0)

    @staticmethod
    def fits(P, X, box, e=16):
        """How well the old picture explains what is new in the box, up to 1: as it was, and mirrored. At half size, that is enough."""
        l, t, r, b = (v // 2 for v in box)
        P, X = (cv2.resize(q, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA) for q in (P, X))
        new = X[t:b, l:r]
        m = (far_apart(P[t:b, l:r], new) > 20).astype(np.float32)
        if min(new.shape[:2]) < 12 or m.sum() < 120:           # too small to say
            return 1., 0.
        old = cv2.copyMakeBorder(P, e, e, e, e, cv2.BORDER_REPLICATE)[t:b + 2 * e, l:r + 2 * e].astype(np.float32)
        V = [cv2.matchTemplate(a, new.astype(np.float32), cv2.TM_CCOEFF_NORMED, mask=cv2.merge([m] * 3)) for a in (old, cv2.flip(old, 1))]
        return tuple(float(np.nan_to_num(v, nan=-1., posinf=-1., neginf=-1.).max()) for v in V)


def known_steps(p, out):
    """The places another version of the film had: frame, strength and box of every row."""
    if Path(p).resolve() == out.resolve():
        stop("old= is the list of the version before. Give the new list another name.")
    try:
        with open(p, newline="") as fh:
            R = list(csv.DictReader(fh))
        return [(int(r["frame"]), float(r["strength"]), tuple(int(r[a]) + (int(r[b]) if b else 0) for a, b in (("x", ""), ("y", ""), ("x", "width"), ("y", "height")))) for r in R]
    except (OSError, KeyError, TypeError, ValueError):
        stop(f"cannot read '{p}' as a list of steps. old= is the OUT.csv that 'steps' wrote for the version before.")


def steps_of(S, L):
    """What stands out of everything that Steps has collected, strongest first."""
    first = [a for a, _, _ in L]
    G = [r | dict(shot=max((j for j, a in enumerate(first) if a <= r["i"]), default=0)) for r in S.found if r["i"] not in first]
    for r in G:                                                # a mouth or an eye does this all the time
        r["also"] = [q["i"] for q in G if q is not r and q["shot"] == r["shot"] and max(overlap(r["box"], b) for b in q["boxes"]) > .5]
        r["rank"] = r["weight"] / (1 + .5 * min(len(r["also"]), 6))
    return sorted((r for r in G if r["rank"] >= 400), key=lambda r: -r["rank"])


def steps_said(r, k):
    return f"moves {r['what'][1] * k:.0f} px at once" if r["what"][0] == "moves" else r["what"][0]


def steps_row(r, k, name):
    b = [round(v * k) for v in r["box"]]
    return [round(r["rank"]), r["i"], name, b[0], b[1], b[2] - b[0], b[3] - b[1], steps_said(r, k), len(r["boxes"]), " ".join(map(str, r["also"][:20]))]


def steps(args):
    pos, opt = options(args, ("top", "shots", "fps", "still", "from", "to", "old"))
    if len(pos) == 4:
        opt["shots"] = pos.pop(1)
    if len(pos) != 3:
        stop("steps needs: SOURCE [SHOTS.csv] OUT.csv OUT.jpg")
    src, out, jpg = Source(pos[0], opt.get("fps")), out_file(pos[1], ".csv"), out_file(pos[2], ".jpg", ".jpeg", ".png")
    if out.exists() and not out.read_text(errors="replace").startswith("rank,"):
        stop(f"'{out}' exists and is not a list of steps. It could be your shot list, so it is not overwritten. The order is: SOURCE SHOTS.csv OUT.csv OUT.jpg")
    known = known_steps(opt["old"], out) if "old" in opt else None
    part = "from" in opt or "to" in opt
    if part and "shots" not in opt:
        stop("from= and to= need a shot list, because the cuts are found in the whole film. Make one with 'shots'.")
    w, h = src.size(480)
    S, T, N = Steps(number(opt, "still", max(3, round(float(src.fps) / 3)), int), w, h), [], []
    for f, im in src.read(w, h, number(opt, "from", 0, int) if "from" in opt else None, number(opt, "to", 0, int) if "to" in opt else None):
        S.feed(f, im)
        N.append(f)
        if "shots" not in opt:
            T.append(thumb(im))
    if not N:
        stop("not one picture could be read.")
    S.end()
    L = read_shots(opt["shots"], src) if "shots" in opt else shots_from(T, src)
    k = src.w / w
    G, said = steps_of(S, L), lambda r: steps_said(r, k)
    every = len(G)
    if known is not None:                                      # the same place in the version before, and not much stronger now
        G = [r for r in G if not any(abs(f - r["i"]) <= 1 and r["rank"] < 1.5 * v and overlap(r["box"], tuple(q / k for q in b)) > .3 for f, v, b in known)]
    with open(out, "w", newline="") as fh:
        c = csv.writer(fh)
        c.writerow("rank,strength,frame,shot,x,y,width,height,what,places,also_at".split(","))
        for i, r in enumerate(G):
            c.writerow([i + 1, *steps_row(r, k, L[r["shot"]][2])])
    top = G[:number(opt, "top", 24, int)]
    if top:
        steps_sheet(src, top, k, jpg)
    elif jpg.exists():
        jpg.unlink()
    rows = [f"{i + 1}. frame {r['i']} ({clock(src, r['i'])}), {said(r)}, at x {round((r['box'][0] + r['box'][2]) / 2 * k)} y {round((r['box'][1] + r['box'][3]) / 2 * k)}, strength {r['rank']:.0f}" for i, r in enumerate(top[:12])]
    line = f"{len(G)} time{'s' * (len(G) > 1)} something stood still, changed within one drawing, and stood still again. {f'The strongest {len(top)} are' if len(top) > 1 else 'It is'} on {jpg}: before and after." if G else f"nothing that stood still changes within one drawing and stays that way ({len(N)} pictures read)."
    if known is not None:
        line = (line if G else f"nothing new among {every} places ({len(N)} pictures read).") + (f" Only what {opt['old']} does not have; {every - len(G)} places are as before." if G else "")
    return tell(G, line, rows, "a fault from something meant. A glance, a lamp that goes on, a stamp and a cut inside a picture look the same to it. Ask at every pair: did somebody do this? It sees nothing while the camera moves or while something passes in front.", src,
                [f"All {len(G)} are in {out}."] if len(G) > len(rows) else [])


def steps_sheet(src, top, k, jpg):
    """Two pictures for every place: the one before and the one after, with the place marked."""
    cells = []
    for i, r in enumerate(top):
        x0, y0, x1, y1 = [v * k for v in r["box"]]
        w = min(src.w, max(src.w * .4, (x1 - x0) * 1.9, (y1 - y0) * 1.9 * src.w / src.h))
        h = w * src.h / src.w
        x, y = min(max((x0 + x1 - w) / 2, 0), src.w - w), min(max((y0 + y1 - h) / 2, 0), src.h - h)
        box = [int(x) // 2 * 2, int(y) // 2 * 2, int(w) // 2 * 2, int(h) // 2 * 2]
        got, s, row = src.grab((r["i"] - 1, r["i"]), 384, box), 384 / box[2], []
        for j, f in enumerate((r["i"] - 1, r["i"])):
            im = got[f].copy() if f in got else np.full((src.size(384, box)[1], 384, 3), 60, np.uint8)
            for q in r["boxes"][:6]:
                a, b = ((int((q[e] * k - box[0]) * s) + d, int((q[e + 1] * k - box[1]) * s) + d) for e, d in ((0, -3), (2, 3)))
                cv2.rectangle(im, a, b, RED, 1)
            row.append(cv2.copyMakeBorder(label(im, (f"#{i + 1}  " if j == 0 else "") + str(f)), 0, 0, 0, 2, cv2.BORDER_CONSTANT, value=DARK))
        cells.append(cv2.copyMakeBorder(fit(np.hstack(row), 772, 216), 0, 4, 0, 8, cv2.BORDER_CONSTANT, value=DARK))
    pages(jpg, cells, min(2, len(cells)), 12)


# ------------------------------------------------------------------ things that travel without changing
def pushed(A, B, box, mask, by=(0, 0), reach=24):
    """How far the thing under the mask in B has been pushed since A (near `by`), and which share of its pixels a mere push explains."""
    l, t, r, b = box
    w, h, m = r - l, b - t, mask[t:b, l:r].astype(np.uint8)
    e = reach + int(max(abs(by[0]), abs(by[1]))) + 4
    P = cv2.copyMakeBorder(A, e, e, e, e, cv2.BORDER_REPLICATE)
    x, y = l + e - round(by[0]) - reach, t + e - round(by[1]) - reach
    _, _, (px, py), _ = cv2.minMaxLoc(cv2.matchTemplate(P[y:y + h + 2 * reach, x:x + w + 2 * reach], B[t:b, l:r], cv2.TM_SQDIFF, mask=cv2.merge([m] * 3)))
    best = ((0., 0.), 0.)
    for fx in np.arange(-.75, .76, .25):                       # to a quarter of a pixel, or thin lines never fit
        for fy in np.arange(-.75, .76, .25):
            G = cv2.warpAffine(P, np.float32([[1, 0, -(x + px + fx)], [0, 1, -(y + py + fy)]]), (w, h), flags=cv2.INTER_LINEAR)
            share = float((far_apart(G, B[t:b, l:r])[m > 0] <= 16).mean())
            if share > best[1]:
                best = ((float(l + e - x - px - fx), float(t + e - y - py - fy)), share)
    return best


class Slides:
    """Fed with every picture in order. Looks for one unchanged drawing that is pushed across the picture, as a cut-out is."""

    def __init__(s, w):
        s.least, s.last, s.open, s.found = .04 * w, None, [], []

    def feed(s, i, im):
        x = cv2.GaussianBlur(im, (3, 3), 0)
        if s.last is not None:
            d = (far_apart(x, s.last[1]) > 14).astype(np.uint8)
            if np.count_nonzero(d) < 40:
                return                                         # the same drawing, held
            T = s.things(x, d) if d.mean() <= .3 else None     # more than that is a cut or a camera move
            s.open = [r for r in s.open if i - r["b"] <= 5 and T is not None or s.shut(r)]
            for box, m, by in T or ():
                r = next((r for r in s.open if r["b"] < i and overlap(r["box"], box) > .4), None)
                if r is None:
                    r = dict(a=s.last[0], start=s.last[1], n=0, by=(0., 0.))
                    s.open.append(r)
                r.update(b=i, box=box, mask=m, end=x, n=r["n"] + 1, by=(r["by"][0] + by[0], r["by"][1] + by[1]))
        s.last = (i, x)

    def things(s, x, d):
        """What has been pushed along since the last drawing: [(box, mask, how far)]. None if it was the camera."""
        n, lab, st, _ = cv2.connectedComponentsWithStats(d)
        d = np.isin(lab, np.flatnonzero(st[:, 4] >= 10)[1:]).astype(np.uint8)      # without snow and dust
        n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(d, np.ones((9, 9), np.uint8)))
        out = []
        for k in range(1, n):
            l, t, w, h, _ = (int(v) for v in st[k])
            m = (lab == k) & (d > 0)
            if h < 20 or w < 12 or np.count_nonzero(m) < 150:
                continue
            by, share = pushed(s.last[1], x, (l, t, l + w, t + h), m)
            if share >= .85 and np.hypot(*by) >= .7:
                out.append(((l, t, l + w, t + h), m, by))
        for _, _, by in out:                                   # many things, all over the picture, all the same way: that is the camera
            same = [b for b, _, q in out if np.hypot(q[0] - by[0], q[1] - by[1]) <= 1]
            if len(same) >= 3 and max(b[2] for b in same) - min(b[0] for b in same) > d.shape[1] / 2:
                return None
        return out

    def shut(s, r):
        """The end of a run. It counts if the last drawing is still the first one, only somewhere else."""
        if r["n"] >= 4 and np.hypot(*r["by"]) >= s.least:
            by, share = pushed(r["start"], r["end"], r["box"], r["mask"], r["by"])
            if share >= .55:                                   # not more: the strip that it has just uncovered shows another wall by now
                l, t, w, h = *r["box"][:2], r["box"][2] - r["box"][0], r["box"][3] - r["box"][1]
                s.found.append(dict(a=r["a"], b=r["b"], n=r["n"], by=by, box=r["box"], share=share, weight=np.hypot(*by) * (w * h) ** .5))
        return False


def slides_row(r, k, name):
    b = [round(v * k) for v in r["box"]]
    return [r["a"], r["b"], name, b[0], b[1], b[2] - b[0], b[3] - b[1], round(r["by"][0] * k), round(r["by"][1] * k), r["n"], f"{r['share']:.2f}"]


def slides(args):
    pos, opt = options(args, ("top", "shots", "fps"))
    if len(pos) == 4:
        opt["shots"] = pos.pop(1)
    if len(pos) != 3:
        stop("slides needs: SOURCE [SHOTS.csv] OUT.csv OUT.jpg")
    src, out, jpg = Source(pos[0], opt.get("fps")), out_file(pos[1], ".csv"), out_file(pos[2], ".jpg", ".jpeg", ".png")
    if out.exists() and not out.read_text(errors="replace").startswith("rank,"):
        stop(f"'{out}' exists and is not a list of slides. It could be your shot list, so it is not overwritten. The order is: SOURCE SHOTS.csv OUT.csv OUT.jpg")
    L = read_shots(opt["shots"], src) if "shots" in opt else []
    w, h = src.size(480)
    S, n = Slides(w), 0
    for f, im in src.read(w, h):
        S.feed(f, im)
        n += 1
    if not n:
        stop("not one picture could be read.")
    for r in S.open:
        S.shut(r)
    k, G = src.w / w, sorted(S.found, key=lambda r: -r["weight"])
    way = lambda r: f"{np.hypot(*r['by']) * k:.0f} px " + ("to the right" if r["by"][0] > 0 else "to the left" if abs(r["by"][0]) > abs(r["by"][1]) else "") if abs(r["by"][0]) > abs(r["by"][1]) else f"{np.hypot(*r['by']) * k:.0f} px {'down' if r['by'][1] > 0 else 'up'}"
    with open(out, "w", newline="") as fh:
        c = csv.writer(fh)
        c.writerow("rank,first,last,shot,x,y,width,height,right,down,drawings,unchanged".split(","))
        for i, r in enumerate(G):
            c.writerow([i + 1, *slides_row(r, k, next((q for a, z, q in L if a <= r["a"] < z), ""))])
    top = G[:number(opt, "top", 12, int)]
    if top:
        cells = []
        for i, r in enumerate(top):
            F = sorted({r["a"], (r["a"] * 2 + r["b"]) // 3, (r["a"] + 2 * r["b"]) // 3, r["b"]})
            got = src.grab(F, 480)
            row = [got[f].copy() for f in F] + [np.full((h, w, 3), 20, np.uint8)] * (4 - len(F))
            for f, im in zip(F, row):
                label(im, (f"#{i + 1}  " if f == F[0] else "") + str(f))
            x0, y0, x1, y1 = r["box"]
            cv2.rectangle(row[len(F) - 1], (x0, y0), (x1, y1), RED, 1)
            cells += row
        pages(jpg, cells, 4, 6)
    elif jpg.exists():
        jpg.unlink()
    rows = [f"{i + 1}. frames {r['a']}-{r['b']} ({clock(src, r['a'])}), something {round((r['box'][2] - r['box'][0]) * k)} x {round((r['box'][3] - r['box'][1]) * k)} px travels {way(r)} as one unchanged drawing" for i, r in enumerate(top)]
    return tell(G, f"{len(G)} thing{'s travel' if len(G) > 1 else ' travels'} across the picture without changing. First to last drawing on {jpg}, the place where it ends in red." if G else f"nothing travels across the picture as one unchanged drawing ({n} pictures read).", rows,
                "what it is. A car, a cloud, a letter under a hand may travel like that. A person, an animal or a hand may not: they step, bob, bend and swing, so every drawing is another one. It sees nothing while the camera moves, and nothing smaller than about 5 per cent of the picture's height.", src,
                [f"All {len(G)} are in {out}."] if len(G) > len(rows) else [])


# ------------------------------------------------------------------ people who travel as one stiff piece
class Stiff:
    """Fed with every picture in order. Measures how every spot has moved since the last drawing, takes the camera away, and asks
    how much of the change one single shift, turn and zoom explains. People bend. Cardboard does not."""
    FAR, SHARE, SAME, WEAK, ROW = 2., .055, .8, .7, 3          # pixels in a picture 480 wide, part of the picture, part of the change (between two stiff drawings one may be weaker), drawings in a row

    def __init__(s, w, h):
        y, x = np.mgrid[4:h - 4:5, 4:w - 4:5]
        s.w, s.h, s.grid = w, h, np.stack([x.ravel(), y.ravel()], 1).astype(np.float32)
        s.last, s.pairs, s.pool = None, [], ThreadPoolExecutor(2)

    def feed(s, i, im):
        g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
        if s.last is None:
            s.last = [i, i, g]                                 # first and last frame of this drawing, and the drawing
        elif cv2.absdiff(g, s.last[2]).mean() < .35:
            s.last[1] = i                                      # the same drawing, held
        else:
            s.pairs.append(dict(new=s.last[0], a=s.last[1], b=i, move=s.pool.submit(s.move, s.last[2], g)))
            s.last = [i, i, g]
            if len(s.pairs) > 8:
                s.pairs[-8]["move"].result()                   # a short queue, so that a long film does not fill the memory

    def move(s, A, B):
        """The biggest group of spots that made one common move. None: nothing moved but the camera. False: something moved, but not like that. "lost": blank, or too much is new to follow it."""
        lines = cv2.GaussianBlur(np.abs(cv2.Laplacian(A, cv2.CV_32F)), (0, 0), 3)
        at = lambda a, p: a[p[:, 1].astype(int), p[:, 0].astype(int)]
        p = s.grid[at(lines, s.grid) > 2]                      # an empty wall tells nothing
        if len(p) < 60:
            return "lost"
        flow = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
        there, back = flow.calc(A, B, None), flow.calc(B, A, None)
        v = at(there, p)
        q = p + v
        ok = (q[:, 0] > 1) & (q[:, 0] < s.w - 2) & (q[:, 1] > 1) & (q[:, 1] < s.h - 2)
        p, v, q = p[ok], v[ok], q[ok]
        if len(p) < 60:
            return "lost"
        home = np.stack([cv2.remap(back[..., i], q[None, :, 0], q[None, :, 1], cv2.INTER_LINEAR)[0] for i in (0, 1)], 1)
        ok = np.linalg.norm(v + home, axis=1) < .6 + .06 * np.linalg.norm(v, axis=1)       # there and back again, or it is a guess
        p, v = p[ok], v[ok]
        if len(p) < 60:
            return "lost"
        fit = lambda p, q, t, n, sure: cv2.estimateAffinePartial2D(p, q, method=cv2.RANSAC, ransacReprojThreshold=t, maxIters=n, confidence=sure)
        C, camera = np.float64([[1, 0, 0], [0, 1, 0]]), np.zeros_like(v)
        if (np.linalg.norm(v, axis=1) < .6).mean() < .3:       # hardly anything stands still: the camera moves
            M, ok = fit(p, p + v, .7, 400, .99)
            if M is not None and ok.mean() > .4:
                C, camera = M, (p @ M[:, :2].T + M[:, 2] - p).astype(np.float32)
        v = v - camera
        far = np.linalg.norm(v, axis=1)
        ok = far > 1.2
        p, v, far = p[ok], v[ok], far[ok]
        if len(p) < 40:
            return None
        M, ok = fit(p, p + v, max(.9, .07 * float(np.median(far))), 800, .995)
        if M is None:
            return False
        ok = ok.ravel() > 0
        p, far = p[ok], far[ok]
        if len(p) * 25 < .02 * s.w * s.h:
            return False
        mask = np.zeros((s.h, s.w), np.uint8)
        for x, y in p.astype(int):
            cv2.rectangle(mask, (int(x) - 3, int(y) - 3), (int(x) + 3, int(y) + 3), 255, -1)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((11, 11), np.uint8))
        both = (np.vstack([C, [0, 0, 1]]) @ np.vstack([M, [0, 0, 1]]))[:2]
        mask = cv2.warpAffine(mask, both, (s.w, s.h), flags=cv2.INTER_NEAREST)
        if np.count_nonzero(mask) < 400:
            return False
        a, b = (cv2.GaussianBlur(g, (0, 0), 1.1).astype(np.float32) for g in (A, B))
        still, moved = (float(np.abs(cv2.warpAffine(a, m, (s.w, s.h)) - b)[mask > 0].mean()) for m in (C, both))
        same, share, far, mid = max(0., 1 - moved / max(still, 1e-3)), float((mask > 0).mean()), float(np.median(far)), p.mean(0)
        if far < s.FAR or same < s.WEAK or share < s.SHARE:
            return False
        l, t, w, h = cv2.boundingRect(mask)
        return dict(far=far, share=share, same=same, box=(l, t, l + w, t + h), by=M[:, :2] @ mid + M[:, 2] - mid, zoom=float(np.linalg.det(M[:, :2])) ** .5)

    def runs(s, L):
        """Three or more such drawings in a row, inside one shot. -> (what was found, how many drawings were measured in every shot, how many could not be)"""
        first, out, n = [a for a, _, _ in L], [], [0] * len(L)
        shot, weak = lambda f: bisect_right(first, f) - 1, lambda m: isinstance(m, dict) and m["same"] < s.SAME
        R, before, waited, lost = [], None, False, 0

        def shut():
            if R and weak(R[-1][2]):
                R.pop()
            if len(R) >= s.ROW and (sum(not weak(m) for *_, m in R) >= s.ROW or np.mean([m["same"] for *_, m in R]) >= s.SAME):
                by, zoom, box = sum(m["by"] for *_, m in R), float(np.prod([m["zoom"] for *_, m in R])), R[-1][2]["box"]
                grows = abs(np.log(zoom)) * max(box[2] - box[0], box[3] - box[1]) / 2       # how far an edge has gone from the middle
                way = ("towards us" if zoom > 1 else "away from us") if grows > .6 * np.hypot(*by) else ("right" if by[0] > 0 else "left") if abs(by[0]) > abs(by[1]) else "down" if by[1] > 0 else "up"
                path, share, same = sum(m["far"] for *_, m in R), max(m["share"] for *_, m in R), float(np.mean([m["same"] for *_, m in R]))
                out.append(dict(a=R[0][0], b=R[-1][1], shot=before, path=path, share=share, same=same, way=way, weight=path * share * same, box=box,
                                at=[(R[0][0], tuple(round(v - d) for v, d in zip(R[0][2]["box"], (*R[0][2]["by"],) * 2)))] + [(b, m["box"]) for _, b, m in R]))
            R.clear()
        for r in s.pairs:
            k, m = shot(r["b"]), r["move"].result()
            if shot(r["new"]) != k:                            # the two sides of a cut
                shut()
                continue
            n[k], lost = n[k] + (m != "lost"), lost + (m == "lost")
            if k != before or m is False or m == "lost" or R and r["b"] - R[-1][1] > 5 or R and m and waited and overlap(R[-1][2]["box"], m["box"]) < .3 or weak(m) and R and weak(R[-1][2]):
                shut()
            before, waited = k, m is None                      # a figure on twos waits while the camera or a mouth goes on; then it has to be the same piece again
            if isinstance(m, dict) and (R or not weak(m)):
                R.append((r["a"], r["b"], m))
        shut()
        return sorted(out, key=lambda r: -r["weight"]), n, lost


def stiff_row(r, k, name):
    q = [round(v * k) for v in r["box"]]
    return [r["a"], r["b"], name, len(r["at"]) - 1, round(r["path"] * k), f"{r['share'] * 100:.1f}", f"{r['same']:.2f}", q[0], q[1], q[2] - q[0], q[3] - q[1], r["way"]]


def stiff(args):
    pos, opt = options(args, ("top", "shots", "fps", "from", "to"))
    if len(pos) == 4:
        opt["shots"] = pos.pop(1)
    if len(pos) != 3:
        stop("stiff needs: SOURCE [SHOTS.csv] OUT.csv OUT.jpg")
    src, out, jpg = Source(pos[0], opt.get("fps")), out_file(pos[1], ".csv"), out_file(pos[2], ".jpg", ".jpeg", ".png")
    if out.exists() and not out.read_text(errors="replace").startswith("rank,"):
        stop(f"'{out}' exists and is not a list of stiff pieces. It could be your shot list, so it is not overwritten. The order is: SOURCE SHOTS.csv OUT.csv OUT.jpg")
    if not src.count:
        stop("not one picture could be read.")
    a, b = number(opt, "from", src.numbers[0], int), number(opt, "to", src.numbers[-1] + 1, int)
    L = read_shots(opt["shots"], src) if "shots" in opt else None
    inside = [(x, y) for x, y, _ in L] if L else [(src.numbers[0], src.numbers[-1] + 1)]
    want = [f for x, y in inside for f in src.numbers[bisect_left(src.numbers, max(x, a)):bisect_left(src.numbers, min(y, b))]]
    if not want:
        stop(f"there is no picture from {a} to {b - 1}" + (" in the shots of the list" if L else "") + f". The film has the frames {src.numbers[0]} to {src.numbers[-1]}.")
    w, h = src.size(480)
    if h < 48:
        stop(f"the pictures are {src.w} wide and only {src.h} high. That is too flat to measure.")
    S, T, N = Stiff(w, h), [], []
    e = [0, *(i for i in range(1, len(want)) if want[i] - want[i - 1] > 50), len(want)]
    for x, y in zip(e, e[1:]):                                 # a list with a few shots out of a long film: do not read what lies between them
        listed = set(want[x:y])
        for f, im in src.read(w, h, want[x], want[y - 1] + 1):
            if f not in listed:
                continue
            S.feed(f, im)
            N.append(f)
            if not L:
                T.append(thumb(im))
    if not N:
        stop("not one picture could be read.")
    if not L:
        e = [0, *(i for i, _ in find_cuts(T)), len(N)]
        L = [(N[x], N[y - 1] + 1, str(j + 1)) for j, (x, y) in enumerate(zip(e, e[1:]))]
        if len(N) < src.count:
            src.notes.append("there is no shot list, so the shots are counted from the start of the part that was read")
    G, drawn, lost = S.runs(L)
    seen = lambda ns: [bisect_left(ns, x) < bisect_left(ns, y) for x, y, _ in L]       # the shots of which these pictures show something
    k, there, asked = src.w / w, seen(N), sum(seen(want))
    short = sum(ok and n < S.ROW for ok, n in zip(there, drawn))
    with open(out, "w", newline="") as fh:
        c = csv.writer(fh)
        c.writerow("rank,first,last,shot,drawings,path,percent_of_picture,stiff,x,y,width,height,direction".split(","))
        for i, r in enumerate(G):
            c.writerow([i + 1, *stiff_row(r, k, L[r["shot"]][2])])
    top = G[:number(opt, "top", 12, int)]
    where = ""
    if top:
        where = f" {f'The strongest {len(top)} are' if len(G) > len(top) else 'It is' if len(G) == 1 else 'They are'} on {files(stiff_sheet(src, top, w, jpg))}: from start to end, the piece in red."
    elif jpg.exists():
        jpg.unlink()
    way = lambda r: r["way"] if r["way"] in ("up", "down") or r["way"].endswith("us") else "to the " + r["way"]
    rows = [f"{i + 1}. frames {r['a']}-{r['b']} ({clock(src, r['a'])}), shot {L[r['shot']][2]}: a piece of {r['share'] * 100:.0f} per cent of the picture goes {r['path'] * k:.0f} px {way(r)}, {len(r['at']) - 1} drawings, {r['same'] * 100:.0f} per cent stiff" for i, r in enumerate(top)]
    broken, held, little = len(N) < len(want), len(N) > 1 and not S.pairs, short == sum(there)
    more = [f"Read: {len(N)} of {len(want)} pictures, {sum(there)} of {asked} shots. Measured: {sum(drawn)} new drawings." + (f" {lost} more could not be measured: blank, or nearly everything in them is new." if lost else "")]
    if len(G) > len(rows):
        more.append(f"All {len(G)} are in {out}.")
    if short and not little:
        more.append(f"{short} of these shots {'have' if short > 1 else 'has'} fewer than {S.ROW} new drawings in all. Nothing can be said about {'them' if short > 1 else 'it'}.")
    if broken:
        rows.append(f"NOT EVERYTHING COULD BE READ: the last picture was {N[-1]}, but there should be more, up to {want[-1]}. Nothing is known about the rest")
    if G:
        line = f"{len(G)} time{'s' * (len(G) > 1)} a large piece of the picture travels without bending." + where
    elif broken:
        line = "nothing stiff in the part that could be read, but that is not everything."
    elif held:
        line = "nothing moves here at all, so nothing travels."
    elif little:
        line = f"there is too little here to tell. It takes {S.ROW} new drawings in a row in one shot, with lines in them."
    else:
        line = "no large piece of the picture travels without bending."
    return tell(G or broken or little and not held, line, rows,
                "what it is. Cars, doors, clouds and letters may travel like that, and so may a room when the camera moves. A person, an animal or a hand may not, whether sideways, up, down or towards us. It does not see a figure smaller than about 5 per cent of the picture, a slide of fewer than three drawings or a very slow one, and a figure that slides while the camera follows it exactly.", src, more)


def stiff_sheet(src, top, w, jpg):
    """One row for every piece: five drawings from start to end, or four, each with the box where the piece is in it."""
    cells = []
    for i, r in enumerate(top):
        n = min(5, len(r["at"]))
        at = [r["at"][round(j * (len(r["at"]) - 1) / (n - 1))] for j in range(n)]
        got, u = src.grab([f for f, _ in at], 384), 384 / w
        for j, (f, box) in enumerate(at):
            im = got[f].copy() if f in got else np.full((src.size(384)[1], 384, 3), 60, np.uint8)
            cv2.rectangle(im, *((min(max(round(box[e] * u), 0), im.shape[1] - 1), min(max(round(box[e + 1] * u), 0), im.shape[0] - 1)) for e in (0, 2)), RED, 2)
            cells.append(label(im, (f"#{i + 1}  " if j == 0 else "") + str(f)))
        cells += [np.full_like(cells[-1], 20)] * (5 - n)
    return pages(jpg, cells, 5, 6)


def life(args):
    """One picture for every shot. What never changes in it is grey and dark: a listener who is a single drawing, a body that does not know about its arm."""
    pos, opt = options(args, ("w", "cols", "rows", "shots", "fps"))
    if len(pos) == 3:
        opt["shots"] = pos.pop(1)
    if len(pos) != 2:
        stop("life needs: SOURCE [SHOTS.csv] OUT.jpg")
    src, out = Source(pos[0], opt.get("fps")), out_file(pos[1], ".jpg", ".jpeg", ".png")
    w, h = src.size(number(opt, "w", 480, int))
    if "shots" in opt:
        L = read_shots(opt["shots"], src)
    else:
        T = [thumb(im) for _, im in src.read(480)]
        L = shots_from(T, src)
    cells, rows, todo, now = [], [], deque(L), None

    def done():
        a, b, name = now["shot"]
        m = cv2.dilate(cv2.morphologyEx((now["most"] > 18).astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)), np.ones((5, 5), np.uint8))
        grey = cv2.cvtColor(cv2.cvtColor(now["middle"], cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)
        im = np.where(m[..., None] > 0, now["middle"], (grey * .42).astype(np.uint8))
        moves = float(m.mean())
        label(im, f"{name}  {a}-{b - 1}")
        label(im, "all of it moves" if moves > .97 else f"{moves * 100:.0f}% moves", (255, 255, 255), (0, h - 24))
        cells.append(im)
        rows.append((moves, a, b, name))

    for f, im in src.read(w, h):
        while todo and f >= todo[0][0]:
            if now:
                done()
            now = dict(shot=todo.popleft(), first=cv2.GaussianBlur(im, (3, 3), 0), most=np.zeros((h, w), np.uint8), middle=im)
        if not now or f >= now["shot"][1]:
            continue
        now["most"] = np.maximum(now["most"], far_apart(cv2.GaussianBlur(im, (3, 3), 0), now["first"]))
        if f <= (now["shot"][0] + now["shot"][1]) // 2:
            now["middle"] = im
    if not now:
        stop("not one picture could be read.")
    done()
    names = pages(out, cells, number(opt, "cols", 4, int), number(opt, "rows", 5, int))
    return tell([], f"{len(cells)} shot{'s' * (len(cells) > 1)} on {files(names)}. Grey and dark: what does not change from the first to the last frame of the shot. In colour: what does.",
                [f"least movement: shot {n} (frames {a}-{b - 1}), {m * 100:.0f} per cent of the picture" for m, a, b, n in sorted(rows)[:3]] if len(rows) > 3 else [],
                "whether it should move. Look for people in the grey: somebody who hears, sees or feels something and is grey from head to foot is a cut-out. So is a grey body with one coloured arm. When the camera moves, everything is in colour and this says nothing.", src)


# ------------------------------------------------------------------ light and shimmer
def turns(x, step):
    """Where a line of numbers has gone up or down by at least `step` since its last turn: [(index, +1 or -1)]"""
    out, lo, hi, way = [], x[0], x[0], 0
    for i, v in enumerate(x):
        lo, hi = min(lo, v), max(hi, v)
        if way >= 0 and hi - v >= step:
            out.append((i, -1))
            way, lo, hi = -1, v, v
        elif way <= 0 and v - lo >= step:
            out.append((i, 1))
            way, lo, hi = 1, v, v
    return out


def flashes(T, span):
    """How many big changes of light a quarter of the picture goes through within `span` pictures, for every picture.
    Big: at least a tenth of full white, up and down in turn, and at least a quarter of the picture at the same moment.
    Counted place by place, so that a thing which only moves past counts little."""
    lut = np.array([(v / 255 / 12.92) if v <= 10 else ((v / 255 + .055) / 1.055) ** 2.4 for v in range(256)], np.float32)
    light = [lut[t] @ np.float32([.0722, .7152, .2126]) for t in T]
    lo, hi, way = light[0].copy(), light[0].copy(), np.zeros(light[0].shape, np.int8)
    ups, downs = [], []
    for v in light:
        lo, hi = np.minimum(lo, v), np.maximum(hi, v)
        down = (way >= 0) & (hi - v >= .1) & (v < .8)
        up = (way <= 0) & (v - lo >= .1) & (lo < .8) & ~down
        t = up | down
        way[up], way[down] = 1, -1
        lo[t], hi[t] = v[t], v[t]
        ups.append(up)
        downs.append(down)
    hit = np.zeros((len(T), *way.shape), bool)
    for E in (ups, downs):                                     # together means: within two pictures
        for i in range(1, len(E)):
            if (E[i - 1] | E[i]).mean() >= .25:
                hit[i - 1] |= E[i - 1]
                hit[i] |= E[i]
    n, out, k = np.zeros(way.shape, np.int16), [], int(way.size * .75)
    for i, t in enumerate(hit):
        n += t
        if i >= span:
            n -= hit[i - span]
        out.append(int(np.sort(n, axis=None)[k]))
    return out


def busiest(marks, span):
    """The stretches of `span` pictures with the most marks: [(count, first index, last index)], not overlapping."""
    out, used = [], set()
    at = [m[0] for m in marks]
    for n, a, b in sorted(((sum(a <= x < a + span for x in at), a, a + span) for a in at), key=lambda r: (-r[0], r[1])):
        if not used & set(range(a, b)):
            used |= set(range(a, b))
            out.append((n, a, max(x for x in at if x < b)))
    return out


class Shimmer:
    """For every pixel and second: is a small change taken back again and again, without the picture getting anywhere?"""

    def __init__(s, fps):
        s.span, s.windows, s.r, s.past, s.rough = max(8, round(float(fps))), [], None, deque(maxlen=12), deque(maxlen=13)

    def feed(s, i, im):
        x = cv2.cvtColor(cv2.GaussianBlur(im, (3, 3), 0), cv2.COLOR_BGR2GRAY)
        if s.r is None:
            s.r, s.way = x.astype(np.int16), np.zeros(x.shape, np.int8)
            s.clear(i)
        d = x.astype(np.int16) - s.r
        m = np.abs(d) > 4
        g = np.sign(d).astype(np.int8)
        s.back += m & (g == -s.way)
        s.size += np.where(m, np.abs(d), 0).astype(np.uint16)
        s.moves += m
        s.way[m] = g[m]
        s.r[m] = x[m]
        s.past.append(x)
        for k, q in ((6, s.six), (11, s.eleven)):
            if len(s.past) > k:
                q += cv2.absdiff(x, s.past[-1 - k])
        s.rough.append(cv2.resize(x, (48, 27), interpolation=cv2.INTER_AREA))
        if len(s.rough) > 9:
            s.away.append(np.min([cv2.absdiff(s.rough[-1], s.rough[-1 - k]) for k in range(9, len(s.rough))], 0))
        if i - s.start + 1 >= s.span:
            s.shut(i + 1)

    def clear(s, i):
        z = lambda t: np.zeros(s.r.shape, t)
        s.start, s.back, s.moves, s.size, s.six, s.eleven = i, z(np.uint8), z(np.uint8), z(np.uint16), z(np.uint16), z(np.uint16)
        s.away = []

    def shut(s, end):
        step = s.size / np.maximum(s.moves, 1)
        # a line that trembles stays where it is: after 6 or 11 pictures it is no further away than after one step
        still = np.maximum(s.six, s.eleven) / (end - s.start) <= 1.2 * step
        hot = (s.back >= 4) & still
        c = lambda m: cv2.resize(m.astype(np.float32), (48, 27), interpolation=cv2.INTER_AREA)
        rest = np.mean(s.away, 0) < 2.5 if s.away else np.zeros((27, 48), bool)      # seen from afar the place has to look the same, or it is movement
        s.windows.append((s.start, end, c(hot & (step < 45)) * rest, c((s.moves > 0) & ~hot)))
        s.clear(end)


def trembling(T, windows, i, j, name, N, span, wide):
    """One shot, pictures i to j - 1: -> (light of the whole picture that turns again and again, the whole picture trembles, small places that tremble, seconds that could not be judged)"""
    pumps, a, b = [], N[i], N[j]
    if j - i >= 6:
        g = [t.astype(np.int16).mean(2) for t in T[i:j]]
        m = np.cumsum([0.] + [float(np.median(q - p)) for p, q in zip(g, g[1:])])
        if Z := [z for z in busiest(turns(m, 2.5), span) if z[0] >= 4]:
            pumps.append((N[i + min(z[1] for z in Z)], N[i + max(z[2] for z in Z)], Z[0][0], name))
    W = [w for w in windows if w[0] >= i - 2 and w[1] <= j + 2]
    still = [w for w in W if w[3].mean() < .5]                 # while the camera moves, a striped wall looks as if it trembled
    blinded = len(W) - len(still)
    if not (W := still):
        return pumps, [], [], blinded
    m = np.mean([w[2] for w in W], 0)
    if (m > .04).mean() > .4:
        return pumps, [] if pumps else [(float(m.mean()), a, b, name)], [], blinded
    spots, hot = [], cv2.morphologyEx((m > .05).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(hot)
    for q in range(1, n):
        l, t, w, h, c = st[q]
        secs = sum(x[2][lab == q].mean() > .04 for x in W)
        v = float(m[lab == q].sum()) * min(secs, 4)
        if v >= 4:
            worst = max(W, key=lambda x: x[2][lab == q].sum())
            spots.append((v, N[worst[0]], N[min(worst[1], len(N) - 1)], name, [round(z * wide / 48) for z in (l, t, w, h)], secs))
    return pumps, [], spots, blinded


def flicker(args):
    pos, opt = options(args, ("shots", "top", "fps", "out"))
    if len(pos) == 2:
        opt["shots"] = pos.pop()
    if len(pos) != 1:
        stop("flicker needs: SOURCE [SHOTS.csv]")
    src = Source(pos[0], opt.get("fps"))
    S, T, N = Shimmer(src.fps), [], []
    for f, im in src.read(480):
        S.feed(len(N), im)
        T.append(thumb(im))
        N.append(f)
    if len(N) < 3:
        stop("fewer than three pictures could be read.")
    L = read_shots(opt["shots"], src) if "shots" in opt else shots_from(T, src)
    N.append(N[-1] + 1)
    idx = {f: i for i, f in enumerate(N)}
    span = max(6, round(float(src.fps)))
    rows, top = [], number(opt, "top", 8, int)
    # 1. light changes over a large part of the picture; cuts count, as they do for the eye
    E, B = flashes(T, span), []
    for i in sorted(range(len(E)), key=lambda i: (-E[i], i)):
        if E[i] > 6 and not any(abs(i - b) < span for _, _, b in B):
            B.append((E[i], max(0, i - span + 1), i))
    for n, a, b in B[:4]:
        rows.append(f"UNSAFE for some viewers: {n} big light changes, up or down, within one second (more than 6), frames {N[a]}-{N[b]} ({clock(src, N[a])})")
    pumps, whole, spots, blinded, shaky = [], [], [], 0, set()
    for a, b, name in L:
        i, j = idx.get(a), idx.get(b)
        if i is not None and j is not None:
            p, m, q, c = trembling(T, S.windows, i, j, name, N, span, src.w)
            pumps, whole, spots, blinded = pumps + p, whole + m, spots + q, blinded + c
    rows += [f"strobing: the light of the whole picture turns up or down {n_} times in a second, frames {a}-{b} ({clock(src, a)}), shot {name}" for a, b, n_, name in pumps]
    spots.sort(key=lambda r: -r[0])
    for v, a, b, name in sorted(whole, reverse=True)[:4]:
        rows.append(f"the whole picture trembles in shot {name}, frames {a}-{b - 1}: grain, line boil or the paper. Meant?")
    for v, a, b, name, (x, y, w, h), secs in spots[:max(0, top - len(rows))]:
        rows.append(f"trembling in shot {name} for about {secs} s, worst in frames {a}-{b - 1}, box={x},{y},{w},{h}, strength {v:.0f}")
    n = len(B) + len(spots) + len(whole)
    more = []
    if spots:
        _, a, b, _, box, _ = spots[0]
        more = [f"To see the first trembling place: filmcheck.py sheet {src.path} look.jpg {a}-{min(a + 11, b - 1)} box={','.join(map(str, box))}"]
    more += [f"Busiest second: {max(E)} big light changes; up to 6 (three flashes) counts as safe."] if not B else []
    more += [f"{blinded} seconds were left out of the search for trembling lines, because the whole picture moves there."] if blinded else []
    left = len(spots) - sum(x.startswith("trembling") for x in rows)
    if "out" in opt:
        with open(out_file(opt["out"], ".csv"), "w", newline="") as fh:
            c = csv.writer(fh)
            c.writerow("kind,first,last,strength,x,y,width,height".split(","))
            c.writerows([["unsafe", N[a], N[b], n_, "", "", "", ""] for n_, a, b in B] + [["strobing", *q[:3], "", "", "", ""] for q in pumps] + [["all trembles", a, b - 1, round(v, 3), "", "", "", ""] for v, a, b, _ in whole]
                        + [["trembles", a, b - 1, round(v, 1), *box] for v, a, b, _, box, _ in spots])
    return tell(rows, f"{len(rows)} place{'s' * (len(rows) > 1)} where something flickers or trembles." if rows else "no dangerous light changes, no strobing, no trembling lines found.", rows + ([f"and {left} weaker ones"] if left > 0 else []),
                "whether a part is meant to be still. Rain, smoke, water, a talking mouth and hand-made line boil also tremble. It is no certified test for photosensitive viewers: red flashes and fine stripes are not measured.", src, more)


# ------------------------------------------------------------------ a part that turns soft for a moment
class Focus:
    """Fed with every picture. Keeps two things of every field: how strong its finest lines are, and what one sees there with half-closed eyes."""

    def __init__(s, t, box=None):
        s.t, s.box, s.fine, s.rough = t, box, [], []

    def feed(s, im):
        if s.box:
            x, y, w, h = s.box
            im = im[y:y + h, x:x + w]
        t, h, w = s.t, im.shape[0] // s.t, im.shape[1] // s.t
        im = im[:h * t, :w * t]
        e = cv2.Laplacian(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), cv2.CV_16S)
        s.fine.append(np.log(cv2.resize(cv2.multiply(e, e, dtype=cv2.CV_32F), (w, h), interpolation=cv2.INTER_AREA) + 3) / 2)
        s.rough.append(cv2.resize(im, (2 * w, 2 * h), interpolation=cv2.INTER_AREA))


def blinks_of(E, R, most, need):
    """One shot: where fields lose (or win) their fine lines from one picture to the next and have them back within `most` pictures, while the same thing stands there.
    -> [(first, stop, how strong the lines are in between: 1 = as before, fields)]"""
    if len(E) < 3:
        return []
    E, (h, w) = np.stack(E), E[0].shape
    d = np.diff(E, axis=0)
    moved = np.stack([cv2.absdiff(a, b).max(2).reshape(h, 2, w, 2).max((1, 3)) for a, b in zip(R, R[1:])])
    way = np.where((np.abs(d) > .22) & (moved < 5), np.sign(d), 0)      # .22: less than 80 of 100 parts of the lines are left
    out = []
    for i in range(len(way)):
        left, step = way[i] != 0, np.abs(d[i])
        for j in range(i + 1, min(len(way), i + most + 1)):
            if not left.any():
                break
            hit = left & (way[j] == -way[i]) & (np.abs(E[j + 1] - E[i]) < .35 * step)
            left &= (np.abs(E[j + 1] - E[i + 1]) < .5 * step) & ~hit      # in between it stays as it is
            for q in (-1, 1):
                m = (hit & (way[i] == q)).astype(np.uint8)
                if m.sum() < need:
                    continue
                n, lab = cv2.connectedComponents(cv2.dilate(m, np.ones((3, 3), np.uint8)))      # something that sways may lie between them
                for p in range(1, n):
                    f = (lab == p) & (m > 0)
                    if f.sum() >= need:
                        out.append((i + 1, j + 1, float(np.exp(np.median(d[i][f]))), f))
    return out


def focus(args):
    pos, opt = options(args, ("shots", "top", "fps", "box", "from", "to"))
    if len(pos) == 4:
        opt["shots"] = pos.pop(1)
    if len(pos) != 3:
        stop("focus needs: SOURCE [SHOTS.csv] OUT.csv OUT.jpg")
    src, out, jpg, box = Source(pos[0], opt.get("fps")), out_file(pos[1], ".csv"), out_file(pos[2], ".jpg", ".jpeg", ".png"), get_box(opt)
    if out.exists() and not out.read_text(errors="replace").startswith("softer_or_sharper,"):
        stop(f"'{out}' exists and is not a list of this command. It could be your shot list, so it is not overwritten. The order is: SOURCE SHOTS.csv OUT.csv OUT.jpg")
    src.check_box(box)
    w = min(src.w, 1920)                                       # large: a small copy has lost the finest lines already
    k = src.w / w
    small = [round(v / k) for v in box] if box else None
    if box and min(small[2:]) < 32:
        stop("that box is too small for this. It needs 32 points each way.")
    S, T, N = Focus(max(8, min([w // 32] + ([min(small[2:]) // 4] if box else []))), small), [], []
    for f, im in src.read(w, start=number(opt, "from", src.numbers[0], int), end=number(opt, "to", src.numbers[-1] + 1, int)):
        S.feed(im)
        T.append(thumb(im if box else S.rough[-1]))            # the small copy is there already
        N.append(f)
    if len(N) < 3:
        stop("fewer than three pictures could be read.")
    if "shots" in opt:
        L = read_shots(opt["shots"], src)
    else:                                                      # not shots_from(): that counts from the first picture of the film, and here only a part may have been read
        e = [0, *(i for i, _ in find_cuts(T)), len(N)]
        L = [(N[x], N[y - 1] + 1, str(i + 1)) for i, (x, y) in enumerate(zip(e, e[1:]))]
        if len(N) < src.count:
            src.notes.append("there is no shot list, so the shots are counted from the start of the part that was read")
    need, most, G = max(3, round(.01 * S.fine[0].size)), max(2, round(float(src.fps) / 2)), []
    for a, b, name in L:
        i, j = bisect_left(N, a), bisect_left(N, b)
        for p, q, v, m in sorted(blinks_of(S.fine[i:j], S.rough[i:j], most, need), key=lambda r: r[1] - r[0]):
            g = next((g for g in G if g["shot"] == name and (g["fields"] & m).sum() > .3 * m.sum()), None)
            if g is None:
                G.append(g := dict(shot=name, fields=m.copy(), soft=v < 1, at=[]))
            if g["soft"] == (v < 1):                           # soft and sharp in turn: the shorter of the two is the fault
                g["fields"] |= m
                g["at"].append((i + p, i + q, v, m))
    for g in G:
        (ys, xs), (x, y) = np.where(g["fields"]), box[:2] if box else (0, 0)
        g["box"] = [round(x + xs.min() * S.t * k), round(y + ys.min() * S.t * k), round((xs.max() + 1 - xs.min()) * S.t * k), round((ys.max() + 1 - ys.min()) * S.t * k)]
        g["at"].sort(key=lambda r: r[0])
        g["worst"] = max(g["at"], key=lambda r: abs(np.log(r[2])))
        g["word"] = "softer" if g["soft"] else "sharper"
    G.sort(key=lambda g: -sum(abs(np.log(v)) * m.sum() for *_, v, m in g["at"]))
    with open(out, "w", newline="") as fh:
        c = csv.writer(fh)
        c.writerow("softer_or_sharper,shot,first,last,lines_percent,x,y,width,height".split(","))
        c.writerows([g["word"], g["shot"], N[p], N[q - 1], round(100 * v), *g["box"]] for g in G for p, q, v, _ in g["at"])
    top = G[:number(opt, "top", 12, int)]
    if top:
        write(jpg, tiles([c for i, g in enumerate(top) for c in focus_row(src, f"#{i + 1}  ", g, N, S.t * k, box)], 3))
    elif jpg.exists():
        jpg.unlink()
    spans = lambda g: ", ".join(str(N[p]) if q - p == 1 else f"{N[p]}-{N[q - 1]}" for p, q, *_ in g["at"][:10]) + (f" and {len(g['at']) - 10} more" if len(g["at"]) > 10 else "")
    rows = [f"{i + 1}. shot {g['shot']}, {g['word']} for a moment, {len(g['at'])} time{'s' * (len(g['at']) > 1)}: frames {spans(g)} (first at {clock(src, N[g['at'][0][0]])}), box={','.join(map(str, g['box']))}, "
            f"its fine lines have {100 * g['worst'][2]:.0f}% of their strength there" for i, g in enumerate(top)]
    line = f"{len(G)} part{'s' * (len(G) > 1)} of the picture turn{'s' * (len(G) == 1)} soft or sharp for a moment and back, although nothing moves there. On {jpg}: before, during, after, twice as large as in the film." if G else \
        f"no part of the picture turns soft or sharp for a moment ({len(N)} pictures read{', only inside the box' if box else ''})."
    return tell(G, line, rows, "a part that is soft or sharp all the time, one that changes slowly or stays changed, and one in which something moves or the light changes at the same moment. Thin rays, rain and sparks that are there for one drawing look to it like a part that turns sharp. Parts smaller than about 1% of the picture are left out; box= looks closer. Give it the print: a small copy that was squeezed hard turns soft like this by itself.", src,
                [f"All {len(G)} are in {out}."] if len(G) > len(rows) else [])


def focus_row(src, no, g, N, t, box):
    """Three pictures of the middle of one part, large. Made smaller, soft and sharp would look the same."""
    p, q, _, m = g["worst"]
    ys, xs = np.where(m)
    n = int(np.argmin((xs - xs.mean()) ** 2 + (ys - ys.mean()) ** 2))
    x, y = [(box[i] if box else 0) + (v[n] + .5) * t for i, v in enumerate((xs, ys))]
    w, h = min(src.w, 240), min(src.h, 150)
    near = [int(min(max(x - w / 2, 0), src.w - w)), int(min(max(y - h / 2, 0), src.h - h)), w, h]
    f = [N[p - 1], N[p], N[q]]
    got = src.grab(f, 480, near)
    return [label(got[z].copy() if z in got else np.full((src.size(480, near)[1], 480, 3), 60, np.uint8), f"{no if i == 0 else ''}{z} {('before', g['word'], 'after')[i]}") for i, z in enumerate(f)]


# ------------------------------------------------------------------ holds
class Holds:
    def __init__(s):
        s.first, s.runs, s.dark = None, [], []

    def feed(s, i, im):
        x = cv2.GaussianBlur(im, (3, 3), 0)
        s.dark.append(float(np.percentile(x, 99.5)) < 14)
        if s.first is None or np.count_nonzero(cv2.absdiff(x, s.first).max(2) > 9) >= 4:
            s.first = x                                        # compared with the start of the hold, so a slow drift ends it
            s.runs.append([i, i + 1])
        else:
            s.runs[-1][1] = i + 1

    def black(s):
        out = []
        for i, d in enumerate(s.dark):
            if d and out and out[-1][1] == i:
                out[-1][1] = i + 1
            elif d:
                out.append([i, i + 1])
        return out


def holds(args):
    pos, opt = options(args, ("shots", "min", "fps"))
    if len(pos) == 2:
        opt["shots"] = pos.pop()
    if len(pos) != 1:
        stop("holds needs: SOURCE [SHOTS.csv]")
    src, least = Source(pos[0], opt.get("fps")), number(opt, "min", 2.0)
    H, N = Holds(), []
    for f, im in src.read(480):
        H.feed(len(N), im)
        N.append(f)
    if not N:
        stop("not one picture could be read.")
    L = read_shots(opt["shots"], src) if "shots" in opt else []
    F = float(src.fps)
    R = sorted((r for r in H.runs if (r[1] - r[0]) / F >= least), key=lambda r: r[0] - r[1])
    name = lambda f: next((f", shot {n} (frames {a}-{b - 1})" for a, b, n in L if a <= f < b), "")
    rows = [f"{(b - a) / F:.1f} s: frames {N[a]}-{N[b - 1]} ({clock(src, N[a])}){', black' if all(H.dark[a:b]) else ''}{name(N[a])}" for a, b in R[:14]]
    n = np.array([b - a for a, b in H.runs])
    return tell(R, f"{len(R)} stretch{'es' * (len(R) > 1)} of {least:g} s or more in which nothing moves, longest first." if R else f"nothing stands still for {least:g} s or more. The longest hold is {n.max() / F:.1f} s.", rows + ([f"and {len(R) - 14} shorter ones"] if len(R) > 14 else []),
                "whether a hold is meant. A held pose under a line of speech can be right; a frozen picture is not. Movement smaller than about 8 pixels of a 1920 wide picture may count as still.", src,
                [f"{len(n)} different drawings in {len(N)} frames."])


# ------------------------------------------------------------------ the voices
def read_lines(path):
    """[(first, stop, text)] from a csv with the columns first,stop and, if you like, text."""
    with open(path, newline="", encoding="utf-8-sig") as h:
        rows = list(csv.DictReader(h))
    if not rows or not {"first", "stop"} <= {(k or "").strip().lower() for k in rows[0]}:
        stop(f"'{path}' needs the columns first,stop and, if you like, text.")
    try:
        return [(int(q["first"]), int(q["stop"]), (q.get("text") or "").strip()) for q in ({(k or "").strip().lower(): v for k, v in w.items()} for w in rows)]
    except (TypeError, ValueError):
        stop(f"in '{path}' first and stop have to be whole numbers.")


def accents(args):
    """On which frames is a voice loudest? A body that answers a word has to be there on that frame."""
    pos, opt = options(args, ("fps", "from", "to"))
    if not 1 <= len(pos) <= 3 or not Path(pos[0]).is_file():
        stop("accents needs: SOUND [LINES.csv] [OUT.csv], and SOUND has to be a file.")
    fps, rate = number(opt, "fps", 24), 48000
    if not 1 <= fps <= 120:
        stop("fps= needs a number between 1 and 120.")
    r = run([FF, "-v", "error", "-i", pos[0], "-vn", "-ac", "1", "-ar", str(rate), "-af", "highpass=f=120", "-f", "f32le", "-"])
    x = np.frombuffer(r.stdout[:len(r.stdout) // 4 * 4], "<f4")
    N = int(len(x) / rate * fps)
    if r.returncode or N < 4:
        stop(f"there is no sound to read in '{pos[0]}'. {r.stderr.decode(errors='replace').strip()[:160]}")
    edge = (np.arange(N + 1) * rate / fps).astype(int)
    total = np.concatenate([[0.], np.cumsum(x.astype("f8") ** 2)])
    db = 10 * np.log10((total[edge[1:]] - total[edge[:-1]]) / np.diff(edge) + 1e-10)
    s = np.convolve(np.pad(db, 1, "edge"), [.25, .5, .25], "valid")                         # a syllable is longer than a frame
    a0, b0 = int(number(opt, "from", 0)), int(number(opt, "to", N))
    known = len(pos) > 1 and Path(pos[1]).is_file()
    if len(pos) == 3 and not known:
        stop(f"there is no file '{pos[1]}'.")
    if known:
        L = read_lines(pos[1])
    else:                                                                                   # stretches of speech between pauses of a third of a second
        loud = s > max(np.percentile(s, 95) - 26, -58)
        L, gap = [], round(fps / 3)
        for f in np.flatnonzero(loud):
            if L and f - L[-1][1] <= gap:
                L[-1][1] = int(f) + 1
            else:
                L.append([int(f), int(f) + 1])
        L = [(a, b, "") for a, b in L if b - a >= fps / 4]
    out, near = [], max(2, round(fps * .45))
    for a, b, text in L:
        a, b = max(a, 0), min(b, N)
        if b <= a0 or a >= b0 or b - a < 3:
            continue
        seg = s[a:b]
        tops = [i for i in range(len(seg)) if seg[i] > seg.max() - 11 and seg[i] >= seg[max(i - 1, 0)] and (i + 1 == len(seg) or seg[i] > seg[i + 1])]
        keep = []
        for i in sorted(tops, key=lambda i: -seg[i]):
            if all(abs(i - j) >= near for j in keep):
                keep.append(i)
        keep = keep[:max(1, round(len(seg) / fps))] or [int(seg.argmax())]
        out.append((a, b, a + keep[0], " ".join(str(a + i) for i in sorted(keep)), text))
    if not out:
        return tell(0, "no speech found there.", (), "whether there is any. Very quiet voices may be missed; give the lines yourself in LINES.csv.")
    to = pos[-1] if len(pos) == 3 or (len(pos) == 2 and not known) else ""
    if to:
        with open(out_file(to, ".csv"), "w", newline="", encoding="utf-8") as h:
            w = csv.writer(h)
            w.writerow(["first", "stop", "strongest", "stressed", "text"])
            w.writerows(out)
    rows = [f"{a}-{b - 1}: strongest {k}, stressed {all_}{'  ' + text[:70] if text else ''}" for a, b, k, all_, text in out[:40]]
    return tell(0, f"{len(out)} {'line' if known else 'stretch'}{('s' if known else 'es') * (len(out) > 1)} of speech{', written to ' + to if to else ''}.", rows + ([f"and {len(out) - 40} more"] if len(out) > 40 else []),
                "which word matters. The loudest word is often the one, but the meaning decides. Music and noise under the voices count as voice.")


# ------------------------------------------------------------------ the finished file
def movie(args):
    pos, opt = options(args, ("frames", "fps", "size", "loud", "peak", "captions", "sound"))
    if len(pos) != 1:
        stop("movie needs: FILE [frames= fps= size= loud= peak= captions=yes sound=no]")
    src = Source(pos[0])
    if src.kind != "movie":
        stop("this command wants a movie file. For a folder of pictures use shots, pops or holds.")
    bad, good, v, st = [], [], src.video, src.info["streams"]

    def line(ok, text):
        (good if ok else bad).append(text)
    snd = next((x for x in st if x["codec_type"] == "audio"), None)
    sub = [x for x in st if x["codec_type"] == "subtitle"]
    # one pass through the file: every picture small, all sound, all complaints of the decoder
    w, h = src.size(480)
    cmd = [FF, "-hide_banner", "-nostdin", "-nostats", "-loglevel", "level+info", "-threads", "3", "-i", str(src.path), "-map", "0:v:0", "-vf", f"scale={w}:{h}:flags=area,setsar=1,format=bgr24", "-fps_mode", "passthrough", "-f", "rawvideo", "pipe:1"]
    if snd:
        cmd += ["-map", "0:a:0", "-af", "ebur128=peak=true:framelog=verbose,silencedetect=n=-60dB:d=3", "-f", "null", "-"]
    H, n = Holds(), 0
    with tempfile.TemporaryFile() as log:
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=log, stdin=subprocess.DEVNULL, bufsize=w * h * 6)
        while len(b := p.stdout.read(w * h * 3)) == w * h * 3:
            H.feed(n, np.frombuffer(b, np.uint8).reshape(h, w, 3))
            n += 1
        p.wait()
        log.seek(0)
        said = log.read().decode(errors="replace")
    faults = [x for x in said.splitlines() if re.search(r"\[(error|fatal|panic)\]", x) or "corrupt" in x.lower()]
    line(not faults and p.returncode == 0, "decodes to the end without errors" if not faults and p.returncode == 0 else f"{len(faults)} errors while decoding; the first: {re.sub(r'^(.[^]]*. )+', '', faults[0])[:110] if faults else 'the decoder gave up'}")
    want = number(opt, "frames", src.count, int)
    line(n == want == src.count, f"{n} pictures" + (", as wanted" if "frames" in opt and n == want else "") if n == want == src.count else f"{n} pictures could be decoded; {f'{want} wanted' if 'frames' in opt else ''}{', ' if 'frames' in opt and src.count != want else ''}{f'the file says {src.count}' if src.count != want or 'frames' not in opt else ''}")
    # times of pictures, sound and captions
    r = run([FP, "-v", "error", "-show_entries", "packet=stream_index,pts_time,duration_time,size", "-of", "csv=p=0", src.path], text=True).stdout
    pk = {}
    for x in r.splitlines():
        c = x.split(",")
        try:
            pk.setdefault(int(c[0]), []).append((float(c[1]), float(c[2]) if c[2] not in ("N/A", "") else 0., int(c[3])))
        except (ValueError, IndexError):
            pass
    t = np.sort([a for a, *_ in pk.get(v["index"], [])])
    F = float(src.fps)
    if len(t) > 1:
        g = np.diff(t) * F
        odd = int(((g < .6) | (g > 1.4)).sum())
        line(odd == 0, "every picture is shown equally long" if odd == 0 else f"{odd} pictures are shown too long or too short, the first near frame {int(np.argmax((g < .6) | (g > 1.4)))}")
    ask = float(Fraction(opt["fps"])) if re.fullmatch(r"[\d.]+(/\d+)?", opt.get("fps", "")) else stop("fps= needs a number.") if "fps" in opt else F
    line(abs(F - ask) < .002, f"{F:g} pictures a second" + ("" if abs(F - ask) < .002 else f", {ask:g} wanted"))
    size = f"{src.w}x{src.h}"
    line(opt.get("size", size) == size, f"size {size}" + ("" if opt.get("size", size) == size else f", {opt['size']} wanted"))
    line(v.get("pix_fmt") in ("yuv420p", "yuvj420p"), f"picture code {v['codec_name']} {v.get('pix_fmt')}" + ("" if v.get("pix_fmt") in ("yuv420p", "yuvj420p") else ": good enough for a master, but many phones and browsers cannot play it"))
    tag = [v.get(k, "missing") for k in ("color_space", "color_primaries", "color_transfer", "color_range")]
    miss = tag[0] in ("missing", "unknown")
    line(not miss, f"colour tags: matrix {tag[0]}, primaries {tag[1]}, transfer {tag[2]}, range {tag[3]}" + (" (no matrix: players will guess, and colours can shift)" if miss else ""))
    end = (t[-1] + 1 / F) if len(t) else 0
    if snd is None:
        line(opt.get("sound") == "no", "there is no sound" + (", as wanted" if opt.get("sound") == "no" else ""))
    else:
        a = pk.get(snd["index"], [(0, 0, 0)])
        off = max(x + d for x, d, _ in a) - end
        line(abs(off) <= .1, "sound is as long as the picture" if abs(off) <= .1 else f"sound ends {abs(off):.2f} s {'after' if off > 0 else 'before'} the picture")
        s = said[said.rfind("Summary:"):]
        get = lambda k: float(m[1]) if (m := re.search(k + r":\s+(-?(?:[\d.]+|inf))", s)) else None
        I, pk_ = get("I"), get("Peak")
        if I is None or I <= -69:
            line(False, "the sound track is silent")
        else:
            aim = number(opt, "loud", I)
            line(abs(I - aim) <= 1, f"loudness {I:.1f} LUFS" + ("" if abs(I - aim) <= 1 else f", {aim:g} wanted (1 up or down is fine)"))
            top = number(opt, "peak", 0.)
            line(pk_ is not None and pk_ <= top + .05, f"highest peak {pk_} dBTP" + ("" if pk_ is not None and pk_ <= top + .05 else f", over the limit of {top:g}: it can crackle"))
        for x, d in re.findall(r"silence_end: ([\d.]+) \| silence_duration: ([\d.]+)", said)[:3]:
            good.append(f"no sound at all for {float(d):.1f} s, up to {int(float(x) // 60)}:{float(x) % 60:04.1f}. Meant?")
    caps = sum(sum(z > 2 for *_, z in pk.get(x["index"], [])) for x in sub)
    line(not (opt.get("captions") == "yes" and not caps) and not (sub and not caps), f"{caps} captions in the file" if caps else "no captions in the file" + (", but an empty caption track" if sub else ""))
    for a, b in H.black():
        inside = a > 0 and b < n
        text = f"black for {b - a} frame{'s' * (b - a > 1)}, frames {a}-{b - 1} ({clock(src, a)})"
        line(not inside or 3 < b - a <= 2 * F, text + (": a hole in the film?" if inside and b - a <= 3 else ""))
    ice = [(a, b) for a, b in H.runs if (b - a) / F >= 5 and not all(H.dark[a:b])]
    for a, b in ice[:4]:
        line(False, f"frozen for {(b - a) / F:.1f} s, frames {a}-{b - 1} ({clock(src, a)}). Meant?")
    return tell(bad, f"{len(bad)} thing{'s' * (len(bad) > 1)} to look at in {src.path.name}." if bad else f"{src.path.name} is sound: {n / F:.1f} s, {src.path.stat().st_size / 2 ** 20:.1f} MiB.", ["LOOK  " + x for x in bad] + ["ok    " + x for x in good],
                "whether the pictures are the right ones (use 'same'), whether sound and picture are in step, or how it looks and sounds. Watch it once.", src)


# ------------------------------------------------------------------ was the film put together right?
def same(args):
    pos, opt = options(args, ("fps",))
    if len(pos) < 2:
        stop("same needs: FILE PART [PART ...] in the order in which they were joined")
    film, parts = Source(pos[0], opt.get("fps")), [Source(p, opt.get("fps")) for p in pos[1:]]
    w, h = film.size(240)
    prep = lambda im: cv2.blur(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), (5, 5)).astype(np.int16)
    tiny = lambda g: cv2.resize(g, (48, 27), interpolation=cv2.INTER_AREA)
    A, first = [], []                                          # small pictures of the film, and the comparison that runs along
    it, ended = film.read(w, h), False
    res = []
    for k, part in enumerate(parts):
        B, bad, tone = [], [], []
        for _, im in part.read(w, h):
            g = prep(im)
            B.append(tiny(g))
            f = None if ended else next(it, None)
            if f is None:
                ended = True
                bad.append(len(B) - 1)
                continue
            a = prep(f[1])
            A.append(tiny(a))
            d = a - g
            tone.append(float(np.abs(d).mean()))
            if np.abs(d - int(np.median(d))).max() > 16:
                bad.append(len(B) - 1)
        first.append(sum(len(r[0]) for r in res))
        res.append((B, bad, float(np.mean(tone)) if tone else 0.))
    for _, im in (() if ended else it):
        A.append(tiny(prep(im)))
    total, n = sum(len(r[0]) for r in res), len(A)
    if not n or not total:
        stop("no pictures could be read.")
    A = np.stack(A)
    rows, wrong = [], 0
    if n != total:
        rows.append(f"the film has {n} pictures, the parts have {total} together: {abs(n - total)} {'too many' if n > total else 'missing'}")
    for k, ((B, bad, tone), o) in enumerate(zip(res, first)):
        name = f"part {k + 1} ({parts[k].path.name})"
        if not B:
            rows.append(f"{name} has no pictures")
        elif bad:
            wrong += 1
            B = np.stack(B)

            def place(a, b):                                   # where in the film do pictures a..b of this part fit best?
                i = np.unique(np.linspace(a, b - 1, min(24, b - a)).astype(int))
                offs = np.arange(-i[0], n - i[-1])
                e = np.array([np.abs(A[s + i] - B[i]).mean() for s in offs]) if len(offs) > 0 else np.array([99.])
                j = min(np.flatnonzero(e <= e.min() + .05), key=lambda q: abs(offs[q] - o)) if len(offs) > 0 else 0
                return (int(offs[j]) if len(offs) > 0 else o), float(e[j])
            head, tail = place(0, max(1, min(bad[0], len(B)))) if bad[0] > 4 else (None, 0), place(bad[0], min(len(B), bad[0] + 48))
            s, e = tail
            if len(bad) <= 2 and len(B) > 6:
                rows.append(f"{name}: {len(bad)} picture{'s' * (len(bad) > 1)} differ, film frame {', '.join(str(o + b) for b in bad)}. Look with: pair")
            elif e > 6:
                rows.append(f"{name} is not in the film as it is now; it differs from film frame {o + bad[0]} on")
            elif s == o:
                rows.append(f"{name}: {len(bad)} of {len(B)} pictures differ a little, the first at film frame {o + bad[0]}. An older version of the part?")
            elif head[0] is not None:
                rows.append(f"{name} is in step until film frame {o + bad[0] - 1}, then the film is {abs(s - o)} picture{'s' * (abs(s - o) > 1)} {'late: something is doubled or added' if s > o else 'early: something is missing'} there")
            else:
                rows.append(f"{name} starts at film frame {s}, but should start at {o}")
        elif tone > 5:
            rows.append(f"{name}: the right pictures, but the colours or the light differ all over ({tone:.0f} of 255)")
    return tell(rows, f"the film shows its {len(parts)} part{'s' * (len(parts) > 1)} in order, all {n} pictures." if not rows else f"{len(rows)} thing{'s' * (len(rows) > 1)} do{'es' * (len(rows) == 1)} not fit.", rows,
                "two held pictures that changed places, or changes smaller than about 20 pixels of a 1920 wide picture. It does not listen to the sound.", film)


def busy(im):
    """How much goes on in a picture? -> (small shapes on ten thousand points, part of it that is edge in %, part of it that is large and calm in %). Only for two versions of the SAME shot: between different shots the numbers say nothing."""
    im = cv2.resize(im, (854, max(2, round(854 * im.shape[0] / im.shape[1]))), interpolation=cv2.INTER_AREA)
    s = cv2.bilateralFilter(cv2.bilateralFilter(im, 7, 22, 5), 7, 22, 5)
    q = (cv2.cvtColor(s, cv2.COLOR_BGR2LAB) // np.array([10, 8, 8], np.uint8)).astype(np.int32)
    paint, n, small, large = q[..., 0] * 10000 + q[..., 1] * 100 + q[..., 2], q.shape[0] * q.shape[1], 0, 0
    for v in np.unique(paint):                                 # joined points of nearly one paint
        a = cv2.connectedComponentsWithStats((paint == v).astype(np.uint8), connectivity=4)[2][1:, 4]
        small, large = small + int(((a >= 12) & (a < 250)).sum()), large + int(a[a >= n * .004].sum())
    return small / n * 1e4, 100 * float((cv2.Canny(cv2.cvtColor(s, cv2.COLOR_BGR2GRAY), 40, 100) > 0).mean()), 100 * large / n


def changed(args):
    """Two versions of one film: which shots do not look the same any more? Frame numbers are those of the new version."""
    pos, opt = options(args, ("shots", "top", "from", "to", "offset", "fps", "near"))
    if len(pos) == 5:
        opt["shots"] = pos.pop(2)
    if len(pos) != 4:
        stop("changed needs: OLD NEW [SHOTS.csv] OUT.csv OUT.jpg")
    near = opt.get("near") == "yes"
    if near and "shots" in opt:
        stop("near=yes looks at one shot after a repair, picture by picture. It needs no shot list; from= and to= name the piece.")
    A, B, out, jpg = Source(pos[0], opt.get("fps")), Source(pos[1], opt.get("fps")), out_file(pos[2], ".csv"), out_file(pos[3], ".jpg", ".jpeg", ".png")
    if out.exists() and not out.read_text(errors="replace").startswith("picture,points," if near else "first,stop,changed,"):
        stop(f"'{out}' exists and is not a list of changes. It could be your shot list, so it is not overwritten. The order is: OLD NEW SHOTS.csv OUT.csv OUT.jpg")
    part, k = "from" in opt or "to" in opt, number(opt, "offset", 0, int)
    if part and "shots" not in opt and not near:
        stop("from= and to= need a shot list, because the cuts are found in the whole film. Make one with 'shots'.")
    lo = max(number(opt, "from", B.numbers[0], int), B.numbers[0], A.numbers[0] + k)
    hi = min(number(opt, "to", B.numbers[-1] + 1, int), B.numbers[-1] + 1, A.numbers[-1] + 1 + k)
    if lo >= hi:
        stop("the two versions have no frames in common there.")
    if near:
        return changed_near(A, B, out, jpg, lo, hi, k, number(opt, "top", 8, int))
    w = 320
    grey = lambda im: cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)
    N, D, at, T = [], [], [], []
    for (f, a), (g, b) in zip(A.read(w, B.size(w)[1], lo - k, hi - k), B.read(w, None, lo, hi)):
        if f + k != g:
            stop(f"a picture is missing near frame {g}. Both versions must be complete to be compared.")
        m = cv2.blur(np.abs(grey(a) - grey(b)), (9, 9))        # compression makes grain; only what covers a small patch counts
        y, x = np.unravel_index(int(m.argmax()), m.shape)
        N.append(g)
        D.append(float(m.max()))
        at.append((int(x), int(y)))
        if "shots" not in opt:
            T.append(thumb(b))
    if not N:
        stop("not one picture could be read.")
    L, D = read_shots(opt["shots"], B) if "shots" in opt else shots_from(T, B), np.array(D)
    G, seen = [], 0
    for a, b, name in L:
        i = [j for j in range(max(a, N[0]) - N[0], min(b, N[-1] + 1) - N[0]) if D[j] > 8]
        seen += max(a, N[0]) < min(b, N[-1] + 1)
        if i:
            t = max(i, key=lambda j: D[j])
            G.append(dict(first=a, stop=b, changed=len(i), first_changed=N[i[0]], last_changed=N[i[-1]], strongest=N[t], strength=round(D[t]), x=round(at[t][0] * B.w / w), y=round(at[t][1] * B.w / w), shot=name))
    with open(out, "w", newline="") as fh:
        c = csv.DictWriter(fh, "first,stop,changed,first_changed,last_changed,strongest,strength,x,y,shot".split(","))
        c.writeheader()
        c.writerows(G)
    n, top = number(opt, "top", 24, int), []
    if G:
        top = sorted(sorted(G, key=lambda r: -r["changed"] * min(r["strength"], 60))[:n], key=lambda r: r["first"])
        F = [r["strongest"] for r in top]
        size = B.size(384)
        old, now = A.grab([f - k for f in F], 384), B.grab(F, 384)
        cells = [np.hstack([cv2.copyMakeBorder(label(fit(im, *size).copy(), t), 0, 0, 0, e, cv2.BORDER_CONSTANT, value=DARK)
                            for im, t, e in ((old[f - k], f"old {f - k}", 2), (now[f], f"new {f}", 8))]) for f in F]
        pages(jpg, cells, min(2, len(cells)), 12)
    elif jpg.exists():
        jpg.unlink()
    if A.count != B.count:
        B.notes.append(f"the old version has {A.count} pictures, the new one {B.count}. Behind the place where something was put in or taken out, everything looks changed: go piece by piece with from=, to= and offset= (new number minus old number)")
    total, many = sum(r["changed"] for r in G), len(G)
    rows = [f"{r['first']}-{r['stop'] - 1}: {r['changed']} pictures, {r['first_changed']} to {r['last_changed']}, most at {r['strongest']}, x {r['x']} y {r['y']}" for r in G[:12]]
    if G:                                                      # information, no judgement: a new version may well be the busier one and the better one
        F = [r["strongest"] for r in G[:12]]
        old, now = A.grab([f - k for f in F], 854), B.grab(F, 854)
        for i, f in enumerate(F):
            (a, b, c), (x, y, z) = busy(old[f - k]), busy(now[f])
            rows[i] += f". How busy, old > new: small shapes {a:.1f} > {x:.1f}, edges {b:.1f} > {y:.1f} %, large calm areas {c:.0f} > {z:.0f} %"
    line = f"{many} of {seen} shots look{'s' * (many == 1)} different: {total} of {len(N)} pictures. {'It is' if many == 1 else 'They are' if many <= n else f'The {n} with the most are'} on {jpg}: old and new." if G else f"no shot looks different ({len(N)} pictures compared)."
    return tell(G, line, rows, "whether a change is better, and whether it was meant. Ask at every shot: did somebody work on it? If nobody did, a shared part has changed. It misses changes smaller than about 30 pixels of a 1920 wide picture, and it does not listen to the sound.", B,
                [f"All {many} are in {out}."] if many > len(rows) else [])


def changed_near(A, B, out, jpg, lo, hi, k, top):
    """One shot after a repair: every picture that is not the same any more, how much of it and where, and the largest changes cut out, old above new. It sees a thumb and a thin line."""
    w = min(960, B.w)
    h, r, seen, G = B.size(w)[1], B.w / w, 0, []
    for (f, a), (g, b) in zip(A.read(w, h, lo - k, hi - k), B.read(w, h, lo, hi)):
        if f + k != g:
            stop(f"a picture is missing near frame {g}. Both versions must be complete to be compared.")
        m, seen = cv2.blur(cv2.absdiff(a, b).max(2), (3, 3)) > 26, seen + 1
        if m.sum() > 60 * (w / 1920) ** 2:                     # less is the noise of packing
            y, x = np.nonzero(m)
            G.append(dict(picture=g, points=round(int(m.sum()) * (1920 / w) ** 2), left=int(x.min() * r), top=int(y.min() * r), width=round((x.max() - x.min() + 1) * r), height=round((y.max() - y.min() + 1) * r)))
    if not seen:
        stop("not one picture could be read.")
    with open(out, "w", newline="") as fh:
        c = csv.DictWriter(fh, "picture,points,left,top,width,height".split(","))
        c.writeheader()
        c.writerows(G)
    if A.count != B.count:
        B.notes.append(f"the old version has {A.count} pictures, the new one {B.count}")
    if not G:
        if jpg.exists():
            jpg.unlink()
        return tell(G, f"{seen} pictures, and all look the same in both versions.", (), "whether the repair is in at all. If something was changed here, this is the old print.", B)
    pick = []
    for q in sorted(G, key=lambda q: -q["points"]):            # a drawing often stands for two pictures: one of them is enough
        if len(pick) < top and all(abs(q["picture"] - p["picture"]) > 1 for p in pick):
            pick.append(q)
    cells = []
    for q in sorted(pick, key=lambda q: q["picture"]):
        f, side = q["picture"], int(min(max(1.5 * q["width"], 1.5 * q["height"], .22 * B.w), B.w, B.h))      # with something round it, so that one knows where one is
        box = [min(max(0, a + n // 2 - side // 2), full - side) for a, n, full in ((q["left"], q["width"], B.w), (q["top"], q["height"], B.h))] + [side, side]
        old, now = A.grab([f - k], 460, [int(v * A.w / B.w) for v in box])[f - k], B.grab([f], 460, box)[f]
        cells.append(np.vstack([label(fit(old, 460, 460).copy(), f"old {f - k}"), np.full((3, 460, 3), 90, np.uint8), label(now.copy(), f"new {f}")]))
    ps = pages(jpg, cells, min(4, len(cells)), 4)
    rows = [f"picture {q['picture']}: {q['points']} points, box={q['left']},{q['top']},{q['width']},{q['height']}" for q in G[:12]]
    return tell(G, f"{len(G)} of {seen} pictures differ: {brief([q['picture'] for q in G])}. The largest changes are on {files(ps)}, old above new.", rows,
                "whether it is better. Ask at every box: was this ordered? A change beside the place that was repaired is one that nobody wanted. Both versions must be packed alike, else every edge differs a little.", B,
                [f"All {len(G)} are in {out}."] if len(G) > len(rows) else [])


# ------------------------------------------------------------------ pictures for a reader who knows nothing
NEUTRAL = re.compile(r"(set|pictures|images|batch|group|folder)?[-_ ]?(\d{1,3}|[a-z])?")


def key_beside(out, opt, ending):
    """A folder that tells the reader nothing, and the place of the key outside it."""
    if not NEUTRAL.fullmatch(out.name.lower()):
        stop(f"the folder name '{out.name}' could tell the reader something. Call it set-1, set-2 and so on.")
    if out.exists() and any(out.iterdir()):
        stop(f"the folder '{out.name}' is not empty. Take a new one, so that old pictures do not mix in.")
    key = Path(opt["key"]).resolve() if "key" in opt else out.parent / f"KEEP-AWAY-{out.name}{ending}"
    if out == key.parent or out in key.parents:
        stop("the key must not be inside the folder that the reader gets.")
    return key


def names_film(src, out):
    """What to say if the path to the folder gives the film away."""
    plain = "film films movie movies video videos frames pictures images final master render renders output export deliverables release parts folder scene scenes shot shots clip the and with from".split()
    words = {x for x in re.findall(r"[a-z]{4,}", (src.path.stem + " " + src.path.resolve().parent.name).lower()) if x not in plain}
    leak = [p.name for p in out.parents if any(x in p.name.lower() for x in words)]
    return [f"the path to the folder names the film ('{leak[0]}'). Copy the folder to a place with a neutral path before you hand it over"] if leak else []


def blind(args):
    pos, opt = options(args, ("w", "box", "key", "shuffle", "fps"))
    if len(pos) < 3:
        stop("blind needs: SOURCE OUTDIR FRAMES")
    src, out, box = Source(pos[0], opt.get("fps")), Path(pos[1]).resolve(), get_box(opt)
    src.check_box(box)
    key = key_beside(out, opt, ".csv")
    F = frames_of(pos[2:], src)
    if len(F) > 200:
        stop(f"that would be {len(F)} pictures. At most 200.")
    if opt.get("shuffle") == "yes":
        np.random.default_rng().shuffle(F)
    got = src.grab(F, number(opt, "w", min(1280, box[2] if box else src.w), int), box)
    gone = [f for f in F if f not in got]
    if len(gone) == len(F):
        stop(f"none of these frames exist. The film has {src.numbers[0]} to {src.numbers[-1]}.")
    out.mkdir(parents=True, exist_ok=True)
    key.parent.mkdir(parents=True, exist_ok=True)
    F = [f for f in F if f in got]
    with open(key, "w", newline="") as fh:
        c = csv.writer(fh)
        c.writerow(["picture", "frame", "time", "film"])
        for i, f in enumerate(F):
            write(out / f"{i + 1}.jpg", got[f])
            c.writerow([f"{i + 1}.jpg", f, clock(src, f), src.path.name])
    leak = names_film(src, out)
    rows = [f"the key is {key}. The reader must not see it.", *leak]
    if gone:
        rows.append(f"these frames do not exist: {brief(gone)}")
    return tell(leak or gone, f"{len(F)} pictures, 1.jpg to {len(F)}.jpg, in {out}." , rows,
                "whether a picture gives itself away: a title, a caption or a sign inside it. Open every picture once. The reader also sees the path of the folder; if it names the film or the question, copy the folder elsewhere. Ask the reader open questions, for example: whose hands are these?", src)


# ------------------------------------------------------------------ somebody who has never seen the film
ASK = """# You are seeing this film for the first time

You know nothing about it.{about} Read nothing but this page and the picture pages below: no notes, no script, no code, no other file, also none that lies in the same folder.

The film in still pictures, {rate}, each with a plain number and its time{words}. Look at them in order and large:

{pages}

Do not go back to change an answer.

Then write into {answer} (if that file is there already, do not open it: take answer-b.md, then answer-c.md). First line: how many picture pages there are, how many of them you have looked at, and what you had heard or read about this film before.

{questions}

Be exact. A polite answer is of no use. Do not suggest repairs. Your last message: what happens, where you were lost, where you were bored and what looked wrong, in short.
"""
STORY = "What happens, in six sentences, as you would tell a friend."
ALWAYS = ["Every moment where you were lost or had to guess, with the number of the picture.",
          "The best moment, and why. Whatever went by too fast.",
          "Stretches where you would have looked at your phone, with numbers.",
          "Anything that looks like a mistake in the drawing, with the number of the picture. If you think it is meant, say so. Look at hands, arms, necks, and at who stands in front of whom. And: what is whole again that was broken, or back again that was gone?"]
KEY = """# Key to {name}. For the maker, never for the reader

**Fill in the first three lists before you read an answer.** Afterwards you will believe that you meant what the reader saw.

Must have arrived, the most important first (three or four points, no more):

1.

Would be bad (a wrong story that somebody could read out of these pictures):

-

May be missed (small things for the second time):

-

Cannot arrive: a movement, a noise, the tone of a voice. The reader has still pictures.

| pictures | frames | time | {what} |
|---|---|---|---|
{rows}

When the answer is there: a point of the first list that has not arrived is a fault of the film, not of the reader. Change the picture, never the question. Then ask somebody new: this reader is no longer a stranger.
"""


def heard(path, src):
    """[(first, stop, word)] in pictures. From an .srt or .vtt file, from a csv (first,stop,text), else from the captions inside the movie. The words of a whole line are spread over it by their length."""
    if path and Path(path).suffix.lower() == ".csv":
        if not Path(path).is_file():
            stop(f"there is no file '{path}'.")
        L = read_lines(path)
    elif path or src.kind == "movie":
        import screening
        L = [(a * float(src.fps), b * float(src.fps), re.sub(r"<[^>]*>", "", t)) for a, b, t in screening.get_captions(src, path)]
    else:
        L = []
    out = []
    for a, b, text in L:
        ws, at = text.split(), a
        for w in ws:
            e = at + (b - a) * (len(w) + 1) / sum(len(x) + 1 for x in ws)
            out.append((at, e, w))
            at = e
    return out


def captioned(im, number, time, words, tall=30):
    """The picture, and below it its number, its time and the words that are heard."""
    h, w = im.shape[:2]
    out = np.full((h + tall, w, 3), DARK, np.uint8)
    out[:h] = im
    try:
        import skia as sk                                      # letters of every language
    except ImportError:
        for x, t, c in ((4, f"{number}  {time}", (170, 160, 165)), (112, words, (225, 245, 255))):
            cv2.putText(out, t.encode("ascii", "replace").decode()[:max(1, (w - x) // 10)], (x, h + 21), 0, .5, c, 1, cv2.LINE_AA)
        return out
    strip = sk.Surface(w, tall)
    c = strip.getCanvas()
    c.clear(0xff141014)
    face = sk.Typeface("Helvetica", sk.FontStyle.Bold())
    odd = next((x for x in words if not x.isspace() and not face.unicharToGlyph(ord(x))), "")
    face = odd and sk.FontMgr().matchFamilyStyleCharacter("", sk.FontStyle.Bold(), [], ord(odd)) or face
    font, ink = sk.Font(face, 17), sk.Paint(Color=0xfffff6e0, AntiAlias=True)
    font.setSize(min(17., 17. * (w - 104) / max(1., font.measureText(words))))
    c.drawString(f"{number}   {time}", 4, 20, sk.Font(sk.Typeface("Helvetica"), 14), sk.Paint(Color=0xffa9a3b5, AntiAlias=True))
    c.drawString(words, 98, 21, font, ink)
    out[h:] = strip.toarray(colorType=sk.kBGRA_8888_ColorType)[:, :, :3]
    return out


def first(args):
    """The film as pages for somebody who has never seen it, a page of questions, and a key that its maker fills in before."""
    pos, opt = options(args, ("words", "about", "ask", "shots", "every", "from", "to", "w", "cols", "rows", "key", "fps"))
    if len(pos) != 2:
        stop("first needs: SOURCE OUTDIR")
    src, out = Source(pos[0], opt.get("fps")), Path(pos[1]).resolve()
    key = key_beside(out, opt, ".md")
    every, cols, rows = number(opt, "every", max(1, round(float(src.fps) / 2)), int), number(opt, "cols", 4, int), number(opt, "rows", 5, int)
    if min(every, cols, rows) < 1:
        stop("every=, cols= and rows= have to be 1 or more.")
    a, b = number(opt, "from", src.numbers[0], int), number(opt, "to", src.numbers[-1], int)
    F = [f for f in src.numbers if a <= f <= b][::every]
    if not F:
        stop(f"there is no picture from {a} to {b}. The film has {src.numbers[0]} to {src.numbers[-1]}.")
    if len(F) > 900:
        stop(f"that would be {len(F)} pictures, more than anybody reads with care. Take one part of the film at a time with from= and to=, or fewer pictures with every={every * 2}.")
    mine = []
    if "ask" in opt:
        if not Path(opt["ask"]).is_file():
            stop(f"there is no file '{opt['ask']}' with your own questions.")
        mine = [re.sub(r"^\s*(?:[-*]|\d+[.)])\s*", "", q).strip() for q in Path(opt["ask"]).read_text(encoding="utf-8-sig").splitlines() if q.strip()]
        if len(mine) > 4:
            stop(f"{len(mine)} questions of your own. At most four: every question tells the reader something about the film.")
    shots_ = read_shots(opt["shots"], src) if "shots" in opt else []
    said, w = heard(opt.get("words"), src), number(opt, "w", 470, int)
    got = src.grab(F, w)
    F = [f for f in F if f in got]
    for d in (out, key.parent):
        d.mkdir(parents=True, exist_ok=True)
    told = lambda i, f: " ".join(x for p, q, x in said if (p >= f or not i and q > f) and p < f + every)      # every word once, under the picture on which it begins
    cells = [captioned(got[f], i + 1, clock(src, f), told(i, f)) for i, f in enumerate(F)]
    n = cols * rows
    many = -(-len(cells) // n)
    P = [out / f"page-{i + 1:0{len(str(many))}d}.jpg" for i in range(many)]
    for i, p in enumerate(P):
        write(p, tiles(cells[i * n:i * n + n], cols))
    about = opt.get("about", "").strip().rstrip(".")
    rate = float(src.fps) / every
    Q = [STORY, *mine, *ALWAYS]
    (out / "ask.md").write_text(ASK.format(about=f" It is {about}." if about else "", rate="two for each second" if abs(rate - 2) < .1 else f"one every {1 / rate:.2g} seconds" if rate < 1 else f"{rate:.2g} for each second",
                                           words=" and the words that begin in that moment" if said else ". What is said in it is not written there", pages="\n".join(f"- {p}" for p in P), answer=out / "answer.md",
                                           questions="\n".join(f"{i + 1}. {q}" for i, q in enumerate(Q))), encoding="utf-8")
    parts = [(name, [i for i, f in enumerate(F) if p <= f < q]) for p, q, name in shots_] or [(p.name, list(range(i * n, min(len(F), i * n + n)))) for i, p in enumerate(P)]
    key.write_text(KEY.format(name=out.name, what="shot" if shots_ else "page", rows="\n".join(f"| {i[0] + 1} to {i[-1] + 1} | {F[i[0]]} to {F[i[-1]]} | {clock(src, F[i[0]])} | {name} |" for name, i in parts if i)), encoding="utf-8")
    leak = names_film(src, out)
    return tell(leak, f"{len(F)} pictures on {files(P)}, {'with the words' if said else 'without any words'}, and the questions in {out / 'ask.md'}.",
                [f"fill in {key} now, before anybody answers. The reader must not see it", f'give the reader only this sentence: "Read {out / "ask.md"} and do exactly what it says."', *leak],
                "whether your reader is a stranger. An agent that is started inside the project has often read its notes before the first picture: start it somewhere else, or ask another maker. And nobody has seen the film move.", src)


# ------------------------------------------------------------------ the first look at a film: everything at once
FORM = """# What to look at in {name}

{count} frames, {first} to {last}, {sec:.1f} s, {fps:g} pictures a second, {n} shots. Nobody has judged anything yet: that is your job.
Open the pictures in this order, fill in every line of the tables, and write your list from the tables. A line from a program is no finding. What you saw in a large picture is one.

## 1. The story: {story}

Every {step} frames. Tell yourself what happens. If you cannot, that is the first finding.

| shot | frames | place and hour | what happens, who does it |
|---|---|---|---|
{shots}

## 2. The cuts: {cuts}

Left is the last picture before the cut, right the first one after it. Compare them line by line. A new framing explains a new framing. It does not explain another light, another hour, other clothes, or a cup in the other hand.

| cut | light and hour: before, after | what each hand holds, on which side of the picture: before, after | clothes, hair, things that are gone or new | fault? |
|---|---|---|---|---|
{joins}

## 3. The hands: {large}, and again {story}

One line for every hand, also for one that only passes through. Follow each hand up its arm to a shoulder. If there is no arm, or no owner in the scene, that is usually the worst fault of all.
Thumbs: the back of somebody's right hand, fingers up, has the thumb on the viewer's left. Turn that picture in your head until the fingers point the right way. The palm is the mirror image, and so is the left hand. (Somebody who faces us has their right hand on our left.)

| shot | frames | whose hand, their right or left | back or palm, fingers point to | thumb is at | thumb should be at | arm can be followed up to |
|---|---|---|---|---|---|---|
{hands}

## 4. The movement: {life}, {drawings}

No single picture shows a fault of movement, so this table is about what happens between the pictures. In `life.jpg` everything that never changes in a shot is grey and dark: look for people there. The sheets of drawings show every new drawing once, in order; read them like a text.

| shot | frames | who or what moves, and how: steps, bends, lifts, turns, or is only pushed along | is the hand there before the thing moves? | who is grey although something happens to them | drawings in between: where does something get to another place, or look the other way, at once? |
|---|---|---|---|---|---|
{moves}

## 5. What the programs say

Decide for every place: meant (and why), or a fault. Steady lightning, press cameras and fire may flicker. A street, a room or a face may not. A car may travel as one drawing. A person may not.

{said}

## 6. Before you send the list

- Worst first: what would a viewer notice at once? Hands without owners, people who slide or freeze, light that jumps, things that vanish. Small drawing faults last.
- Every entry has frame numbers and says what is seen, not only that something is "odd". For a fault of movement it also says what to draw instead: which drawings are missing, and what they show.
- Say what was not checked. You have seen still pictures. You have not watched it at speed{heard}.
"""


def everything(args):
    pos, opt = options(args, ("fps", "side"))
    if len(pos) != 2:
        stop("all needs: SOURCE OUTDIR")
    src, out = Source(pos[0], opt.get("fps")), Path(pos[1])
    F, sec = list(src.numbers), src.count / float(src.fps)
    if sec > 300:
        stop(f"that film is {sec / 60:.0f} minutes long. 'all' is for up to 5 minutes, because somebody has to look at every picture. Use the single commands, scene by scene.")
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        stop(f"'{out}' is not an empty folder. Take a new one, so that old pictures do not mix in.")
    out.mkdir(parents=True, exist_ok=True)
    fps, said, found = [f"fps={opt['fps']}"] if "fps" in opt else [], [], 0

    side = ThreadPoolExecutor(number(opt, "side", __import__("wait_turn").crew(4), int))      # each part is a program of its own, so several work side by side

    def part(*a):
        r = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), *map(str, a), *([] if a[0] == "movie" else fps)], capture_output=True, text=True)
        if r.returncode not in (0, 1):
            raise RuntimeError(f"{a[0]}: {(r.stdout + r.stderr).strip()[-600:]}")
        return r.returncode, r.stdout.strip()

    def names(stem):
        ps = sorted(out.glob(stem + "*.jpg"), key=lambda p: (len(p.name), p.name))
        return " to ".join(f"`{p.name}`" for p in ([ps[0], ps[-1]] if len(ps) > 1 else ps)) or "(no picture)"

    def flickers():
        code, text = part("flicker", src.path, out / "shots.csv")
        for a, b in dict.fromkeys(re.findall(r"frames (\d+)-(\d+)", text)[:4]):
            if src.kind == "movie" or int(a) in src.files:
                part("sheet", src.path, out / f"flicker-{a}.jpg", f"{a}-{min(int(b), int(a) + 23)}", "w=320", "cols=6")
            text += f"\nThe pictures from {a} on, one after the other: {names('flicker-' + a)}"
        return code, text

    def movements():
        r = subprocess.run([sys.executable, str(Path(__file__).resolve().parent / "night" / "night.py"), "moves", str(home), str(src.path)], capture_output=True, text=True)
        return int(r.returncode == 1), (r.stdout + (r.stderr[-400:] if r.returncode == 2 else "")).strip()

    def other(name, *a):
        """A measuring program that stands beside this one."""
        r = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve().parent / name), *map(str, a)], capture_output=True, text=True)
        if r.returncode not in (0, 1):
            raise RuntimeError(f"{name}: {(r.stdout + r.stderr).strip()[-600:]}")
        return r.returncode, r.stdout.strip()

    def numbers():
        code, text = other("filmstats.py", src.path, "--name", "numbers", "--out", out, "--sheet")
        far = [x for x in text.splitlines() if "OUTSIDE" in x]
        return int(bool(far)), (f"{len(far)} numbers lie outside what professional films do:\n" + "\n".join(far) if far else "every number lies inside what professional films do") + \
            f"\nAll numbers: numbers.shots.csv, numbers.cuts.csv, numbers.moves.csv; the pictures: `numbers.cuts.jpg`, `numbers.shots.jpg`. Which shots have to change: line.py round, with {{\"movie\": \"{src.path.name}\"}} in about.json" + \
            ("" if sec >= 60 else "\nA film of less than a minute: the shares of its few shots say little")

    code, text = part("shots", src.path, out / "shots.csv")
    said.append(("Cuts", text))
    found += code
    L, step, cut = read_shots(out / "shots.csv", src), max(1, round(src.count / 96)), out / "shots.csv"
    home = next((p for p in (src.path.parent, src.path.parent.parent) if (p / "film.json").exists()), None) if src.kind == "movie" else None
    quiet = [side.submit(part, "sheet", src.path, out / "story.jpg", *F[::step], "w=480", "cols=4", "rows=6"),
             side.submit(part, "sheet", src.path, out / "large.jpg", *(a + (b - a) * k // 6 for a, b, _ in L for k in (1, 3, 5)), "w=960", "cols=2", "rows=3"),
             side.submit(part, "life", src.path, cut, out / "life.jpg")]
    if sec <= 60:
        quiet.append(side.submit(part, "drawings", src.path, cut, out / "drawings.jpg", "w=480", "cols=5", "rows=5"))
    asked = [("Things that are there for a moment only: `pops.jpg`", side.submit(part, "pops", src.path, cut, out / "pops.csv", out / "pops.jpg")),
             ("Things that are suddenly there, or gone, and stay like that: `steps.jpg`", side.submit(part, "steps", src.path, cut, out / "steps.csv", out / "steps.jpg")),
             ("Things that travel as one unchanged drawing: `slides.jpg`", side.submit(part, "slides", src.path, cut, out / "slides.csv", out / "slides.jpg")),
             ("People who travel as one stiff piece: `stiff.jpg`", side.submit(part, "stiff", src.path, cut, out / "stiff.csv", out / "stiff.jpg")),
             ("Light that jumps, lines that tremble", side.submit(flickers)),
             ("Stretches where nothing moves", side.submit(part, "holds", src.path, cut))]
    if home:                                                   # made with this skill: the storyboard knows every movement, so each one can be measured
        asked.append(("The movements, one by one: drawn or only pushed, and do they come to rest", side.submit(movements)))
    if len(L) > 1:
        asked.insert(0, ("The two sides of every cut", side.submit(part, "joins", src.path, cut, out / "cuts.jpg", "w=760", "cols=1", "rows=3")))
    if src.kind == "movie":
        asked += [("Flashes that harm people with photosensitive epilepsy", side.submit(other, "flashtest.py", src.path)),
                  ("Light that pumps, paper that jumps: `strobe.jpg`", side.submit(other, "strobe.py", src.path, f"sheet={out / 'strobe.jpg'}")),
                  ("Cuts, life, camera and movement beside professional films", side.submit(numbers))]
        asked.insert(0, ("The file", side.submit(part, "movie", src.path)))
    try:
        for q in quiet:
            q.result()
        for title, q in asked:
            code, text = q.result()
            said.insert(0 if title == "The file" else len(said), (re.sub(r"`([a-z]+)\.jpg`", lambda m: names(m[1]), title), text))
            found += code
    except RuntimeError as e:
        side.shutdown(cancel_futures=True)
        stop(str(e))
    silent = src.kind == "folder" or not any(x["codec_type"] == "audio" for x in src.info["streams"])
    (out / "look.md").write_text(FORM.format(
        name=src.path.name, count=src.count, first=F[0], last=F[-1], sec=sec, fps=float(src.fps), n=len(L), step=step, story=names("story"), cuts=names("cuts") if len(L) > 1 else "there are none", large=names("large"), life=names("life"),
        drawings=names("drawings") if sec <= 60 else "and scene by scene the sheets that the command `drawings` makes",
        shots="\n".join(f"| {n} | {a}-{b - 1} | | |" for a, b, n in L), joins="\n".join(f"| {x[1] - 1} / {y[0]} | | | | |" for x, y in zip(L, L[1:])) or "| none | | | | |",
        hands="\n".join(f"| {n} | {a}-{b - 1} | | | | | |" for a, b, n in L), moves="\n".join(f"| {n} | {a}-{b - 1} | | | | |" for a, b, n in L), said="\n\n".join(f"### {q}\n\n```\n{x}\n```" for q, x in said), heard=", and there is no sound in it" if silent else " or listened to it"), encoding="utf-8")
    print(f"LOOK: the pictures and the form are in {out}. Open look.md and fill it in, table by table.")
    print(f"  {len(L)} shot{'s' * (len(L) > 1)}, {len(L) - 1} cut{'s' * (len(L) != 2)}, {len(list(out.glob('*.jpg')))} sheets. {found} of the {len(said)} checks found something.")
    print("  Not among them, because it takes a minute for each minute of film and wants the finished print: filmcheck.py focus, a layer that turns soft for a moment.")
    print("This cannot tell: whether anything is wrong. It only makes sure that you look at every cut, every hand and every movement.")
    return 1


COMMANDS = dict(all=everything, sheet=sheet, drawings=drawings, pair=pair, shots=shots, joins=joins, pops=pops, steps=steps, slides=slides, stiff=stiff, life=life, flicker=flicker, focus=focus, holds=holds, accents=accents, movie=movie, same=same, changed=changed, blind=blind, first=first)


def main(argv):
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(__doc__)
        return 0
    if argv[0] not in COMMANDS:
        stop(f"there is no command '{argv[0]}'. There are: {', '.join(COMMANDS)}.")
    return COMMANDS[argv[0]](argv[1:])


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
