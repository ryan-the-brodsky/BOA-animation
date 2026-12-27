#!/usr/bin/env python3
"""Makes a screening page for a phone: the film in small parts, chapters, what changed, what we are unsure about, and notes.

  screening.py MASTER.mp4 OUTDIR FILM.json [limit=29 height=720 captions=FILE.srt chapters=FILE.csv page=only]

FILM.json   title, line, colours, texts, chapters, changes, unsure. Start from assets/screening/example.json.
limit       largest size of one movie part, in MB (1 MB = 1,000,000 bytes)
captions    an .srt or .vtt file. Without it, the captions inside the master are used, if there are any
chapters    a csv with the columns at,name. Without it, the list in FILM.json is used, or the chapters inside the master
page=only   writes index.html again and leaves the movie parts as they are (for a change of words)

Times are seconds (83.5), minutes (1:23.5) or frames (f2004). Frames count from 0, as in filmcheck.py.
OUTDIR then holds index.html, poster.jpg and film-1.mp4 ... Open index.html, or publish the whole folder.
"""
import csv
import html
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import filmcheck as fc
from filmcheck import FF, number, options, run, stop

PAGE = HERE.parent / "assets/screening/index.html"
SOUND = 112                                                    # kbit/s
COLOURS = dict(back="#17181c", panel="#24262d", button="#3a3e49", text="#f3efe6", accent="#f2c14e")
TEXTS = dict(play="Play", pause="Pause", back="-5 s", step_back="Frame back", step_on="Frame on", note="Note at", captions="Captions", full="Full screen",
             notes="Your notes", no_notes="No notes yet. Write one in the line under the film and press Enter. Notes stay on this device until you copy them.", placeholder="What did you see?", done="Add",
             hint="Press Enter to keep a note. The film waits while you write.", empty="Type a few words first, then press Enter.", saved="is in your list below", sent="has been sent", sure="Tap again",
             delete="Delete", copy="Copy all notes", copied="Copied", copy_by_hand="Copying is blocked here. Select the text below and copy it.", changes="What changed", unsure="What we are not sure about",
             chapters="Chapters", frame="frame", position="Position in the film", broken="This part of the film cannot be loaded. Is the file next to the page?")


def frame_of(v, src, what):
    """83.5, '1:23.5' or 'f2004' as a frame number."""
    F = float(src.fps)
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        f = int(v * F + 1e-6)
    elif m := re.fullmatch(r"f\s*(\d+)", str(v).strip()):
        f = int(m[1])
    elif m := re.fullmatch(r"(?:(\d+):)?(\d+):(\d+(?:[.,]\d+)?)", str(v).strip()):
        f = int((int(m[1] or 0) * 3600 + int(m[2]) * 60 + float(m[3].replace(",", "."))) * F + 1e-6)
    elif re.fullmatch(r"\d+(\.\d+)?", str(v).strip()):
        f = int(float(v) * F + 1e-6)
    else:
        stop(f"'{v}' in {what} is not a time. Use 83.5, \"1:23.5\" or \"f2004\".")
    if f >= src.count:
        stop(f"'{v}' in {what} is after the end of the film ({src.count} frames, {src.count / F:.1f} s).")
    return f


def get_chapters(src, info, path):
    if path:
        p = Path(path)
        if not p.is_file():
            stop(f"there is no chapter list '{path}'.")
        rows = [r for r in csv.reader(p.read_text(encoding="utf-8-sig").splitlines()) if len(r) >= 2]
        got = [dict(at=r[0].strip(), name=",".join(r[1:]).strip()) for r in rows if not (r is rows[0] and not re.match(r"\s*f?\d", r[0]))]
    elif "chapters" in info:
        got = info["chapters"]
    else:
        got = [dict(at=float(c["start_time"]) + 1e-3, name=c.get("tags", {}).get("title", "")) for c in src.info.get("chapters", [])]
    out = sorted((dict(at=frame_of(c.get("at", 0), src, "the chapters"), name=str(c.get("name", ""))) for c in got), key=lambda c: c["at"])
    if len({c["at"] for c in out}) < len(out):
        stop("two chapters start at the same moment.")
    return out


def get_captions(src, path):
    """[[start, end, text]] in seconds."""
    if path:
        if not Path(path).is_file():
            stop(f"there is no caption file '{path}'.")
        t = Path(path).read_text(encoding="utf-8-sig")
    elif any(s["codec_type"] == "subtitle" for s in src.info["streams"]):
        t = run([FF, "-v", "error", "-i", src.path, "-map", "0:s:0", "-f", "srt", "-"]).stdout.decode("utf-8", "replace")
    else:
        return []
    sec = lambda x: sum(float(v) * 60 ** i for i, v in enumerate(reversed(x.replace(",", ".").split(":"))))
    out = []
    for block in re.split(r"\n\s*\n", t.replace("\r", "").strip()):
        rows = block.splitlines()
        i = next((i for i, r in enumerate(rows) if "-->" in r), None)
        if i is None:
            continue
        a, b = (sec(x.strip().split()[0]) for x in rows[i].split("-->"))
        words = re.sub(r"\{\\[^}]*\}|</?font[^>]*>", "", "\n".join(rows[i + 1:])).strip()
        if words and b > a:
            out.append([round(a, 3), round(b, 3), words])
    if not out:
        stop("not one caption could be read. Captions have to be .srt or .vtt.")
    return out


