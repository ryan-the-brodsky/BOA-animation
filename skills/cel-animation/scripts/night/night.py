#!/usr/bin/env python3
"""The film machine and the person tool: one table of layouts becomes pictures, sheets, clips and a film. All fields of the table: Night.md.

FILM is a folder with film.json and the folders people, places, things, sounds. What is missing gets a stand-in, so a film can be seen from the first hour on.

  looking    night.py sheet FILM                   one picture for every shot, in order: the film at one glance
             night.py sheet FILM 03                eight moments of one shot
             night.py frame FILM 03 12             one picture, large
             night.py clip  FILM 03 [05]           one shot, or shot 03 to 05, with sound
  checking   night.py check FILM [03 ...]          heads cut, things that hover or vanish, a size twice in a row ... with shot and picture number
             night.py alive FILM [03 ...]          how much is new in every shot, before anything is printed, beside what professional films have
             night.py moves FILM [MOVIE]           every movement of the PRINTED film, measured (movement.py): is it drawn or only pushed, does it come to rest
             night.py hear  FILM                   mixes the sound and measures it: dead pauses, blows, voices without distance, movements that nobody hears
  a drawing  night.py faces FILM NAME              what the tool found in the drawing, and 21 faces of it
             night.py gate  FILM NAME [hands=up]   the same and the measured faults, also in another state. Then look, and answer:
             night.py yes   FILM NAME              or:  night.py no FILM NAME "the thumb is on the wrong side"
                                                   a yes against a measured fault needs the reason: night.py yes FILM NAME "why it is right"
  printing   night.py print FILM [03 ...]          every shot that is old, and why it is, then the film. With numbers: only these shots
                                                   beside the film lies whats-new.mp4: what looks different from the last one, before above, now below
                                                   and screening/: the page on which the client watches it and writes notes (screening.py). The last line says how to show it
             night.py join  FILM                   the strips and the sound once more, for example after a new recording

  --wide 960     width of the picture. Usual: 1920 for frame and print (960 for print if the mode of the film is sketch), 960 for clip
  --out FILE     where a sheet or a frame goes. Usual: FILM/out. With clip, print and join: the folder for the strips and the film
  --again        print also what has not changed
  --why          print nothing, only say what is old
  --hands 2      print so many shots at once. With less than --room 1.5 and --memory .7 (GB that are free) no new shot begins, and after --patience 30 (minutes) it ends
  --sound FILE   print, clip and join: your own mix in place of the sound of the storyboards
  --final        print, clip and join: no old strip and no stand-in may be in the film
  --anyway "why"  print or join the whole film although film.json is older than a storyboard, a strip is out of date or a gate of the line stands on FAULT. The reason goes into the report

The first word of an answer: OK (ends with 0), LOOK (somebody has to look, ends with 1), CANNOT RUN (ends with 2)."""
if __name__ == "__main__":                                     # the Python that has the packages
    import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import right_python; sys.path.pop(0); right_python.go()
import argparse
import json
import subprocess
import sys
import time
import traceback
from pathlib import Path

sys.dont_write_bytecode = True
sys.path[0] = str(Path(__file__).resolve().parents[1] / "stage")
import turn                                                    # the queue of this computer. Between two shots a long job lets others go first: turn.next_please()
sys.path[0] = str(Path(__file__).resolve().parents[1])         # so the parts are night.film, night.face ... and never clash with files of the drawing kit
try:
    import skia as sk

    from night import checks, film, gate, hearing, press, sound
    from night.drawing import font, surface
    from night.effects import paint
    import heat
except ImportError as e:
    raise SystemExit(print(f"CANNOT RUN: {e}. Needed: pip install numpy skia-python, and ffmpeg.") or 2)

CANNOT = {"check": "whether a drawing is good, whether a story is clear, what a thing means, and faults inside one drawing. Look at the sheet.",
          "gate": "whether the hand is right, whether the person looks alive, whether it is the same person as on the model sheet. Look at the picture, large."}


def save(im, file):
    file = Path(file)
    file.parent.mkdir(parents=True, exist_ok=True)
    im.save(str(file), sk.kPNG if file.suffix == ".png" else sk.kJPEG, 92)
    return file


