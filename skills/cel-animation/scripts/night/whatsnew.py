"""What is new: every shot that looks different from the film before, the old one above and the new one below, with the sound of the old cut, so that only the picture is judged. For whoever decides, on a phone: they see at one glance what was done, and what was
spoiled beside it. An old shot that has become two stands beside both of them, and what the client had written about it stands on the picture.
Nobody has to ask for it: press.py keeps the strips that it replaces, and each time the whole film is joined it lies in FILM/out/whats-new.mp4. Its shots and its sound are kept for the next time (last-cut.json, last-cut.m4a)."""
import json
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
    """A strip, or several one after the other, as small grey pictures."""
    if isinstance(strip, list):
        return np.concatenate([pictures(s) for s in strip])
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


def said_of(s):
    """What the table knows about a shot, for the comparison with the next film: its name, where it begins, how long it is, and by what one knows it again"""
    row = getattr(s, "row", None) or {}
    return {"name": s.name, "start": s.start, "n": getattr(s, "n", 0), "plan": f"{row.get('place', '')} {row.get('note', '') or s.name}"}


def same_shots(was, now):
    """[(old name, [new names])]: which shot is which. Shots are counted, so one more moves all names behind it; they are found by their plan. One that has become two (or three) stands beside all of them: the old length is spread over what lies there now."""
    from difflib import SequenceMatcher
    m = SequenceMatcher(None, [q["plan"] for q in was], [q["plan"] for q in now], autojunk=False)
    to, out = {i + k: j + k for i, j, n in m.get_matching_blocks() for k in range(n)}, []
    left = [j for j in range(len(now)) if j not in to.values()]
    for i in [i for i in range(len(was)) if i not in to]:      # the plan was changed: the same name is the same shot, if nobody else has it
        if (j := next((j for j in left if now[j]["name"] == was[i]["name"]), None)) is not None:
            to[i] = j
            left.remove(j)
    for i, j in sorted(to.items()):
        J, n = [j], was[i]["n"]
        while J[-1] + 1 in left and n and sum(now[k]["n"] for k in J) < .8 * n and sum(now[k]["n"] for k in [*J, J[-1] + 1]) <= 1.35 * n:
            J.append(J[-1] + 1)
            left.remove(J[-1])
        out.append((was[i]["name"], [now[k]["name"] for k in J]))
    return out


def wrote(F, names):
    """What the client has written about this shot on the screening page"""
    try:
        N = json.loads((F.out / "screening" / "notes.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    return next((f"You wrote: {' '.join(str(n.get('text', '')).split())[:64]}" for n in reversed(N) if str(n.get("shot")) in names), "")


def make(F, film, wide):
    """-> a line about it, or nothing if this is the first print or nothing looks different"""
    folder, out, kept, tone = F.out / "before", F.out / "whats-new.mp4", F.out / "last-cut.json", F.out / "last-cut.m4a"
    now = [said_of(s) for s in F.shots]
    try:
        was = json.loads(kept.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        was = now
    try:
        return compare(F, film, wide, folder, out, {q["name"]: q for q in was}, same_shots(was, now), tone if was is not now and tone.exists() else None)
    finally:                                                   # the film that the next one is compared with: its shots, and its sound
        kept.write_text(json.dumps(now, ensure_ascii=False), encoding="utf-8")
        half = tone.with_name("last-cut.part.m4a")
        r = subprocess.run([sound.tool("ffmpeg"), "-y", "-v", "error", "-i", str(film), "-vn", "-c:a", "aac", "-b:a", "128k", str(half)], capture_output=True)
        half.replace(tone) if not r.returncode and half.exists() else half.unlink(missing_ok=True)


def compare(F, film, wide, folder, out, was, same, tone):
    new = {s.name: s for s in F.shots}
    S = [(old, names, next((f for f in (folder / f"{old}_{wide}.mp4", F.strip(new[names[0]], wide) if old == names[0] else folder / "-") if f.exists()), None), [F.strip(new[n], wide) for n in names]) for old, names in same]
    S = [(*much(a, B), old, names, a, B) for old, names, a, B in S if a and all(b.exists() for b in B) and [a] != B]
    S = sorted((q for q in S if q[0] > 0), key=lambda q: -q[0])
    first = lambda q: new[q[4][0]].start
    last[:] = [n for q in sorted(S, key=first) for n in q[4]]
    if not S:
        shutil.rmtree(folder, ignore_errors=True)
        return ""
    names, S = list(last), sorted(S[:MOST], key=first)
    high = 2 * round(WIDE * F.h / F.w / 2)
    cmd, line, ends, marks, i = [sound.tool("ffmpeg"), "-y", "-v", "error", "-i", str(film), *(["-i", str(tone)] if tone else [])], [], "", [], 1 + bool(tone)
    for k, (_, a, b, old, here, before, B) in enumerate(S):
        two = F.out / f"whats-new.{k}a.png", F.out / f"whats-new.{k}b.png"
        label(two[0], f"BEFORE  {old}", WIDE, high)
        label(two[1], f"NOW  {' + '.join(here)}" + (f"   {w}" if (w := wrote(F, {old, *here})) else ""), WIDE, high)
        marks += two
        cmd += [x for f in (before, *two, *B) for x in ("-i", str(f))]
        n = max(a, b)
        fit, hold = f"scale={WIDE}:{high},setsar=1", lambda m: f"tpad=stop_mode=clone:stop={n - m},settb=1/{F.fps:g},setpts=N"      # the same clock in both halves, else one picture is shown twice
        line += [f"[{i}:v]{fit},{hold(a)}[a{k}]", *(f"[{i + 3 + j}:v]{fit}[p{k}_{j}]" for j in range(len(B))), "".join(f"[p{k}_{j}]" for j in range(len(B))) + f"concat=n={len(B)}:v=1:a=0,{hold(b)}[b{k}]",
                 f"[a{k}][{i + 1}:v]overlay=0:0[c{k}]", f"[b{k}][{i + 2}:v]overlay=0:0[d{k}]", f"[c{k}][d{k}]vstack[v{k}]"]
        q = was.get(old, {}) if tone else {"start": new[here[0]].start, "n": b}      # with the sound of the old cut: only the picture is new
        line.append(f"[{int(bool(tone))}:a]atrim={q['start'] / F.fps:.4f}:{(q['start'] + (q['n'] or a)) / F.fps:.4f},asetpts=PTS-STARTPTS,apad=whole_dur={n / F.fps:.4f},atrim=0:{n / F.fps:.4f}[s{k}]")
        ends += f"[v{k}][s{k}]"
        i += 3 + len(B)
    line.append(f"{ends}concat=n={len(S)}:v=1:a=1[v][s]")
    half = out.with_name("whats-new.part.mp4")
    r = subprocess.run([*cmd, "-filter_complex", ";".join(line), "-map", "[v]", "-map", "[s]", "-c:v", "libx264", "-crf", "21", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart", str(half)], capture_output=True, text=True)
    [m.unlink(missing_ok=True) for m in marks]
    if r.returncode:                                           # the film is there and right; this is only the way to look at it
        half.unlink(missing_ok=True)
        return f"\nLOOK what is new could not be shown: {r.stderr.strip()[-200:]}"
    half.replace(out)
    shutil.rmtree(folder, ignore_errors=True)
    more = [f"{q[3]} has become {' and '.join(q[4])}" for q in S if len(q[4]) > 1]
    return f"\n   new since the film before: {', '.join(names[:12])}{f' and {len(names) - 12} more' if len(names) > 12 else ''}{f' ({chr(59).join(more[:4])})' if more else ''}. The old one above, the new one below: {out}"