def breaks(starts, end, longest):
    """Where the parts begin. Chapter starts if possible, so that the change of part falls between two scenes."""
    if end <= longest:
        return [0, end]
    points = sorted({0, end, *starts})
    for a, b in zip(points[:], points[1:]):                    # a chapter that is too long for one part is cut evenly
        k = -(-(b - a) // longest)
        points += [a + (b - a) * i // k for i in range(1, k)]
    points = sorted(set(points))

    def fill(most):
        out = [0]
        for p, q in zip(points, points[1:]):
            if q - out[-1] > most:
                out.append(p)
        return out + [end]
    n, lo, hi = len(fill(longest)), max(q - p for p, q in zip(points, points[1:])), longest
    while lo < hi:                                             # as few parts as possible, then as even as possible
        mid = (lo + hi) // 2
        lo, hi = (lo, mid) if len(fill(mid)) == n else (mid + 1, hi)
    return fill(hi)


def part(src, out, i, a, b, limit, height, sound):
    """One piece of the film, small enough. Returns what to say about it."""
    F, n = float(src.fps), b - a
    dst, log = out / f"film-{i}.mp4", out / f"pass-{i}"
    w = round(src.w * height / src.h / 2) * 2
    room = limit * 8 / 1000 / (n / F) - (SOUND if sound else 0) - 8
    kb = int(min(2600 * (height / 720) ** 1.5, room * .97))
    lead = .25 if a else 0                                     # start a quarter of a frame early, then take it off the sound
    cut = ["-ss", f"{(a - lead) / F + src.late:.6f}"] if a else []
    for attempt in range(4):
        pic = ["-map", "0:v:0", "-frames:v", n, "-vf", f"setpts=PTS-STARTPTS,scale={w}:{height}:flags=lanczos:out_color_matrix=bt709:out_range=tv,format=yuv420p", "-r", str(src.fps), "-c:v", "libx264", "-preset", "medium", "-tune", "animation", "-threads", 3,
               "-b:v", f"{kb}k", "-maxrate", f"{kb * 2}k", "-bufsize", f"{kb * 3}k", "-g", round(F * 2), "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-passlogfile", log]
        snd = ["-map", "0:a:0", "-af", f"atrim=start={lead / F:.6f}:end={(lead + n) / F:.6f},asetpts=PTS-STARTPTS", "-c:a", "aac", "-ac", 2, "-b:a", f"{SOUND}k"] if sound else ["-an"]
        for step in ([*pic, "-an", "-pass", 1, "-f", "null", "-"], [*pic, *snd, "-pass", 2, "-sn", "-dn", "-map_metadata", -1, "-map_chapters", -1, "-movflags", "+faststart", dst]):
            r = run([FF, "-v", "error", "-nostdin", "-y", *cut, "-i", src.path, *step])
            if r.returncode:
                stop(f"part {i} could not be made: {fc.last(r.stderr.decode(errors='replace'))}")
        size = dst.stat().st_size
        if size < limit:
            break
        kb = int(kb * min(.92, .96 * limit / size))
    for p in out.glob(f"pass-{i}-*"):
        p.unlink()
    if size >= limit:
        stop(f"part {i} stays above {limit / 1e6:g} MB. Take a larger limit= or a smaller height=.")
    # is it the right piece? the first, middle and last picture against the master
    got = fc.Source(dst)
    P, M = got.grab([0, n // 2, n - 1], 320), src.grab([a, a + n // 2, b - 1], 320)
    off = [k for k in (0, n // 2, n - 1) if k not in P or a + k not in M or float(abs(P[k].astype(int) - fc.fit(M[a + k], *P[k].shape[1::-1]).astype(int)).mean()) > 9]
    if got.count != n or off:
        stop(f"part {i} does not show the frames {a}-{b - 1} of the master ({got.count} pictures, {len(off)} of 3 differ). Do not use it.")
    return f"film-{i}.mp4: frames {a}-{b - 1}, {n / F:.1f} s, {size / 1e6:.1f} MB" + ("" if kb > 700 * (height / 720) ** 1.5 or src.h < height else ", low quality: raise limit= or lower height=")


def shade(c):
    v = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return sum(k * (x / 12.92 if x <= .04 else ((x + .055) / 1.055) ** 2.4) for k, x in zip((.2126, .7152, .0722), v))


def contrast(a, b):
    a, b = sorted((shade(a), shade(b)))
    return (b + .05) / (a + .05)


def main(args):
    if not args or args[0] in ("-h", "--help", "help"):
        print(__doc__)
        return 0
    pos, opt = options(args, ("limit", "height", "captions", "chapters", "page"))
    if len(pos) != 3:
        stop("screening needs: MASTER OUTDIR FILM.json")
    src, out = fc.Source(pos[0]), Path(pos[1])
    if src.kind != "movie" or not src.steady:
        stop("the master has to be a movie file with a steady number of pictures a second.")
    try:
        info = json.loads(Path(pos[2]).read_text(encoding="utf-8"))
    except FileNotFoundError:
        stop(f"there is no file '{pos[2]}'.")
    except json.JSONDecodeError as e:
        stop(f"'{pos[2]}' is not good JSON: line {e.lineno}, {e.msg}.")
    known = ("title", "line", "language", "colours", "texts", "poster", "chapters", "changes", "unsure")
    if odd := [k for k in info if k not in known and not k.startswith("_")]:
        stop(f"'{odd[0]}' in {pos[2]} is not known. Known are: {', '.join(known)}.")
    if not info.get("title"):
        stop(f"{pos[2]} needs a title.")
    limit, height = number(opt, "limit", 29.) * 1e6, number(opt, "height", 720, int) // 2 * 2
    height, F = min(height, src.h // 2 * 2), float(src.fps)
    look = COLOURS | info.get("colours", {})
    if bad := [k for k, v in look.items() if k not in COLOURS or not re.fullmatch(r"#[0-9a-fA-F]{6}", str(v))]:
        stop(f"the colour '{bad[0]}' does not work. Colours are {', '.join(COLOURS)}, written like #1a2b3c.")
    words = TEXTS | info.get("texts", {})
    if bad := [k for k in words if k not in TEXTS]:
        stop(f"there is no text '{bad[0]}'. Texts are: {', '.join(TEXTS)}.")
    chapters, captions = get_chapters(src, info, opt.get("chapters")), get_captions(src, opt.get("captions"))

    def items(key):
        rows = []
        for c in info.get(key, []):
            c = dict(text=c) if isinstance(c, str) else c
            at = c.get("at", [])
            rows.append(dict(at=[frame_of(x, src, f"'{key}'") for x in (at if isinstance(at, list) else [at])], text=str(c.get("text", ""))))
        return rows
    changes, unsure = items("changes"), items("unsure")
    sound = any(s["codec_type"] == "audio" for s in src.info["streams"])
    least = 950 * (height / 720) ** 1.5 + (SOUND if sound else 0) + 8                # below this drawings get blocky
    B = breaks([c["at"] for c in chapters], src.count, max(int(F * 4), int(limit * 8 / 1000 / least * F)))
    spans = list(zip(B, B[1:]))
    out.mkdir(parents=True, exist_ok=True)
    if opt.get("page") != "only":
        for p in out.glob("film-*.mp4"):                       # parts of an older version
            if re.fullmatch(r"film-\d+\.mp4", p.name):
                p.unlink()
        with ThreadPoolExecutor(2) as pool:
            for r in pool.map(lambda j: part(src, out, j[0] + 1, *j[1], limit, height, sound), enumerate(spans)):
                print("  " + r, flush=True)
    else:
        for i, (a, b) in enumerate(spans):
            p = out / f"film-{i + 1}.mp4"
            if not p.is_file() or fc.Source(p).count != b - a:
                stop(f"{p.name} is missing or has another length than before. Run the command once without page=only.")
    at = frame_of(info["poster"], src, "'poster'") if "poster" in info else src.count // 8
    w = round(src.w * height / src.h / 2) * 2
    fc.write(out / "poster.jpg", src.grab([at], w)[at])
    data = dict(title=info["title"], fps=F, count=src.count, parts=[dict(src=f"film-{i + 1}.mp4", first=a, count=b - a) for i, (a, b) in enumerate(spans)],
                captions=captions, chapters=chapters, changes=changes, unsure=unsure, texts=words, language=info.get("language", "en"))
    ink = max(("#141414", "#ffffff"), key=lambda c: contrast(c, look["accent"]))
    t = PAGE.read_text(encoding="utf-8")
    fill = dict(LANGUAGE=html.escape(data["language"], True), TITLE=html.escape(info["title"]), LINE=html.escape(info.get("line", "")),
                COLOURS=";".join(f"--{k}:{v}" for k, v in look.items()) + f";--ink:{ink};--shape:{src.w}/{src.h};--wide:{src.w / src.h:.4f}", DATA=json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c"))
    for k in re.findall(r"T_(\w+)}}", t):
        fill["T_" + k] = html.escape(words[k], True)
    t = re.sub(r"\{\{(\w+)}}", lambda m: fill[m[1]], t)
    (out / "index.html").write_text(t, encoding="utf-8")
    weak = [f"{a} on {b}" for a, b in (("text", "back"), ("text", "panel"), ("text", "button"), ("accent", "back")) if contrast(look[a], look[b]) < 4.5]
    print(("LOOK: " if weak else "OK: ") + f"{out / 'index.html'} with film parts: {len(spans)}, chapters: {len(chapters)}, captions: {len(captions)}, changes: {len(changes)}, open questions: {len(unsure)}.")
    if weak:
        print("  hard to read, choose other colours: " + ", ".join(weak))
    if not captions:
        print("Note: there are no captions.")
    print("This cannot tell: whether the page works on the viewer's phone. Open it there once, play, jump to a change, write a note and copy it.")
    return 1 if weak else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
