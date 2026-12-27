#!/usr/bin/env python3
"""The screening page: the client watches the film on a phone or a computer and says what is wrong while it runs. You get every note with its time, its shot and a picture of that moment.

  screening.py MASTER.mp4 OUTDIR [FILM.json] [limit=29 height=720 shots=FILM|FILE captions=FILE.srt chapters=FILE.csv page=only]      the page of any finished film
  screening.py film FILM                          the page of a film of this skill, in FILM/out/screening. night.py print and join make it by themselves
  screening.py calls OUT                          Claude: how it goes online as an artifact, call by call. Every note then comes to you at once
  screening.py desk OUT                           everybody else: prints an address for a browser on this computer, and waits. Every note is said here at once and lies in OUT/notes.json
  screening.py notes OUT [MORE ...] [--json]      what the client has said, oldest first, each with a picture of its moment. What the page has saved into the folder for downloads
                                                  is taken in by itself. MORE: another file with notes, or a message that came from the artifact, in quotes
  screening.py answer OUT ID read|work|done|meant "WORDS"      the client reads it on the page. done and meant close a note and want a sentence. Until then line.py done says no

OUT         the folder of the page, or the film folder
FILM.json   title, line, language, poster, colours, texts, kinds, shots, chapters, changes, unsure. Start from assets/screening/example.json. For a film of this skill the same stands in about.json, "screening"; "no, and why" there: no page
limit       largest size of one movie part, in MB (1 MB = 1,000,000 bytes)
shots       the small pictures, one for each shot: a film folder, or a csv or json with a row for each: second, name, what one sees. Without it: the film folder in which the master lies, or else the cuts are found
captions    an .srt or .vtt file. Without it, the captions inside the master are used, if there are any
chapters    a csv with the columns at,name. Without it, the list in FILM.json is used, or the scenes of the film folder, or the chapters inside the master
page=only   writes index.html again and leaves the movie parts as they are (for a change of words)

Times are seconds (83.5), minutes (1:23.5) or frames (f2004). Frames count from 0, as in filmcheck.py.
A movie part is only made again when something in it has changed; its name says what is in it. Ends with 0 = OK, 1 = somebody has to look or answer, 2 = CANNOT RUN."""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import contextlib
import csv
import html
import json
import os
import re
import shlex
import sys
import threading
import time
import unicodedata
from bisect import bisect_right
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import cv2
import numpy as np

import desk
import filmcheck as fc
from filmcheck import FF, number, options, run, stop
from material import read, sha, write

PAGE = HERE.parent / "assets/screening/index.html"
SOUND, FINE, SMALL, ROW = 160, 20, 224, 10                     # kbit/s of the sound; how fine the pictures are (crf of x264); width of a small picture, and how many lie in a row
LEAST = 1400                                                   # kbit/s that a drawn film of 720 lines needs at its busiest: a part is so long that it can have them
UPLOAD, FILE = 60e6, 29e6                                      # bytes of one call that publishes, and of one file in it
MESSAGE = 3500                                                 # letters of a note that go into one comment. The whole note stands in the list
COLOURS = dict(back="#1c1636", room="#100c24", panel="#2e2556", text="#f7f1ff", soft="#bdb2de", accent="#ffc95c", button="")
KINDS = dict(hand="Hand", arm="Arm", face="Face", neck="Neck", clothes="Clothes", hair="Hair or hat", shadow="Shadow", holding="Holding", movement="Movement", cut="Cut", room="Room", words="Words", sound="Sound", story="Story")
TEXTS = dict(play="Play", pause="Pause", shot_back="‹ Shot", shot_on="Shot ›", back="− 5 s", slow="Slow", captions="Captions", full="Full screen", film="The film", position="Film time",
             shot="shot {name}", clock="{time} of {length}", stretch="{from} to {to}", long_shot_back="Beginning of this shot, or the shot before", long_shot_on="Next shot", long_back="Back five seconds",
             rest="Seen {n} %. Go on with what is left", rest_begin="Start from the beginning", rest_all="You have seen all of it",
             keys="Keys: space plays, arrows go 5 seconds, [ and ] go shot by shot, comma and full stop one picture, C captions, N writes a note.",
             note="Note at {time}", about="What is it about?", words="Your note", placeholder="What is wrong here? One word is enough.", send="Send", send_on="Send and play on", add="Add", add_on="Add and play on",
             empty="Pick a word above or write one.", sending="{time}: sending …", sent="{time}: sent, Claude has it.", listed="{time}: saved. Claude was not reachable just now and finds it here.",
             saved="{time}: saved. Your agent finds it on this computer.", kept="{time}: kept in this browser. Press “Save my notes” when you are done.", unsent="{time}: not sent yet, but kept. Press “Send again” in the list.",
             notes="Your notes", many="Your notes ({n})", none_claude="Nothing yet. Each note goes to Claude the moment you send it.", none_desk="Nothing yet. Each note is saved on this computer the moment you send it, and your agent reads it there.",
             none_file="Nothing yet. Notes stay in this browser. When you are done, save them as a file: your agent finds it in the folder for downloads.", go="Go to {time} in the film", again="Send again", delete="Delete", sure="Tap again",
             state_sent="Sent {hour}", state_saved="Saved {hour}", state_kept="Kept {hour}", state_unsent="Not sent yet", state_sending="Sending …", state_read="{who} has read it", state_work="{who} is working on it",
             state_next="Done, you see it in the next version", state_done="Done", state_meant="Answered", claude="Claude", agent="Your agent", before="written about an earlier version",
             save="Save my notes", saved_file="Saved as {file} in your folder for downloads. Tell your agent that it is there.", copy="Copy all notes", copied="Copied", copy_by_hand="Copying is blocked here. Select the text below and copy it.",
             finish="I am done", finished="Thank you. You can close this page.", closed="The desk is closed. Your notes are kept in this browser: press “Save my notes”.", newer="There is a new version of the film.", show="Show it",
             changes="What changed", unsure="What we are not sure about", every="Every shot", every_hint="Tap one to see it. A bright edge means you have watched it.", new="New", new_hint="“New” was drawn since your last visit.",
             broken="This part of the film cannot be loaded. Is the file next to the page?")
OLD = dict(done="add", no_notes="none_file", step_back="", step_on="", hint="", frame="", chapters="")      # words of the page before this one: what became of them
KNOWN = ("title", "line", "language", "colours", "texts", "kinds", "poster", "shots", "chapters", "changes", "unsure")
CLOSED = ("done", "meant")
STATES = ("saved", "read", "work", *CLOSED)                    # the way of a note. Whatever is not in here has just been written
ID = re.compile(r"n[0-9a-z]{4,24}")                            # the page makes it, and it becomes the name of a picture
NEAR = .05                                                     # of a picture: a time that was rounded on its way still means the picture that has just begun
OURS = re.compile(r"film-(\d+|[0-9a-f]{8})(\.part)?\.mp4|shots-\d+-[0-9a-f]{8}\.jpg|poster(-[0-9a-f]{8})?\.jpg")      # what this program has made and may take away again


