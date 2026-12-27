"""What is new: every shot that looks different from the film before, the old one above and the new one below, with the sound of the new film. Whoever has seen the last version sees at one glance what was done, and what was spoiled beside it.
Nobody has to ask for it: press.py keeps the strips that it replaces, and each time the whole film is joined it lies in FILM/out/whats-new.mp4."""
import os
import shutil
import subprocess
from pathlib import Path

import numpy as np

from . import sound

WIDE, SMALL, GRAIN, MOST = 960, 160, 10, 40                    # points of each half; points on which they are compared; so much of 255 is only the noise of packing; shots, the most changed first
last = []                                                      # the names of the shots that looked different the last time somebody asked


def keep(strip):
    """Before a shot is printed anew: its strip as it is in the last film. Printed three times since then it is still that one."""
    old = strip.parent.parent / "before" / strip.name
    if not strip.exists() or old.exists():
        return
    old.parent.mkdir(exist_ok=True)
    try:
        os.link(strip, old)                                    # costs no place
    except OSError:
        shutil.copy2(strip, old)


def pictures(strip):
    """A strip as small grey pictures."""
    r = subprocess.run([sound.tool("ffmpeg"), "-v", "error", "-i", str(strip), "-vf", f"scale={SMALL}:{SMALL * 9 // 16},format=gray", "-f", "rawvideo", "-"], capture_output=True)
    return np.frombuffer(r.stdout, np.uint8).reshape(-1, SMALL * 9 // 16, SMALL).astype(np.int16)


def much(old, new):
    """How different two strips look: 0 if one sees no difference."""
    a, b = pictures(old), pictures(new)
    n = min(len(a), len(b))
    d = np.abs(a[:n] - b[:n])
    return float((d > GRAIN).mean()) + abs(len(a) - len(b)) / max(len(a), len(b), 1), len(a), len(b)


def label(file, words, wide, high):
    import skia as sk
    s = sk.Surface(wide, high)
    c, f = s.getCanvas(), sk.Font(None, wide / 32)
    c.clear(0)
    c.drawRoundRect(sk.Rect.MakeXYWH(12, 12, f.measureText(words) + 24, wide / 32 * 1.6), 8, 8, sk.Paint(Color=0xa0000000, AntiAlias=True))
    c.drawString(words, 24, 12 + wide / 32 * 1.15, f, sk.Paint(Color=0xffffffff, AntiAlias=True))
    s.makeImageSnapshot().save(str(file), sk.kPNG)


def make(F, film, wide):
    """-> a line about it, or nothing if this is the first print or nothing looks different"""
    folder, out = F.out / "before", F.out / "whats-new.mp4"
    S = [(s, folder / f"{s.name}_{wide}.mp4", F.strip(s, wide)) for s in F.shots]
    S = [(*much(a, b), s, a, b) for s, a, b in S if a.exists() and b.exists()]
    S = sorted((q for q in S if q[0] > 0), key=lambda q: -q[0])
    last[:] = [q[3].name for q in sorted(S, key=lambda q: q[3].start)]
    if not S:
        shutil.rmtree(folder, ignore_errors=True)
        return ""
    names, S = last, sorted(S[:MOST], key=lambda q: q[3].start)
    high = 2 * round(WIDE * F.h / F.w / 2)
    marks = [F.out / f"whats-new.{k}.png" for k in "ab"]
    label(marks[0], "BEFORE", WIDE, high)
    label(marks[1], "NOW", WIDE, high)
    cmd, line, ends = [sound.tool("ffmpeg"), "-y", "-v", "error", "-i", str(film), "-i", str(marks[0]), "-i", str(marks[1])], [], ""
    for i, (_, a, b, s, old, new) in enumerate(S):
        cmd += ["-i", str(old), "-i", str(new)]
        n = max(a, b)
        half = lambda k, m, q: f"[{3 + 2 * i + k}:v]scale={WIDE}:{high},setsar=1,tpad=stop_mode=clone:stop={n - m}[{q}{i}]"
        line += [half(0, a, "a"), half(1, b, "b"), f"[a{i}][b{i}]vstack[v{i}]", f"[0:a]atrim={s.start / F.fps:.4f}:{(s.start + b) / F.fps:.4f},asetpts=PTS-STARTPTS,apad=whole_dur={n / F.fps:.4f}[s{i}]"]
        ends += f"[v{i}][s{i}]"
    line += [f"{ends}concat=n={len(S)}:v=1:a=1[v][s]", "[v][1:v]overlay=0:0[w]", f"[w][2:v]overlay=0:{high}[x]"]
    half = out.with_name("whats-new.part.mp4")
    r = subprocess.run([*cmd, "-filter_complex", ";".join(line), "-map", "[x]", "-map", "[s]", "-c:v", "libx264", "-crf", "21", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart", str(half)], capture_output=True, text=True)
    [m.unlink(missing_ok=True) for m in marks]
    if r.returncode:                                           # the film is there and right; this is only the way to look at it
        half.unlink(missing_ok=True)
        return f"\nLOOK what is new could not be shown: {r.stderr.strip()[-200:]}"
    half.replace(out)
    shutil.rmtree(folder, ignore_errors=True)
    return f"\n   new since the film before: {', '.join(names[:12])}{f' and {len(names) - 12} more' if len(names) > 12 else ''}. The old one above, the new one below: {out}"