def board(cells, wide, cols, ground="26222a", ink="f4efe6"):
    """Pictures side by side, each with a line of text under it."""
    k = [wide / im.width() for im, _ in cells]
    tall = max(im.height() * q for (im, _), q in zip(cells, k))
    line, rows = 26, (len(cells) + cols - 1) // cols
    s = surface(cols * (wide + 8) + 8, rows * (tall + line + 8) + 8)
    c = s.getCanvas()
    c.clear(int(ground, 16) | 0xff000000)
    letters = font(15)
    for i, ((im, text), q) in enumerate(zip(cells, k)):
        x, y = 8 + (i % cols) * (wide + 8), 8 + (i // cols) * (tall + line + 8)
        c.drawImageRect(im, sk.Rect.MakeXYWH(x, y, wide, im.height() * q), sk.SamplingOptions(sk.FilterMode.kLinear, sk.MipmapMode.kLinear))
        while letters.measureText(text) > wide - 8:
            text = text[:-2]
        c.drawString(text, x + 4, y + tall + 18, letters, paint(ink))
    return s.makeImageSnapshot()


def clock(f, fps):
    return f"{int(f / fps // 60)}:{f / fps % 60:04.1f}"


def sheet(F, a):
    small = max(.25, 480 / F.w)
    if a.shot:
        s = F.shot(a.shot[0])
        frames = sorted({round(i * (s.n - 1) / 7) for i in range(8)})
        cells = [(F.picture(s, f, small), f"{s.name}  picture {f}") for f in frames]
    else:
        cells = []
        for s in F.shots:
            turn.next_please()
            says = "  ".join(f"{q['who']}: {q['says']}" for q in s.lines)
            cells.append((F.picture(s, s.n // 2, small), f"{s.name}  {clock(s.start, F.fps)}  {s.n / F.fps:.1f} s  {says or s.row.get('note', '')}"))
            s.forget()
    file = save(board(cells, 480, 4), a.out or F.out / ("sheet.jpg" if not a.shot else f"sheet_{a.shot[0]}.jpg"))
    print(f"OK {len(cells)} pictures: {file}")


def frame(F, a):
    s = F.shot(a.shot)
    if not 0 <= a.frame < s.n:
        raise film.Wrong(f"shot {s.name} has pictures 0 to {s.n - 1}")
    print(f"OK {save(F.picture(s, a.frame, (a.wide or F.w) / F.w), a.out or F.out / f'{s.name}_{a.frame:03d}.png')}")


def the_film(a, out=None):
    """The film, for a command that has let others work before. They have said already whether a storyboard is newer than the table."""
    if str(Path(a.film).resolve()) in press._told:
        film._late.add(str(Path(a.film).resolve()))
    F = film.Film(a.film)
    F.out = Path(out).resolve() if out else F.out
    return F


def printing(a, names=(), wide=None):
    """Prints what is old. -> 0, or the number for the end of this program."""
    got = press.print_shots(a.film, names, wide or a.wide, a.out, a.again, a.hands, a.room, a.memory, a.patience, a.why, a.final)
    n, old = len(got["rows"]), got["left"]
    if a.why:
        for name, q in got["rows"]:
            if name in old:
                print(f"   {name}  {q['n']} pictures: {q['why'] or 'asked for'}")
        print(f"LOOK {len(old)} of {n} shots would be printed in {got['wide']}" if old else f"OK {n} shots, and every strip is right")
        return bool(old), got
    if got["stopped"]:
        print(f"CANNOT RUN any further: {got['stopped']}. {len(got['printed'])} shots printed, {len(old)} left. The same command goes on where it stopped")
        return 2, got
    if got["held"] > 0:
        print(f"   the largest of these programs held {got['held'] / 1e6:.0f} MB")
    if got["failed"]:
        print(f"LOOK {len(got['printed'])} shots printed, and not: {', '.join(got['failed'])}. The reasons stand above")
        return 1, got
    return 0, got


def joining(a, F, wide, looked, first=None, last=None):
    """The strips become the film. looked: what each shot is like, as press.py has seen it. -> its file, and what there is to say about it"""
    moving(F, wide, first, last)
    file = F.join(wide, first, last, a.sound and Path(a.sound).resolve(), a.final, dict(looked))
    q, own = F.joined, f"sound: {a.sound}, as it is" if a.sound else sound.heard()
    notes = q["notes"][:8] + [f"and so on, {len(q['notes'])} in all"] * (len(q["notes"]) > 8)      # a film that is still grey has one for every shot
    lines = [f"{q['seconds']:.1f} s, {q['n']} pictures as in the storyboards, and the sound ends {abs(q['apart']):.2f} s {'after' if q['apart'] > 0 else 'before'} them", own]
    seen = press.cuts(file, q["shots"])                        # nobody opens the film at every cut by himself
    from night import whatsnew
    new = whatsnew.make(F, file, wide) if first is None and last is None else ""
    return file, new + "".join(f"\n   {v}" for v in lines) + "".join(f"\nLOOK {v}" for v in notes) + "".join(f"\nLOOK {n} at {f} [sound] {text}" for n, f, text in (() if a.sound else sound.last.said)) + "\nLOOK " * bool(seen) + "\n   ".join(seen)


def moving(F, wide, first=None, last=None):
    """A film whose style has measured its own movement: every strip has to move like it before it is joined. "--anyway" does not help here: only a story reason in the storyboard does, and it is said every time (limited.py)."""
    import limited
    R = limited.style(F.home)
    if not R:
        return
    names = [s.name for s in F.shots]
    a, z = names.index(str(first)) if first else 0, names.index(str(last)) + 1 if last else len(names)
    strips = [p for n in names[a:z] if (p := F.out / "strips" / f"{n}_{wide}.mp4").exists()]
    q = limited.several(F.home, strips, R)
    for t in limited.meant_in(q):
        print(f"MEANT movement, {t}")
    for t in limited.asked(q):
        print(f"ASKED movement, shot {t}")
    if not q["pass"]:
        raise film.Wrong(f"the movement is not that of {R['name']}, so nothing is joined:\n  " + "\n  ".join(limited.short(q, 8)) + f"\n  All of it, picture by picture: limited.py shots {F.home}")


def clip(F, a):
    press._told.add(str(F.home))
    i, j = sorted(F.shots.index(F.shot(n)) for n in (a.shot, a.last or a.shot))
    names = [s.name for s in F.shots[i:j + 1]]
    if a.out:                                                  # strips and film go there, and nothing is written into the film folder
        F.out = Path(a.out).resolve()
    end, got = printing(a, names, a.wide or 960)
    if end or a.why:
        return end
    whole = len(names) == len(F.shots)
    file, said = joining(a, F, got["wide"], [(k, {**q, "why": None}) for k, q in got["rows"]], None if whole else names[0], None if whole else names[-1])
    print(f"OK {len(got['printed'])} of {len(names)} shots printed: {file}{said}")


def print_(a):
    names, done = [n for n in a.shot + a.shots if n != "all"], []
    if not names and not a.why:
        allowed(a)
    if a.sound and not names:                                  # now, and not after hours of printing
        table = json.loads((Path(a.film) / "film.json").read_text(encoding="utf-8"))
        film.fits(a.sound, sum(int(q["frames"]) for q in table["shots"]), table.get("fps", 24))
    for _ in range(press.TIMES):                               # a long print: what was saved in the meantime is old again when it ends
        end, got = printing(a, names)
        done += got["printed"]
        if end or a.why:
            return end
        a.again = False
        if names or not got["printed"]:
            break
    n = len(got["rows"])
    if names:
        print(f"OK {len(done)} of {n} shots printed. The film: night.py join {a.film}")
        return 0
    F = the_film(a, a.out)
    file, said = joining(a, F, got["wide"], press.through(a.film, "look", (), got["wide"], a.out)[1] if got["printed"] else got["rows"])
    file = as_what(a, file, got["wide"])
    print(f"OK {len(set(done))} of {n} shots printed: {file}{said}")
    if done:
        found = questions(a, done)[1]
        print(f"   the checks have {len(found)} questions about what is new: night.py check {a.film} {' '.join(dict.fromkeys(done))}" if found else "   the checks have no question about what is new")
    print(f"   the sound, measured: night.py hear {a.film}")
    for_the_client(a, file)
    return 0


def join(a):
    wide, looked = press.through(a.film, "look", (), a.wide, a.out)
    allowed(a, [k for k, q in looked if q["why"] and q["why"] != press.NEVER])
    file, said = joining(a, the_film(a, a.out), wide, looked)
    file = as_what(a, file, wide)
    print(f"OK {file}{said}")
    for_the_client(a, file)


def for_the_client(a, file):
    """The film is whole: so the page on which the client watches it and says what is wrong is made as well (screening.py), in a program of its own, and only what has changed. Nobody has to remember it. The film is there and right, whatever happens here."""
    if not (Path(a.film) / "about.json").exists():             # a table without a film around it
        return
    from night import whatsnew
    r = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve().parents[1] / "screening.py"), "film", str(a.film), str(file), f"new={','.join(whatsnew.last)}"], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    said = [q for q in r.stdout.splitlines() if q.strip() and not q.startswith("  film-")]
    if r.returncode not in (0, 1) or not said:
        return print(f"LOOK the page for the client could not be made: {(said or r.stderr.strip().splitlines() or ['no answer'])[-1][:300]}")
    print("   the page for the client: " + "\n   ".join(said))


def as_what(a, file, wide):
    """A film in full size of which somebody has still not looked at every piece is called a preview, so that nobody hands it over as finished. The gates that look at the print wait for the real one."""
    file = Path(file)
    if not getattr(a, "unseen", ""):
        file.with_name(f"preview_{file.name}").unlink(missing_ok=True)
        return file
    if wide < 1920:
        return file
    new = file.with_name(f"preview_{file.name}")
    file.replace(new)
    print("LOOK this is only a preview, as said above: it gets its real name when everything has been looked at")
    return new


def allowed(a, old=()):
    """Before the whole film is printed or joined: is the table made from the storyboards as they are, has the line no fault, is every strip of now (old: those that are not)? "anyway" goes on and is written into the report of the line."""
    import board
    home, why = Path(a.film).resolve(), []
    try:
        why += [f"film.json is older than the storyboard {k} ({v}): board.py film {a.film}" for k, v in list(board.outdated(home).items())[:3]]
    except board.Wrong as e:
        why.append(f"a storyboard cannot be read: {e}")
    import line
    d, there = home / "out" / "line", (home / "about.json").exists()
    q = line.glance(home) if there else dict(first=0, faults=[], shots=[])
    if not there:                                              # a table without a film around it: it may be printed, and no gate has seen it
        a.unseen = f'this film has no about.json, so no gate has ever looked at it: start.py film {a.film} "Title"'
        print(f"   {a.unseen}")
    if q["first"]:                                             # it may be watched, but it is not the film yet
        never = not (d / "rounds.csv").exists() and not (d / "gates").exists()
        a.unseen = f"the studio line was never run on this film: line.py round {a.film}" if never else f"{q['first']} pieces have changed since somebody looked at them ({', '.join(q['shots'][:8])}{' ...' if len(q['shots']) > 8 else ''}): {q['do']}"
        print(f"   {a.unseen}")
    elif q.get("hints") and (d / "rounds.csv").exists():
        a.unseen = f"{len(q['hints'])} hints wait for a yes, no or small: line.py hints {a.film}"
        print(f"   {a.unseen}")
    if (d / "rounds.csv").exists() or (d / "gates").exists():
        stands = [f"{x['gate']} {x['key']}" for x in q["faults"] if not x["answered with"]]
        if said := [x["key"] for x in q["faults"] if x["answered with"]]:      # a print is how the client sees what has been repaired so far, so their open notes hold up only the end
            print(f"   what the client wrote still waits: shot {', '.join(said[:8])}{' ...' if len(said) > 8 else ''}")
        if stands:
            why.append(f"{len(stands)} gate{'s stand' if len(stands) > 1 else ' stands'} on FAULT ({', '.join(stands[:4])}{' ...' if len(stands) > 4 else ''}): line.py {a.film}")
    if old:
        why.append(f"the strips of {', '.join(old[:8])}{' ...' if len(old) > 8 else ''} are out of date: night.py print {a.film}")
    if not why:
        return
    if not a.anyway:
        raise film.Wrong("; ".join(why) + ". Repair it, or --anyway \"why, in at least four words\"")
    if len(a.anyway.split()) < 4:
        raise film.Wrong("--anyway wants a reason of at least four words. It is written into the report")
    d.mkdir(parents=True, exist_ok=True)
    with open(d / "anyway.txt", "a", encoding="utf-8") as h:
        h.write(f"{time.strftime('%Y-%m-%d %H:%M')} {a.command}, because {a.anyway}. Then stood: {'; '.join(why)}\n")
    print(f"LOOK {a.command} goes on, because {a.anyway}. {'; '.join(why)}")


def questions(a, names):
    """-> the film, what the checks ask, what is meant so, and a small picture for each kind of question in each shot. Never the whole film in one program."""
    rows = press.through(a.film, "check", names)[1]
    F = the_film(a)
    found, meant = checks.sort(F, [checks.Finding(*q) for _, (v, _) in rows for q in v], set(names))
    return F, found, meant, {(name, kind): v for name, (_, seen) in rows for kind, v in seen.items()}


def check(a):
    F, found, meant, seen = questions(a, a.shot)
    top, rest = checks.sorted_out(found)
    for q in top:
        print(f"LOOK {q}")
    for kind, v in rest.items():
        print(f"LOOK {len(v)} times [{kind}] {checks.KINDS[kind]}: " + ", ".join(f"{q.shot} at {q.frame}" for q in v[:12]) + (" ..." if len(v) > 12 else "") + f". The first: {v[0].text}")
    cells = [(sk.Image.MakeFromEncoded(sk.Data.MakeWithCopy(seen[q.shot, q.kind])), f"{q.shot} at {q.frame}  [{q.kind}] {q.text}") for q in (top + [v[0] for v in rest.values()])[:16] if (q.shot, q.kind) in seen]
    if cells:
        print(f"All of them in one look: {save(board(cells, 480, 4), a.out or F.out / 'questions.jpg')}")
    for q in meant:
        print(f"   meant so, {checks.answer(F.shot(q.shot).row['meant'], q)}: {q}")
    if not found:
        print(f"OK {len(a.shot or F.shots)} shots, {F.n / F.fps:.1f} seconds: no question")
    print(f"This cannot tell: {CANNOT['check']}")
    return 1 if found else 0


def life(F, s, small=None):
    """One shot: which pictures bring something new, where nothing moves. Nobody is named because they rest. Small pictures, and what one cannot see does not count. The same words as in filmstats.py: nothing moves = nothing new in the last
    four pictures. The camera is no life."""
    import numpy as np
    small = small or 480 / F.w
    s.arrange(small)
    new, old, last = [], None, None
    for f in range(s.n):
        k, u = tuple(q.key(f) for q in s.merged), s.camera.u(f) if s.camera.moves else 0
        if old and k == old[0]:
            new.append(False)
        elif old and u != old[1]:                              # the camera goes: two pictures cannot be compared, so the drawings count as they are listed
            new.append(True)
            last = None
        else:
            im = np.asarray(s.picture(f, small).toarray())[..., :3].astype(np.int16)
            new.append(last is None or int((np.abs(im - last).max(-1) > 40).sum()) >= 40)      # so the numbers lie beside those of filmstats.py for the same film
            last = im if new[-1] else last
        old = k, u
    still = [not any(new[max(0, f - 3):f + 1]) for f in range(s.n)]
    run, longest, at = 0, 0, 0
    for f, q in enumerate(still + [False]):
        run = run + 1 if q else 0
        if run > longest:
            longest, at = run, f - run + 1
    acts = [_acts(s, f) for f in range(s.n)]
    s.forget()
    return dict(shot=s, new=new, still=still, longest=longest + 3 if longest else 0, at=max(0, at - 3), acts=acts)


def dull(F, r):
    """What is wrong with the life of one shot, in words. Limits: scripts/heat.py."""
    s, warm = r["shot"], heat.near(F.home, r["shot"].row.get("heat"))
    out = []
    if r["longest"] > warm["stop"] * F.fps:
        out.append(f"nothing moves for {r['longest'] / F.fps:.1f} s from picture {r['at']}, at most {warm['stop']:g} s in a scene of this heat")
    if sum(r["still"]) > (warm["film"] + .25) * s.n:
        out.append(f"nothing moves for {100 * sum(r['still']) / s.n:.0f} % of the shot, at most {100 * (warm['film'] + .25):.0f} %")
    return out


def _acts(s, f):
    """What is acted on this picture, by whom: the drawing of a take, a changed face, a thing, the camera. What lives by itself (breath, blinking, wind) is not in it: it is new all the time and proves no event."""
    out = {}
    for p in s.persons:
        if p.there(f):
            out.setdefault(p.who, []).append([p.row.get("take", p.row.get("drawing")), p.number(f) if isinstance(p, film.Taken) else 0, sum(c[0] <= f for c in p.row.get("changes", ()))])
    for q in s.items:
        if isinstance(q, film.Thing):
            k = q.key(f) or ()
            out.setdefault("", []).append(str(k[3:4] if q.holder and not q.path else k[:4]))      # in a hand it goes where the hand goes, and that is counted already
    out.setdefault("", []).append(round(s.camera.u(f), 3) if s.camera.moves else 0)
    return out


NEAR = (8, 20)                                                 # pictures before and after the planned one. A small event lasts 14 (board.py), a windup up to 8


def _visible(s, a):
    """Has the picture itself changed, though nobody and no thing moved? A beam of light, a wave, a lamp that belongs to the place: a small picture before the event and one after it."""
    import numpy as np
    A, B = (np.asarray(s.picture(max(0, min(s.n - 1, f)), 320 / s.film.w).toarray(), int)[:, :, :3] for f in (a - 4, a + NEAR[1]))
    return float((np.abs(A - B).max(2) > 25).mean()) > .003


def kept(s, told, r):
    """Events that the storyboard promises in "alive" and nobody acts: [(picture of the shot, words, why)]. A line, a sound or an effect at that time is an event too. told: material.shot()."""
    out, first = [], 0                                         # material.py counts events in the pictures of the shot
    people = {p.who for p in s.persons}
    for e in told["alive"]:
        a = int(e[0]) - first
        window = r["acts"][max(0, a - NEAR[0]):a + NEAR[1] + 1]
        near = lambda q: a - NEAR[0] <= q.get("at", 0) <= a + NEAR[1]
        words = str(e[1]).lower()
        named = {w for w in people if w.lower() in words.replace(",", " ").split()}
        if not window or s.row.get("effects") or any(near(q) for k in ("says", "sounds", "music") for q in s.row.get(k, ())) or any(q["at"] <= a <= q["at"] + q["for"] for q in told["says"]):
            continue
        moved = {w for x, y in zip(window, window[1:]) for w in {*x, *y} if x.get(w) != y.get(w)}
        if not (moved & named if named else moved) and not (not named and _visible(s, a)):
            out.append((a, e[1], f"from picture {max(0, a - NEAR[0])} to {min(s.n - 1, a + NEAR[1])} there is no new drawing of {' or '.join(sorted(named)) or 'anybody'}, no line and no sound"))
    return out


def alive(F, a):
    """New drawings a second and the time in which nothing moves, before the film is printed."""
    rows = [life(F, s) for s in ([F.shot(n) for n in a.shot] or F.shots)]
    print("shot   seconds   new a second   nothing moves   longest stop")
    said = 0
    for r in rows:
        s, longest = r["shot"], r["longest"]
        bad = bool(dull(F, r))
        said += bad
        print(f"{s.name:6} {s.n / F.fps:7.1f} {sum(r['new']) / s.n * F.fps:14.1f} {100 * sum(r['still']) / s.n:13.0f} %" + (f" {longest / F.fps:10.1f} s, from picture {r['at']}" if longest else " " * 13) + ("   LOOK" if bad else ""))
    for r in rows:
        for text in dull(F, r):
            print(f"LOOK shot {r['shot'].name}: {text}, or \"heat\": \"quiet\" if the scene is meant so")
    n = sum(r["shot"].n for r in rows)
    low, high = (sum(heat.near(F.home, r["shot"].row.get("heat"))[k] * r["shot"].n for r in rows) / n * m for k, m in (("drawings", 1), ("film", 100)))      # every shot counts by its length and its heat
    a_, b_ = sum(sum(r["new"]) for r in rows) / n * F.fps, 100 * sum(sum(r["still"]) for r in rows) / n
    import limited
    low *= limited.style(F.home) is None                       # limited animation: few drawings are the style
    low_life = not a.shot and (a_ < low or b_ > high)
    print(f"{'LOOK' if said or low_life else 'OK'} all together {a_:.1f} new drawings a second and nothing moves for {b_:.0f} % of the time. Professional films: 16 to 20, and 4 to 14 %. By the heat of the scenes aim at {low:.0f} or more, and {high:.0f} % or less.")
    if said or low_life:
        print("     Is something missing, or is it calm on purpose? Nobody has to move because time passes. What helps, if something is missing: a small movement with a cause (somebody shifts the weight, looks up, breathes out: chart.py new bend), something of the place that lives (wind, rain, light, somebody far away), a listener who answers with the body. Not faster cuts, and no fidgeting.")
    return 1 if said or low_life else 0


def moves(F, a):
    """Every take in the printed film goes through movement.py: the storyboard knows where, when and how large."""
    import movement
    from night import takes
    movie = Path(a.movie) if a.movie else max(F.out.glob("*.mp4"), key=lambda p: p.stat().st_mtime, default=None)
    if movie is None or not movie.exists():
        raise film.Wrong("there is no printed film. First: night.py print")
    v = movement.cv2.VideoCapture(str(movie))
    n, k = int(v.get(movement.cv2.CAP_PROP_FRAME_COUNT)), v.get(movement.cv2.CAP_PROP_FRAME_WIDTH) / F.w
    v.release()
    if abs(n - F.n) > 2:
        raise film.Wrong(f"{movie.name} has {n} pictures, film.json has {F.n}: this is another film, or an old print")
    look, seen, small = [], 0, 0
    for s in F.shots:
        s.layout(1.)
        for p in [q for q in s.persons if isinstance(q, film.Taken) and len(q.told["rows"]) > 5]:
            a_, z = max(0, p.start), min(s.n - 1, p.start + int(p.whole["length"]))
            if z - a_ < 12:
                continue
            b = [p.matrix(d).mapRect(d.box) for f in range(a_, z + 1, 4) for d in [p.drawing({"_d": p.number(f)})[0]]]
            box = [max(0, min(q.left() for q in b)) * k, max(0, min(q.top() for q in b)) * k, min(F.w, max(q.right() for q in b)) * k, min(F.h, max(q.bottom() for q in b)) * k]
            if p.size * k < 24 or box[2] - box[0] < 30 or box[3] - box[1] < 30:
                small += 1
                continue
            m = movement.Movement(str(movie), s.start + a_, s.start + z, p.size * k, box)
            r = movement.measure(m)
            if not r.get("still") and sum(r["amount"]) < 1:   # a turned head, a hand: too little for these numbers
                small += 1
                continue
            seen += 1
            said = ["nothing moves: every picture is the same drawing"] if r.get("still") else movement.verdict(r, s.row.get("heat"))[1]
            if said:
                strip = F.out / "moves" / f"{s.name}-{p.who}.jpg"
                strip.parent.mkdir(parents=True, exist_ok=True)
                if not r.get("still"):
                    movement.strip(m, r, str(strip))
                look.append((s.name, p.who, p.row["take"], s.start + a_, said, strip))
        s.forget()
    for name, who, take, at, said, strip in look:
        print(f"LOOK shot {name}, {who} ({take}, from film picture {at}): " + "; ".join(said) + f". The drawings side by side: {strip}")
    print(f"{'LOOK' if look else 'OK'} {seen} movements measured, {len(look)} to look at" + (f", {small} too small to measure" if small else "") + ". One in four professional movements is named here too: the strip decides, not the number.")
    return 1 if look else 0


def faces(F, a, test=False):
    own = {}
    for q in a.state:                                          # hands=up  flour=true
        k, _, v = q.partition("=")
        own[k] = {"true": True, "": True, "false": False}.get(v, v)
    t = gate.Trial(F.home, a.name, state=own)
    marked = t.picture({}, 2.2, 2.2)
    s = surface(marked.width(), marked.height())
    c = s.getCanvas()
    c.drawImage(marked, 0, 0)
    f, red = t.face, paint("d02020")
    at = lambda p: ((float(p[0]) - t.d.middle[0]) * t.k + marked.width() / 2, (float(p[1]) - t.d.middle[1]) * t.k + marked.height() * .54)
    points = [f.crown, f.chin, f.nose] + [e.world([q], [0])[0] for e in f.eyes for q in (0, 1)] + [b.world([q], [b.line(q)])[0] for b in f.brows for q in (.03, .97)] + ([f.mouth.world([q], [f.mouth.line(q)])[0] for q in (0, f.centre, 1)] if f.mouth else [])
    for p in points:
        c.drawCircle(*at(p), 4, red)
    cells = [(s.makeImageSnapshot(), "as drawn. Red: what the tool has found")] + [(t.picture(w, 1.7, 1.7), n) for n, w in gate.TRIES[1:]]
    file = save(board(cells, 330, 6), a.out or F.out / "gate" / ("_".join([a.name] + [q.replace("=", "-") for q in a.state]) + ".jpg"))
    if not test:
        print(f"OK {file}")
        return 0
    bad = gate.faults(t)
    for q in bad:
        print(f"LOOK {a.name}: {q}")
    print(f"{'LOOK' if bad else 'OK'} {file}\n   Now look at it, large. Then: night.py yes {a.film} {a.name}     or: night.py no {a.film} {a.name} \"why\"")
    print(f"This cannot tell: {CANNOT['gate']}")
    return 1 if bad else 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, usage="night.py COMMAND FILM ...")
    sub = p.add_subparsers(dest="command", required=True, metavar="COMMAND")
    for name in "sheet frame clip print join check alive hear moves faces gate yes no".split():
        q = sub.add_parser(name)
        q.add_argument("film")
        if name in ("sheet", "print", "check", "alive"):
            q.add_argument("shot", nargs="*")
        elif name == "moves":
            q.add_argument("movie", nargs="?")
        elif name == "frame":
            q.add_argument("shot")
            q.add_argument("frame", type=int)
        elif name == "clip":
            q.add_argument("shot")
            q.add_argument("last", nargs="?")
        elif name in ("faces", "gate", "yes", "no"):
            q.add_argument("name")
        if name in ("faces", "gate"):
            q.add_argument("state", nargs="*")
        if name in ("no", "yes"):
            q.add_argument("why", nargs="?" if name == "yes" else None, default="")
        if name in ("print", "clip"):
            q.add_argument("--hands", type=int, default=1)
            q.add_argument("--why", action="store_true")
            for flag, usual in (("--room", press.ROOM), ("--memory", press.MEMORY), ("--patience", press.PATIENCE)):
                q.add_argument(flag, type=float, default=usual)
        if name in ("print", "clip", "join"):
            q.add_argument("--sound")
            q.add_argument("--final", action="store_true")
        if name == "print":
            q.add_argument("--shots", nargs="+", default=[])
        for flag, how in (("--wide", dict(type=int)), ("--out", {}), ("--again", dict(action="store_true")), ("--anyway", {})):
            q.add_argument(flag, **how)
    a = p.parse_args()
    try:
        if a.command in ("print", "join", "check"):            # they do not hold the film while others paint
            return dict(print=print_, join=join, check=check)[a.command](a) or 0
        F = film.Film(a.film) if a.command not in ("faces", "gate", "yes", "no") else _Folder(a.film)
        if a.command in ("yes", "no"):
            bad = gate.faults(gate.Trial(F.home, a.name)) if a.command == "yes" else []
            if bad and len(a.why.split()) < 4:
                print("\n".join(f"LOOK {a.name}: {q}" for q in bad) + f"\nLOOK no yes was written: {len(bad)} measured faults. Repair them, or say in at least four words why the drawing is right: night.py yes {a.film} {a.name} \"why\"")
                return 1
            gate.answer(F.home, a.name, a.command == "yes", getattr(a, "why", ""))
            print(f"OK {a.name}: {a.command}")
        else:
            return dict(sheet=sheet, frame=frame, clip=clip, alive=alive, hear=lambda F, a: hearing.hear(F), moves=moves, faces=faces, gate=lambda F, a: faces(F, a, True))[a.command](F, a) or 0
    except ValueError as e:                                    # said in plain words by the machine
        print(f"CANNOT RUN: {e}")
        return 2
    except Exception as e:                                     # a fault in the code of a drawing, or of the machine: the way to it is needed
        traceback.print_exc()
        print(f"CANNOT RUN: {type(e).__name__}: {e}. The last lines above say in which file")
        return 2
    return 0


class _Folder:
    """A film folder without its table: a drawing can be tried before there is a film."""

    def __init__(self, home):
        self.home = Path(home).resolve()
        self.out = self.home / "out"


if __name__ == "__main__":
    sys.exit(main())