# -------------------------------------------------------------------- what somebody has written down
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


def parsed(path, what="file"):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        stop(f"there is no {what} '{path}'.")
    except json.JSONDecodeError as e:
        stop(f"'{path}' is not good JSON: line {e.lineno}, {e.msg}.")


def named(rows):
    """Rows of a list, each as at, name, what one sees, scene. A row is [at, name, what] or has names; "first" is a frame, as in the lists of filmcheck.py."""
    out = []
    for r in rows:
        if isinstance(r, dict):
            low = {str(k).strip().lower(): v for k, v in r.items()}
            q = {k: next((low[n] for n in names if low.get(n) not in (None, "")), "") for k, names in (("at", ("at", "second", "seconds", "time", "start")), ("name", ("name", "shot", "title")), ("what", ("what", "what one sees", "sees", "note")), ("scene", ("scene", "chapter")))}
            q["at"] = f"f{low['first']}" if q["at"] == "" and str(low.get("first", "")).strip() else q["at"]
        else:
            r = [*r, "", ""] if isinstance(r, (list, tuple)) else [r, "", ""]
            q = dict(at=r[0], name=r[1], what=r[2], scene="")
        out.append({k: str(v).strip() if k != "at" else v for k, v in q.items()})
    return out


def listed(path, what):
    """-> (shots or chapters, scenes) out of a csv, with or without a first line that names its columns, or a json: rows, or {"shots": [...], "scenes": [...]}"""
    if Path(path).suffix.lower() == ".json":
        q = parsed(path, what)
        q = q if isinstance(q, dict) else {"shots": q}
        return named(q.get("shots") or q.get("chapters") or ()), named(q.get("scenes", ()))
    if not Path(path).is_file():
        stop(f"there is no {what} '{path}'.")
    rows = [r for r in csv.reader(Path(path).read_text(encoding="utf-8-sig").splitlines()) if any(c.strip() for c in r)]
    head = [c.strip().lower() for c in rows[0]] if rows and not re.match(r"\s*f?\d", rows[0][0]) else None
    body = rows[1:] if head else rows
    wide = len(head) if head else 3 if what == "shot list" else 2
    body = [[*r[:wide - 1], ",".join(r[wide - 1:])] if len(r) > wide else r for r in body]      # a comma in the last column that nobody has put in quotes
    return named([dict(zip(head, r)) for r in body] if head else body), []


def get_chapters(src, info, path, scenes=()):
    if path:
        got = listed(path, "chapter list")[0]
    elif "chapters" in info:
        got = named(info["chapters"])
    else:
        got = list(scenes) or [dict(at=float(c["start_time"]) + 1e-3, name=c.get("tags", {}).get("title", "")) for c in src.info.get("chapters", [])]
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


# -------------------------------------------------------------------- the shots
def film_of(movie):
    """The film folder in which a movie lies, or None."""
    return next((p for p in list(Path(movie).resolve().parents)[:3] if (p / "about.json").is_file()), None)


def sees(s):
    """What one sees and hears in a shot, in the words of its storyboard: for the client beside the pen, and for whoever gets the note."""
    import story
    T = [s["what"] or s["because"], ", ".join(t for _, t in story.events(s)), *(f"{q['who'].replace('-', ' ').title()}: “{q['says']}”" for q in s["says"])]
    T = [t[:1].upper() + t[1:] for t in (str(t).strip().rstrip(".") for t in T) if t]
    return " ".join(t if t.endswith("”") else f"{t}." for t in T)[:400]


def shot(first, name, what="", plan="", drawn=()):
    """One row of the table. plan: a short number for its storyboard, drawn: for everything it is drawn from and for its sound. Only a film of this skill has them."""
    return dict(first=first, name=name, what=what, plan=plan, drawn=list(drawn))


def made_of(M, s):
    """What a shot is made of today, in two short numbers: for the pictures, and for the pictures with the sound."""
    return [M._shot_print(s), M._sound_print(s)]


def from_film(src, home):
    """-> (the shots of a film folder, its scenes with the names of the storyboards), or a sentence that says why not"""
    import story
    from material import Material, Wrong
    try:
        M = Material(home)
        S = M.shots()
    except Wrong as e:
        return str(e)
    if sum(s["n"] for s in S) != src.count:
        return f"the film has {src.count} pictures and the table of {home} {sum(s['n'] for s in S)}: it is another print"
    title = {f.stem: str(b.get("scene") or "") for f, b in M.boards()} if M.made else {}
    shots, scenes, before = [], [], None
    for s in S:
        if s["scene"] != before and (M.made or s["scene"] != "film"):
            scenes.append(dict(at=f"f{s['first']}", name=title.get(s["scene"]) or story.called(s["scene"])))
        before = s["scene"]
        shots.append(shot(s["first"], s["shot"], sees(s), story.stamp(M, s), made_of(M, s)))
    return shots, scenes


def get_shots(src, info, path, found):
    """-> (rows as shot() makes them, scenes, where they come from). found: the cuts that were found the last time in the same film"""
    rows = scenes = None
    if path and not Path(path).is_dir():
        rows, scenes = listed(path, "shot list")
    elif not path and "shots" in info:
        rows, scenes = named(info["shots"]), []
    home = Path(path) if path and rows is None else None if rows is not None else film_of(src.path)
    if home:
        got = from_film(src, home)
        if not isinstance(got, str):
            return *got, "table"
        if path:
            stop(got)
        print(f"Note: {got}. The cuts are looked for in the film itself.")
    if rows:
        S = sorted(((frame_of(r["at"], src, "the shots"), r["name"] or str(i), r["what"], r["scene"]) for i, r in enumerate(rows, 1)), key=lambda s: s[0])
        scenes = scenes or [dict(at=f"f{s[0]}", name=s[3]) for before, s in zip([None, *S], S) if s[3] and (before is None or before[3] != s[3])]
        return [shot(*s[:3]) for s in S], scenes, "list"
    if not found:                                              # the one cut finder of this skill
        found = [[a, n] for a, _, n in fc.shots_from([fc.thumb(im) for _, im in src.read(256)], src)]
    return [shot(*q) for q in found], [], "cuts"


def together(shots, chapters, src):
    """Shots and scenes on one line: the first shot begins on the first picture, and a scene begins with a shot. A chapter that begins in the middle of a shot cuts it in two."""
    if not shots or shots[0]["first"]:
        shots = [shot(0, "0"), *shots]
    out, seen = [], {s["first"]: s for s in shots}
    for c in chapters if not chapters or chapters[0]["at"] == 0 else [dict(at=0, name=""), *chapters]:
        near = min(seen, key=lambda f: abs(f - c["at"]))
        if abs(near - c["at"]) > float(src.fps) / 2:
            near = c["at"]
            seen[near] = {**seen[max(f for f in seen if f <= near)], "first": near}
        out.append([near, c["name"]])
    return [seen[f] for f in sorted(seen)], sorted({f: [f, n] for f, n in out}.values())


# -------------------------------------------------------------------- the parts of the film
def marks(src):
    """-> two functions (first, stop) -> a short number: for what one sees there, and for what one hears. Out of the packed pictures and sounds, nothing is opened: half a second for a quarter of an hour."""
    P = fc.packets(src.path)
    S = fc.packets(src.path, "a:0") if any(s["codec_type"] == "audio" for s in src.info["streams"]) else []
    whole = sha([src.path.stat().st_size, src.path.stat().st_mtime_ns])
    keys, more, k = [i for i, (key, _) in enumerate(P) if key], 4 if src.video.get("has_b_frames") else 0, len(S) / max(1, src.count)

    def shown(a, b):
        if len(P) != src.count or not keys or keys[0]:
            return sha(whole, a, b)
        return sha([m for _, m in P[keys[bisect_right(keys, a) - 1]:b + more]])      # a picture is packed as what is new since the last whole one

    def heard(a, b):
        return sha([m for _, m in S[max(0, int(a * k) - 3):int(b * k) + 3]])
    return shown, heard


def loud(src):
    """How loud it is where each picture begins, in decibels, over a fifth of a second."""
    a = np.frombuffer(run([FF, "-v", "error", "-nostdin", "-i", src.path, "-map", "0:a:0", "-ac", 1, "-ar", 8000, "-f", "s16le", "-"]).stdout, np.int16).astype(np.float32) / 32768
    c, at = np.concatenate([[0.], np.cumsum(a * a, dtype=np.float64)]), (np.arange(src.count) * 8000 / float(src.fps)).astype(int)
    p, q = np.clip(at - 800, 0, len(a)), np.clip(at + 800, 0, len(a))
    return 10 * np.log10((c[q] - c[p]) / np.maximum(q - p, 1) + 1e-9)


def borders(shots, scenes, end, longest, noise):
    """Where the parts begin: few of them, if possible where a scene begins and the sound is quiet, never inside a shot that fits into a part. What one hears at the change of two players is a small gap."""
    if end <= longest:
        return [0, end]
    price = {**{f: 40 for f in shots}, **{f: 0 for f in scenes}}
    points = sorted({0, end, *price})
    for a, b in zip(points, points[1:]):
        k = -(-(b - a) // longest)
        price.update({a + (b - a) * i // k: 200 for i in range(1, k)})
    points, best = sorted({0, end, *price}), {0: (0., 0)}
    for j in points[1:]:
        cost = 0. if j == end else 20 + price[j] + max(0., float(noise[j]) + 60)
        best[j] = min((best[i][0] + cost, i) for i in points if i < j and i in best and j - i <= longest)
    way = [end]
    while way[-1]:
        way.append(best[way[-1]][1])
    return way[::-1]


def as_before(made, shots, end, longest):
    """The borders of the last time, where the same shots begin now: then a change in one part does not touch the others. Nothing, if that is not possible."""
    was, out = {s["first"]: s for s in made["shots"]}, [0]
    for p in made["parts"][1:]:
        q = was.get(p["first"]) or {}
        new = next((s["first"] for k in ("print", "name") for s in shots if s["first"] > out[-1] and q.get(k) and s[k] == q[k]), None)
        if new is None:
            return []
        out.append(new)
    out.append(end)
    return out if all(0 < b - a <= longest for a, b in zip(out, out[1:])) else []


def part(src, out, i, a, b, shots, limit, height, sound, old=None):
    """One piece of the film, small enough, with a whole picture where a shot begins, so that a jump to it is quick. old: the file of the last time, if one still sees the same in it: then only its sound is new. -> what there is to say about it"""
    F, n, dst = float(src.fps), b - a, out / f"film-{i}.part.mp4"
    w, long = round(src.w * height / src.h / 2) * 2, n / F
    room, spare = limit * 8 / 1000 / long - (SOUND if sound else 0) - 8, min(10, long / 5)      # kbit/s; so many seconds may be saved up for a wild moment
    kb = int(room * long / (long + .9 * spare) * .97)
    if kb < 30:
        stop(f"part {i} cannot get below {limit / 1e6:g} MB. Take a larger limit= or a smaller height=.")
    snd = ["-ss", f"{a / F + src.late:.6f}", "-t", f"{long:.6f}", "-i", src.path] if sound else []
    snd_ = ["-map", "1:a:0", "-c:a", "aac", "-ac", 2, "-ar", 48000, "-b:a", f"{SOUND}k"] if sound else ["-an"]
    for _ in range(4):
        inside = ",".join(f"{(f - a - .25) / F:.4f}" for f in shots if a < f < b)
        pic = ["-i", old, *snd, "-map", "0:v:0", "-c:v", "copy"] if old else \
            [*(["-ss", f"{(a - .25) / F + src.late:.6f}"] if a else []), "-i", src.path, *snd, "-map", "0:v:0", "-frames:v", n, "-vf", f"setpts=PTS-STARTPTS,scale={w}:{height}:flags=lanczos:out_color_matrix=bt709:out_range=tv,format=yuv420p", "-r", str(src.fps),
             "-c:v", "libx264", "-preset", "medium", "-tune", "animation", "-threads", 3, "-crf", FINE, "-maxrate", f"{kb}k", "-bufsize", f"{int(kb * spare)}k", "-bf", 0, "-g", round(F * 10), *(["-force_key_frames", inside] if inside else []),
             "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]
        r = run([FF, "-v", "error", "-nostdin", "-y", *pic, *snd_, "-sn", "-dn", "-map_metadata", -1, "-map_chapters", -1, "-movflags", "+faststart", dst])
        if r.returncode:
            stop(f"part {i} could not be made: {fc.last(r.stderr.decode(errors='replace'))}")
        size = dst.stat().st_size
        if size < limit or old:
            break
        kb = int(kb * min(.92, .96 * limit / size))
    if size >= limit:
        stop(f"part {i} stays above {limit / 1e6:g} MB. Take a larger limit= or a smaller height=.")
    # is it the right piece? the first, middle and last picture against the master
    got = fc.Source(dst)
    P, M = got.grab([0, n // 2, n - 1], 320), src.grab([a, a + n // 2, b - 1], 320)
    off = [k for k in (0, n // 2, n - 1) if k not in P or a + k not in M or float(abs(P[k].astype(int) - fc.fit(M[a + k], *P[k].shape[1::-1]).astype(int)).mean()) > 9]
    if got.count != n or off:
        stop(f"part {i} does not show the frames {a}-{b - 1} of the master ({got.count} pictures, {len(off)} of 3 differ). Do not use it.")
    tight = not old and size * 8 / 1000 / long - (SOUND if sound else 0) > .9 * kb
    return f"frames {a}-{b - 1}, {long:.1f} s, {size / 1e6:.1f} MB" + (", only the sound is new" if old else "") + (", squeezed: raise limit= or lower height=" if tight else "")


# -------------------------------------------------------------------- the small pictures and the page
def kept(out, name, a, quality):
    """A picture under a name that says what is in it: whoever has seen the one of before gets this one all the same."""
    b = cv2.imencode(".jpg", a, [cv2.IMWRITE_JPEG_QUALITY, quality])[1].tobytes()
    f = out / f"{name}-{sha(b)[:8]}.jpg"
    if not f.exists():
        f.write_bytes(b)
    return f.name


def sheets(src, out, shots):
    """A small picture of every shot, a little after its middle, where nobody comes or goes: ten in a row, a hundred on a sheet."""
    ends = [*(s["first"] for s in shots[1:]), src.count]
    at = [s["first"] + int((e - s["first"]) * .55) for s, e in zip(shots, ends)]
    P, (w, h), names = src.grab(at, SMALL), src.size(SMALL), []
    for k in range(0, len(at), ROW * ROW):
        mine = at[k:k + ROW * ROW]
        a = np.zeros((-(-len(mine) // ROW) * h, ROW * w, 3), np.uint8)
        for i, f in enumerate(mine):
            if f in P:
                y, x = i // ROW * h, i % ROW * w
                a[y:y + h, x:x + w] = P[f]
        names.append(kept(out, f"shots-{len(names)}", a, 76))
    return names


def shade(c):
    v = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return sum(k * (x / 12.92 if x <= .04 else ((x + .055) / 1.055) ** 2.4) for k, x in zip((.2126, .7152, .0722), v))


def contrast(a, b):
    a, b = sorted((shade(a), shade(b)))
    return (b + .05) / (a + .05)


def between(a, b, k):
    return "#" + "".join(f"{round(int(a[i:i + 2], 16) * (1 - k) + int(b[i:i + 2], 16) * k):02x}" for i in (1, 3, 5))


def look_of(info, where):
    """The colours of the page, and which of them nobody can read. Whoever gives a ground and no darker one for the film gets one that fits, the same for the quiet letters."""
    own = info.get("colours", {})
    if bad := [k for k, v in own.items() if k not in COLOURS or not re.fullmatch(r"#[0-9a-fA-F]{6}", str(v))]:
        stop(f"the colour '{bad[0]}' in {where} does not work. Colours are {', '.join(COLOURS)}, written like #1a2b3c.")
    look = COLOURS | own
    if "back" in own and "room" not in own:
        look["room"] = between(look["back"], "#000000", .4)
    if {"text", "panel", "back"} & set(own) and "soft" not in own:
        look["soft"] = between(look["text"], look["panel"], .3)
    pairs = [("text", "back"), ("text", "room"), ("text", "panel"), ("soft", "room"), ("soft", "panel"), ("accent", "room")] + [("text", "button")] * bool(look["button"])
    return look, [f"{a} on {b}" for a, b in pairs if contrast(look[a], look[b]) < 4.5]


def words_of(info, where):
    """Every word on the page, and the words for one tap. A page of before knew other names for some of them."""
    own = {}
    for k, v in info.get("texts", {}).items():
        if k not in TEXTS and k not in OLD:
            stop(f"there is no text '{k}'. Texts are: {', '.join(TEXTS)}.")
        if k in TEXTS or OLD[k]:
            own[k if k in TEXTS else OLD[k]] = str(v)
    kinds = info.get("kinds", KINDS)
    if isinstance(kinds, (list, tuple)):
        kinds = {next((k for k, v in KINDS.items() if v.lower() == str(w).lower()), str(w)): w for w in kinds}
    if not isinstance(kinds, dict):
        stop(f"'kinds' in {where} is a list of words, or {{\"hand\": \"your word for it\"}}.")
    return TEXTS | own, [[str(k), str(v)] for k, v in kinds.items()]


def page(out, data, look, words, line):
    ink = max(("#141414", "#ffffff"), key=lambda c: contrast(c, look["accent"]))
    t = PAGE.read_text(encoding="utf-8")
    fill = dict(LANGUAGE=html.escape(data["language"], True), TITLE=html.escape(data["title"]), LINE=html.escape(line), SCHEME="dark" if shade(look["back"]) < .2 else "light", MESSAGE=str(MESSAGE),
                COLOURS=";".join(f"--{k}:{v or 'none'}" for k, v in look.items()) + f";--ink:{ink};--edge:{look['text']}66;--hair:{look['text']}2b;--shape:{data['size'][0]}/{data['size'][1]}",
                DATA=json.dumps({**data, "texts": words}, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c"))
    for k in re.findall(r"T_(\w+)}}", t):
        fill["T_" + k] = html.escape(words[k], True)
    new = out / "index.html.part"
    new.write_text(re.sub(r"\{\{(\w+)}}", lambda m: fill[m[1]], t), encoding="utf-8")
    new.replace(out / "index.html")


def called(title):
    """A name for files and for the memory of the browser, out of a title."""
    t = "".join(c for c in unicodedata.normalize("NFKD", title.lower()) if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:40].strip("-") or f"film-{sha(title)[:6]}"


def make(master, out, info, opt, where):
    """The page, and what it was made of (made.json): the next time only what has changed is made again. -> what it was made of"""
    src, out = fc.Source(master), Path(out)
    if src.kind != "movie" or not src.steady:
        stop("the master has to be a movie file with a steady number of pictures a second.")
    if odd := [k for k in info if k not in KNOWN and not k.startswith("_")]:
        stop(f"'{odd[0]}' in {where} is not known. Known are: {', '.join(KNOWN)}.")
    if not info.get("title"):
        stop(f"{where} needs a title.")
    limit, height = number(opt, "limit", 29.) * 1e6, number(opt, "height", 720, int) // 2 * 2
    height, F = min(height, src.h // 2 * 2), float(src.fps)
    look, weak = look_of(info, where)
    words, kinds = words_of(info, where)
    captions = get_captions(src, opt.get("captions"))
    out.mkdir(parents=True, exist_ok=True)
    with desk.alone(out / "made.lock"):                        # the film machine and somebody at the keyboard
        made = read(out / "made.json") or {}
        shown, heard = marks(src)
        film = sha(shown(0, src.count), heard(0, src.count), src.count)
        shots, scenes, whence = get_shots(src, info, opt.get("shots"), made.get("cuts") if made.get("film") == film else None)
        cuts = [[s["first"], s["name"]] for s in shots] if whence == "cuts" else []
        chapters = get_chapters(src, info, opt.get("chapters"), scenes)
        shots, scenes = together(shots, chapters, src)
        starts = [s["first"] for s in shots]
        shots = [{**s, "print": shown(a, b)[:8]} for s, a, b in zip(shots, starts, [*starts[1:], src.count])]

        def items(key):
            rows = []
            for c in info.get(key, []):
                c = dict(text=c) if isinstance(c, str) else c
                at = c.get("at", [])
                rows.append(dict(at=[frame_of(x, src, f"'{key}'") for x in (at if isinstance(at, list) else [at])], text=str(c.get("text", ""))))
            return rows
        changes, unsure = items("changes"), items("unsure")
        sound = any(s["codec_type"] == "audio" for s in src.info["streams"])
        how, old = [limit, height, SOUND, FINE, 1], {}
        if made.get("how") == how:
            old = {p["shown"]: p for p in made["parts"] if (out / p["src"]).is_file()}
        if opt.get("page") == "only":
            if not made or sum(p["count"] for p in made["parts"]) != src.count or not all((out / p["src"]).is_file() for p in made["parts"]):
                stop("the movie parts are missing or have another length than before. Run the command once without page=only.")
            parts, said = made["parts"], []
        else:
            longest = max(int(F * 3), int(limit * 8 / 1000 / (LEAST * (height / 720) ** 1.5 + (SOUND if sound else 0) + 8) * F))
            B = old and as_before(made, shots, src.count, longest) or borders(starts, [f for f, _ in scenes], src.count, longest, loud(src) if sound and src.count > longest else np.full(src.count + 1, -60.))
            parts = [dict(first=a, count=b - a, shown=sha(shown(a, b), [f - a for f in starts if a < f < b]), heard=heard(a, b)) for a, b in zip(B, B[1:])]
            for p in parts:                                    # the name says what is in it: a browser never shows the one of before, and what is online already need not go there again
                p["src"] = f"film-{sha(p['shown'], p['heard'], how)[:8]}.mp4"
            todo = {p["src"]: (i, p) for i, p in enumerate(parts, 1) if not (out / p["src"]).is_file()}.values()
            settled(out, made)                                 # the pictures of notes about the film of before, as long as it is there

            def one(job):
                i, p = job
                q = old.get(p["shown"])
                t = part(src, out, i, p["first"], p["first"] + p["count"], starts, limit, height, sound, out / q["src"] if q else None)
                (out / f"film-{i}.part.mp4").replace(out / p["src"])
                return f"{p['src']}: {t}"
            with ThreadPoolExecutor(2) as pool:
                said = list(pool.map(one, todo))
        same = [s["print"] for s in made.get("shots", ())] == [s["print"] for s in shots] and made.get("size") == [src.w, src.h] and all((out / f).is_file() for f in made.get("sheets", ["-"]))
        small = made["sheets"] if same else sheets(src, out, shots)
        eighth = max(i for i, a in enumerate(starts) if a <= src.count // 8)
        at = frame_of(info["poster"], src, "'poster'") if "poster" in info else (starts[eighth] + [*starts, src.count][eighth + 1]) // 2
        poster = kept(out, "poster", src.grab([at], round(src.w * height / src.h / 2) * 2)[at], 84)
        try:
            back = os.path.relpath(src.path.resolve(), out.resolve())
        except ValueError:                                     # another drive
            back = str(src.path.resolve())
        new = dict(name=called(info["title"]), title=info["title"], version=sha(film, starts)[:8], film=film, master=back, stamp=[src.path.stat().st_size, src.path.stat().st_mtime_ns], fps=F, count=src.count, size=[src.w, src.h], how=how,
                   parts=parts, shots=shots, cuts=cuts, sheets=small, files=["index.html", poster, *small, *(p["src"] for p in parts)])
        data = {**{k: new[k] for k in ("name", "title", "version", "fps", "count", "size", "sheets")}, "poster": poster, "language": info.get("language", "en"), "parts": [{k: p[k] for k in ("src", "first", "count")} for p in parts],
                "shots": [[s["first"], s["name"], s["what"], s["print"]] for s in shots], "scenes": scenes, "captions": captions, "changes": changes, "unsure": unsure, "kinds": kinds}
        page(out, data, look, words, info.get("line", ""))
        write(out / "made.json", new, indent=1)
        moved(out, new)
        for f in out.iterdir():                                # only now, and only what this program has made
            if OURS.fullmatch(f.name) and f.name not in new["files"]:
                f.unlink()
    for r in said:
        print("  " + r, flush=True)
    print(("LOOK: " if weak else "OK: ") + f"{out / 'index.html'} with film parts: {len(parts)}{f' ({len(said)} new)' if 0 < len(said) < len(parts) else '' if said else ' (as they were)'}, shots: {len(shots)}, chapters: {len(chapters)}, captions: {len(captions)}, changes: {len(changes)}, open questions: {len(unsure)}.")
    if weak:
        print("  hard to read, choose other colours: " + ", ".join(weak))
    if not captions:
        print("Note: there are no captions.")
    return new, int(bool(weak))


# -------------------------------------------------------------------- what the client has said
def load(out):
    return read(out / "notes.json") or []


def waiting(out):
    """The notes that nobody has answered yet, oldest first."""
    return [n for n in load(out) if n["state"] not in CLOSED]


def placed(n, made):
    """Where a note lies in the film as it is now -> (its shot, the picture of the film), or (None, None). One about an earlier version goes with its shot: found by what one saw in it, by its storyboard, and then by its name, because shots are counted
    and one less moves all that follow."""
    S = made["shots"]
    if n["film"] == made["version"]:
        return max((s for s in S if s["first"] <= n["picture"]), key=lambda s: s["first"]), n["picture"]
    q = n.get("now") or {"print": n["print"], "plan": n["plan"], "name": n["shot"]}
    s = next((s for k in ("print", "plan", "name") for s in S if q.get(k) and s[k] == q[k]), None)
    if s is None:
        return None, None
    end = min([t["first"] for t in S if t["first"] > s["first"]] + [made["count"]])
    return s, max(s["first"], min(s["first"] + int(n["into"] * made["fps"] + NEAR), end - 1))


def rewrite(out, turn):
    """notes.json is changed, and with it the same beside the page as a script (notes.js): a page that was only opened as a file can read no list, but it can read that, and so it shows the answers too."""
    def both(N):
        N, new = turn(N), out / f"notes.{os.getpid()}.js.new"
        new.write_text("self.NOTES = " + json.dumps([public(n) for n in N], ensure_ascii=False) + ";\n", encoding="utf-8")
        new.replace(out / "notes.js")
        return N
    return desk.change(out / "notes.json", both, list)


def moved(out, made):
    """A new version is there: every note remembers under which name its shot goes now."""
    if (out / "notes.json").exists():
        def turn(N):
            for n in N:
                if n["film"] != made["version"] and (s := placed(n, made)[0]):
                    n["now"] = {k: s[k] for k in ("print", "plan", "name")}
            return N
        rewrite(out, turn)


def still(out, made, n):
    """The picture of a note, as large as the film has it, made once. An earlier version of which nobody has kept one: how the same place looks now. -> its file or None"""
    f, master = out / "notes" / f"{n['id']}.jpg", (out / made["master"]).resolve()
    if f.is_file():
        return f
    s, at = placed(n, made)
    f = f if n["film"] == made["version"] else f.with_stem(f"{n['id']}-now-{made['version']}")
    if s is None or f.is_file():
        return f if s else None
    if master.is_file() and [master.stat().st_size, master.stat().st_mtime_ns] == made["stamp"]:
        got = fc.Source(master).grab([at], made["size"][0]).get(at)
    else:                                                      # it has been printed anew since: the page still has this version, a little smaller
        p = next(p for p in reversed(made["parts"]) if p["first"] <= at)
        got = fc.Source(q).grab([at - p["first"]], fc.Source(q).w).get(at - p["first"]) if (q := out / p["src"]).is_file() else None
    if got is None:
        return None
    f.parent.mkdir(exist_ok=True)
    part = f.with_name(f"{f.stem}.{os.getpid()}.{threading.get_ident()}.part.jpg")
    cv2.imwrite(str(part), got, [cv2.IMWRITE_JPEG_QUALITY, 93])
    part.replace(f)
    return f


def stage(n, made, today):
    """How far a note has come that nobody has answered yet: "repair" (nothing has changed in its shot since it was written), "print" (somebody has worked on the shot, and the client cannot see it yet) or "look" (it is printed: is it right now? Then
    they get their answer). today: what the shot is made of now. For a word about the sound its sound counts, for all others the pictures, and without a word both."""
    i = 0 if n["kind"] and n["kind"] not in ("sound", "words") else 1
    s = placed(n, made)[0]
    page, was = (s or {}).get("drawn") or [], n.get("drawn") or []
    return "repair" if not page or not today else "print" if page[i] != today[i] else "look" if was and was[i] != page[i] else "repair"


def settled(out, made):
    """Before a version goes away: the picture of every note about it that still waits."""
    for n in waiting(out) if made else ():
        if n["film"] == made["version"]:
            still(out, made, n)


def tidy(q, made, way):
    """One note as it came in -> a row of notes.json, or None if it is none. Nothing in it is trusted: it becomes words in an order and the name of a file."""
    if not isinstance(q, dict) or not ID.fullmatch(str(q.get("id"))):
        return None
    t, text = q.get("t"), re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", " ", str(q.get("text") or "")).strip()[:10000]
    if isinstance(t, bool) or not isinstance(t, (int, float)) or not 0 <= t < 1e6 or not text:
        return None
    word = lambda k, most=60: " ".join(str(q.get(k) or "").split())[:most]
    into = q.get("into")
    n = dict(id=q["id"], t=round(float(t), 3), picture=min(int(t * made["fps"] + NEAR), made["count"] - 1), shot=word("shot"), into=round(float(into), 3) if isinstance(into, (int, float)) and 0 <= into < 1e6 else 0., what="", kind=word("kind"), text=text,
             made=word("made") if re.fullmatch(r"\d{4}-\d\d-\d\dT[\d:.]+Z", word("made")) else datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z"), film=word("film") or made["version"], print=word("print"), plan="", drawn=[],
             state=q["state"] if q.get("state") in STATES and way == "claude" else "saved", reply=word("reply", 10000) if way == "claude" else "", way=way)
    if n["film"] == made["version"]:
        s = placed(n, made)[0]
        n.update(shot=s["name"], into=round(n["picture"] / made["fps"] - s["first"] / made["fps"], 3), what=s["what"], print=s["print"], plan=s["plan"], drawn=s["drawn"])
    return n


def add(out, rows):
    """New notes go into notes.json, and one that is there already is not written twice. -> the new ones"""
    new = []

    def turn(N):
        have = {n["id"]: n for n in N}
        for n in rows:
            if n["id"] not in have:
                N.append(n), new.append(n)
                have[n["id"]] = n
            elif STATES.index(n["state"]) > STATES.index(have[n["id"]]["state"]):      # answered in the list of the artifact
                have[n["id"]].update(state=n["state"], reply=n["reply"] or have[n["id"]]["reply"])
        return sorted(N, key=lambda n: n["made"])
    if rows:
        rewrite(out, turn)
    return new


def public(n):
    """What the page has to know about a note."""
    return {k: n[k] for k in ("id", "t", "into", "shot", "print", "film", "kind", "text", "made", "state", "reply")}


def downloads():
    """The folder into which a browser saves."""
    if os.environ.get("CEL_DOWNLOADS"):
        return Path(os.environ["CEL_DOWNLOADS"])
    f = Path.home() / ".config" / "user-dirs.dirs"             # Linux: it may have another name in another language
    m = re.search(r'^XDG_DOWNLOAD_DIR="\$HOME/([^"]+)"', f.read_text(encoding="utf-8", errors="replace"), re.M) if f.is_file() else None
    return Path.home() / (m[1] if m else "Downloads")


FORM = re.compile(r"(\d+:\d\d) \(shot (.*?), ([\d.]+) s\): (.*?)\s*\[cel screening: note (n[0-9a-z]+) of (\w+)\]", re.S)      # how the page writes to Claude: index.html, "letter". The end tells an agent that has forgotten everything which program takes it


def rows_in(x):
    """The notes in something that somebody names, and the way they came: a file that the page has saved, the list of the artifact as its tools write it down, or a message."""
    if not os.path.isfile(x):
        got = [dict(id=m[5], t=float(m[3]), shot=m[2], text=m[4], film=m[6]) for m in FORM.finditer(x)]
        return got or stop(f"'{x[:80]}' is no file, and no message of the page: that ends with [cel screening: note ...]."), "claude"
    t, q = Path(x).read_text(encoding="utf-8-sig"), []
    try:
        q = json.loads(t)
    except ValueError:                                         # one document in each line, and perhaps some words around them
        for r in t.splitlines():
            with contextlib.suppress(ValueError):
                q.append(json.loads(r))
    way = "file" if isinstance(q, dict) and isinstance(q.get("notes"), list) else "claude"
    q = next((q[k] for k in ("notes", "docs", "documents") if isinstance(q.get(k), list)), [q]) if isinstance(q, dict) else q
    return [{**r["data"], "id": r.get("id")} if isinstance(r, dict) and isinstance(r.get("data"), dict) else r for r in q], way


def gather(out, more=()):
    """What the page has saved as a file, and what else is named, comes into notes.json. Nobody has to say that it is there, and nothing is taken away. -> what there is to say about it"""
    made, said = read(out / "made.json"), []
    try:
        files = sorted(downloads().glob(f"notes-{made['name']}*.json"), key=lambda f: f.stat().st_mtime)
    except OSError:                                            # nobody has allowed this program to look there
        files = []
    for f in files:
        q = read(f)
        if isinstance(q, dict) and q.get("name") == made["name"] and isinstance(q.get("notes"), list) and (new := add(out, [n for n in (tidy(r, made, "file") for r in q["notes"]) if n])):
            said.append(f"{len(new)} note{'s' * (len(new) > 1)} taken in from {f'~/{f.relative_to(Path.home())}' if f.is_relative_to(Path.home()) else f}. The file stays there")
    for x in more:
        got, way = rows_in(x)
        rows = [n for n in (tidy(r, made, way) for r in got) if n]
        said.append(f"{len(add(out, rows))} of {len(rows)} notes are new")
    return said


def clock(t, fine=False):
    return f"{int(t // 60)}:{t % 60:05.2f}" if fine else f"{int(t // 60)}:{int(t % 60):02d}"


def seen_by(out, made, n):
    """One note as an agent can work with it."""
    s, at = placed(n, made)
    f, own = still(out, made, n), n["film"] == made["version"]
    fps, first = made["fps"], (s or {}).get("first", 0)
    return dict(id=n["id"], time=clock(n["t"], True), second=n["t"], picture=n["picture"], shot=n["shot"], shot_picture=int(n["into"] * fps + NEAR), shows=n["what"] or (s or {}).get("what", ""), kind=n["kind"], words=n["text"], state=n["state"], reply=n["reply"],
                still=str(f) if f else "", written=n["made"], version="this" if n["film"] == made["version"] else "an earlier one", **({} if own else {"now": dict(shot=s["name"], picture=at, shot_picture=at - first, time=clock(at / fps, True)) if s else None}))


def said_so(q):
    """The same in words."""
    L = [f"{q['id']}  {q['time']}  shot {q['shot']}, picture {q['shot_picture']} of it  [{'new' if q['state'] == 'saved' else q['state']}]  {q['words']}"]
    L += [f"    it shows: {q['shows']}"] if q["shows"] else []
    if "now" in q:
        L.append("    written about an earlier version. " + (f"Now it is shot {q['now']['shot']}, {q['now']['time']}" if q["now"] else "Its shot is not in the film any more"))
    return L + ([f"    picture: {q['still']}"] if q["still"] else []) + ([f"    answered: {q['reply']}"] if q["reply"] else [])


def row_for(n, state, words=""):
    """What the list of the artifact has to learn."""
    return {"op": "merge", "path": f"notes/{n}", "data": {"state": state, **({"reply": words} if words else {})}}


def notes_(out, more, as_json=False, waiting_only=False):
    said, made = gather(out, more), read(out / "made.json")
    N = [seen_by(out, made, n) for n in load(out)]
    ways = {n["id"]: n["way"] for n in load(out)}
    new = {q["id"] for q in N if q["state"] == "saved"}

    def turn(L):
        for n in L:
            n["state"] = "read" if n["id"] in new and n["state"] == "saved" else n["state"]
        return L
    if new:                                                    # whoever wrote it sees that it has been read
        rewrite(out, turn)
    left = [q for q in N if q["state"] not in CLOSED]
    if as_json:
        print("\n".join(said), file=sys.stderr, end="\n" * bool(said))
        print(json.dumps(N, ensure_ascii=False, indent=1))
        return int(bool(left))
    print("\n".join(said + [f"{made['title']}: {len(N)} note{'s' * (len(N) != 1)}, {len(left)} wait{'s' * (len(left) == 1)} for an answer"] + [r for q in (left if waiting_only else N) for r in said_so(q)]))
    if rows := [row_for(k, "read") for k in new if ways[k] == "claude"]:
        print(f"So that the page says that you have read them: db_write, ops {json.dumps(rows)}")
    if left:
        print(f"When it is repaired: {command(out, 'answer')} {left[0]['id']} done \"what is different now\"     or: meant \"why it stays as it is\"")
    return int(bool(left))


def answer_(out, name, state, words):
    if state not in STATES[1:]:
        stop(f"'{state}' is no answer. There are: {', '.join(STATES[1:])}.")
    if state in CLOSED and len(words.split()) < 4:
        stop(f"\"{state}\" closes the note, and the client reads why. Write a sentence of at least four words: {'what is different now' if state == 'done' else 'why it stays as it is'}.")
    got = []

    def turn(N):
        for n in N:
            if n["id"] == name:
                n.update(state=state, reply=words or n["reply"], answered=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z"))
                got.append(n)
        return N
    if any(n["id"] == name for n in load(out)):
        rewrite(out, turn)
    elif not ID.fullmatch(name):
        stop(f"there is no note '{name}'. There are: {', '.join(n['id'] for n in load(out)) or 'none yet'}.")
    if got:
        left = len(waiting(out))
        print(f"OK {name} is \"{state}\" now. {left or 'No'} note{'s' * (left > 1)} still wait{'s' * (left < 2)} for an answer." + (" The page on this computer shows it." if got[0]["way"] != "claude" else ""))
    else:
        print(f"LOOK {name} is not in {out / 'notes.json'}, so nothing was kept here. Did it come from the artifact? First: {command(out, 'notes')} \"the message, as it came\"")
    if not got or got[0]["way"] == "claude":
        print(f"The list of the artifact: db_write, ops {json.dumps([row_for(name, state, words)], ensure_ascii=False)}     with \"ifVersion\" as db_get gives it for this path")
    same = None
    if got and state == "done":
        print(f"Which gate should have seen it? line.py missed FILM {got[0]['shot']} \"{got[0]['text'][:60]}\"")
        s = placed(got[0], read(out / "made.json"))[0]
        if same := s and s["print"] == got[0]["print"] and got[0]["kind"] not in ("sound", "words"):      # words alone have never repaired a hand
            print(f"LOOK shot {s['name']} still shows the very pictures about which the client wrote this. Is it printed?")
    return int(not got or bool(same))


# -------------------------------------------------------------------- how the client gets it
def folder(path):
    """The folder of a page, also for somebody who names the film folder."""
    p = Path(path)
    return next((d.resolve() for d in (p, p / "out" / "screening") if (d / "made.json").is_file()), None) or stop(
        f"there is no screening page in {p}. " + (f"First: {command(p / 'out' / 'screening', 'film')}" if (p / "about.json").is_file() else "First: screening.py MASTER.mp4 OUTDIR FILM.json"))


def command(out, word):
    """A command of this program as one can type it."""
    out = Path(out).resolve()
    home = out.parents[1] if out.parts[-2:] == ("out", "screening") and (out.parents[1] / "about.json").is_file() else None
    first = f"{shlex.quote(str(home / 'cel'))} screening" if home and (home / "cel").is_file() else f"python3 {shlex.quote(str(HERE / 'screening.py'))}"
    return f"{first} {word} {shlex.quote(str(home or out))}"


def desk_(out, patience=60.):
    made = read(out / "made.json")

    def get(name):
        now = read(out / "made.json") or made                  # the film may be printed anew while somebody looks at it
        if name in ("", "index.html"):
            return (out / "index.html").read_text(encoding="utf-8")
        if name == "notes":
            return {"desk": True, "version": now["version"], "notes": [public(n) for n in load(out)]}
        return out / name if name in now["files"] and (out / name).is_file() else None

    def post(name, q):
        now = read(out / "made.json") or made
        if name == "note" and (n := tidy(q, now, "desk")):
            if add(out, [n]):
                print(f"NOTE {n['id']}  {clock(n['t'], True)}  shot {n['shot']}: {n['text']}", flush=True)
                threading.Thread(target=still, args=(out, now, n), daemon=True).start()      # now, because in an hour the film may be another one
            return True
        if name == "drop":                                     # taken back by whoever wrote it, as long as nobody has read it
            gone = [n for n in load(out) if n["id"] == q["id"] and n["state"] == "saved"]
            if not gone:
                return None
            rewrite(out, lambda N: [n for n in N if n["id"] != q["id"] or n["state"] != "saved"])
            print(f"GONE {q['id']}  taken back", flush=True)
            return True
    desk.host(get, post, patience, 49152 + int(sha(str(out))[:8], 16) % 16000)      # the same place every time: a browser keeps what was seen for each address
    return notes_(out, (), waiting_only=True)


def calls_(out):
    made = read(out / "made.json")
    files = [(f, (out / f).stat().st_size) for f in made["files"]]
    if big := [f"{f} ({n / 1e6:.0f} MB)" for f, n in files if n > FILE]:
        stop(f"{', '.join(big)}: no file above {FILE / 1e6:.0f} MB goes online. Make the page again with limit={FILE / 1e6:.0f} or less.")
    loads = [[]]
    for f, n in files:                                         # the page and its pictures stand first, so they are in the first one
        if loads[-1] and sum(m for _, m in loads[-1]) + n > UPLOAD:
            loads.append([])
        loads[-1].append((f, n))
    print(f"{made['title']}: {len(files)} files, {sum(n for _, n in files) / 1e6:.0f} MB, in {len(loads)} upload{'s' * (len(loads) > 1)}. To publish them with the artifact tools (publish_files), one after the other:")
    for i, L in enumerate(loads, 1):
        first = {"title": made["title"], "icon": "film"} if i == 1 else {"slug": "SLUG", "base_version": "VERSION"}
        print(f"{i}. {sum(n for _, n in L) / 1e6:.1f} MB\n" + json.dumps({**first, "files": [{"as": f, "path": str(out / f)} for f, _ in L]}, ensure_ascii=False))
    print('Then once (declare_capabilities) the two things that the page may use:\n  "comments": {}     every note goes to you as a comment at once\n'
          '  "db": {"rules": [{"path": "", "read": "owner", "write": "owner"}]}     the list with your answers, which nobody but the owner reads or writes')
    print("Is it online already? Ask list_files. A file that is there under the same name is the same: leave it out. The upload with index.html goes last then, and \"remove\" takes away what is not named here. Nothing else from this folder goes online.\n"
          f"A note comes as a message. {command(out, 'notes')} \"the message\" makes its picture and lets the line know of it; {command(out, 'answer')} ID ... prints the row with your answer.")
    return 0


def how_to_show(out):
    return f"Show it. Claude: {command(out, 'calls')}     Everybody else: {command(out, 'desk')}"


def film_(home, movie=None, new=()):
    """The page of a film of this skill. What stands on it: about.json, "screening". new: the shots that look different from the last print."""
    from material import Material, Wrong
    home = Path(home).resolve()
    about = read(home / "about.json")
    if about is None:
        stop(f"there is no film in {home}: about.json is missing.")
    q = about.get("screening", {})
    if isinstance(q, str):
        print(f"No screening page: about.json says \"{q}\"")
        return 0
    if movie is None:
        import line
        try:
            movie = line.printed(Material(home))
        except Wrong as e:
            stop(str(e))
        movie = movie or max((home / "out").glob("preview_*.mp4"), key=lambda f: f.stat().st_mtime, default=None)
        if movie is None:
            stop(f"nobody has printed {home.name} yet, or the print is older than the storyboards. First: night.py print")
    movie = Path(movie).resolve()
    out, srt = (home / "out" if movie.parent == home else movie.parent) / "screening", movie.with_name(f"{movie.stem.removeprefix('preview_')}.srt")
    S = {s["shot"]: s["first"] for s in Material(home).shots()}
    changed = [f"f{S[n]}" for n in new if n in S]
    day = time.localtime(movie.stat().st_mtime)
    info = {"title": about.get("title", home.name), "line": f"Print of {day.tm_mday} {time.strftime('%B %Y, %H:%M', day)}" + (". A preview: not every piece has been looked at yet" if movie.stem.startswith("preview_") else ""), **q,
            "changes": [*q.get("changes", ()), *([{"at": changed, "text": "These shots look different from the last print."}] if changed else ())]}
    code = make(movie, out, info, {"captions": str(srt)} if srt.is_file() else {}, 'about.json, "screening",')[1]
    print(how_to_show(out))
    return code


def main(args):
    if not args or args[0] in ("-h", "--help", "help"):
        print(__doc__)
        return 0
    word, rest = args[0], args[1:]
    if word == "film" and rest:
        return film_(rest[0], next((a for a in rest[1:] if not a.startswith("new=")), None), [n for a in rest[1:] if a.startswith("new=") for n in a[4:].split(",") if n])
    if word in ("calls", "desk") and len(rest) == 1:
        return {"calls": calls_, "desk": desk_}[word](folder(rest[0]))
    if word == "notes" and rest:
        return notes_(folder(rest[0]), [a for a in rest[1:] if a != "--json"], "--json" in rest)
    if word == "answer" and len(rest) in (3, 4):
        return answer_(folder(rest[0]), *rest[1:3], " ".join(rest[3:]).strip())
    if word in ("film", "calls", "desk", "notes", "answer"):
        stop(f"{word} wants other words. How it goes: screening.py --help")
    pos, opt = options(args, ("limit", "height", "shots", "captions", "chapters", "page"))
    if len(pos) not in (2, 3):
        stop("screening needs: MASTER OUTDIR FILM.json")
    home = film_of(pos[0])
    info = parsed(pos[2]) if len(pos) == 3 else {"title": read(home / "about.json").get("title", home.name)} if home else stop(f"nobody knows what '{pos[0]}' is called. FILM.json is missing: start from {HERE.parent / 'assets/screening/example.json'}.")
    if not isinstance(info, dict):
        stop(f"'{pos[2]}' has to be {{\"title\": ...}}.")
    code = make(pos[0], pos[1], info, opt, pos[2] if len(pos) == 3 else "about.json")[1]
    print("This cannot tell: whether the page works on the viewer's phone. Open it there once, play, jump to a shot, write a note.")
    print(how_to_show(pos[1]))
    return code


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
