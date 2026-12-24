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
  a drawing  night.py faces FILM NAME              what the tool found in the drawing, and 21 faces of it
             night.py gate  FILM NAME [hands=up]   the same and the measured faults, also in another state. Then look, and answer:
             night.py yes   FILM NAME              or:  night.py no FILM NAME "the thumb is on the wrong side"
  printing   night.py print FILM [03 ...]          every shot that has changed, then the film. With numbers: only these shots
             night.py join  FILM                   the strips and the sound once more, for example after a new recording

  --wide 960     width of the picture. Usual: 1920 for frame and print (960 for print if the mode of the film is sketch), 960 for clip
  --out FILE     where a sheet or a frame goes. Usual: FILM/out. With clip: the folder for the clip
  --again        print also what has not changed

The first word of an answer: OK (ends with 0), LOOK (somebody has to look, ends with 1), CANNOT RUN (ends with 2)."""
if __name__ == "__main__":                                     # the Python that has the packages
    import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import right_python; sys.path.pop(0); right_python.go()
import argparse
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

    from night import checks, film, gate, sound
    from night.drawing import font, surface
    from night.effects import paint
    import heat, mode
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


_lost = set()                                                  # shots of which it was said already that their clip is not there


def picture(F, s, f, out):
    """One picture of a shot, with the clip on its screen if it has one: the strip gets it only when it is printed, and until then one would see an empty television."""
    if not s.row.get("clip"):
        return s.picture(f, out)
    import numpy as np
    try:
        rgb = film.screens(F.home).into(F, s, wide=round(F.w * out), single=f, **s.row["clip"])
    except SystemExit as e:                                    # somebody still makes it. What is missing never stops a sheet
        if s.name not in _lost:
            _lost.add(s.name)
            print(f"LOOK shot {s.name}: {e}. You see the painted screen", file=sys.stderr)
        return s.picture(f, out)
    return sk.Image.fromarray(np.dstack([rgb, np.full(rgb.shape[:2], 255, "u1")]), colorType=sk.ColorType.kRGBA_8888_ColorType)


def sheet(F, a):
    small = max(.25, 480 / F.w)
    if a.shot:
        s = F.shot(a.shot[0])
        frames = sorted({round(i * (s.n - 1) / 7) for i in range(8)})
        cells = [(picture(F, s, f, small), f"{s.name}  picture {f}") for f in frames]
    else:
        cells = []
        for s in F.shots:
            turn.next_please()
            says = "  ".join(f"{q['who']}: {q['says']}" for q in s.lines)
            cells.append((picture(F, s, s.n // 2, small), f"{s.name}  {clock(s.start, F.fps)}  {s.n / F.fps:.1f} s  {says or s.row.get('note', '')}"))
            s.forget()
    file = save(board(cells, 480, 4), a.out or F.out / ("sheet.jpg" if not a.shot else f"sheet_{a.shot[0]}.jpg"))
    print(f"OK {len(cells)} pictures: {file}")


def frame(F, a):
    s = F.shot(a.shot)
    if not 0 <= a.frame < s.n:
        raise film.Wrong(f"shot {s.name} has pictures 0 to {s.n - 1}")
    print(f"OK {save(picture(F, s, a.frame, (a.wide or F.w) / F.w), a.out or F.out / f'{s.name}_{a.frame:03d}.png')}")


def usual_width(F):
    """The width of the frame, or less if the mode of the film says so (about.json, "mode": "sketch")."""
    try:
        return mode.wide(F.home, F.w)
    except mode.Wrong as e:
        raise film.Wrong(e) from None


def printing(F, a, shots, wide, join):
    t, done = time.time(), 0
    for i, s in enumerate(shots):
        turn.next_please()
        fresh = F.print_shot(s, wide, a.again)
        done += fresh
        print(f"   {s.name}  {s.n} pictures  {'printed' if fresh else 'has not changed'}  {time.time() - t:.0f} s", flush=True)
    turn.next_please()
    if join:
        first, last = (shots[0].name, shots[-1].name) if len(shots) < len(F.shots) else (None, None)
        print(f"OK {done} of {len(shots)} shots printed: {F.join(wide, first, last)}\n   {sound.heard()}")
        for name, f, text in sound.last.said:
            print(f"LOOK {name} at {f} [sound] {text}")
    else:
        print(f"OK {done} of {len(shots)} shots printed. The film: night.py join {a.film}")


def clip(F, a):
    if a.out:                                                  # strips and film go there, and nothing is written into the film folder
        F.out = Path(a.out).resolve()
    i, j = (F.shots.index(F.shot(n)) for n in (a.shot, a.last or a.shot))
    printing(F, a, F.shots[min(i, j):max(i, j) + 1], a.wide or 960, True)


def print_(F, a):
    printing(F, a, [F.shot(n) for n in a.shot] or F.shots, a.wide or usual_width(F), not a.shot)
    if not a.shot:
        found, _ = checks.check(F)
        print(f"   the checks have {len(found)} questions: night.py check {a.film}" if found else "   the checks have no question")


def check(F, a):
    found, meant = checks.check(F, set(a.shot) or None)
    top, rest = checks.sorted_out(found)
    for q in top:
        print(f"LOOK {q}")
    for kind, v in rest.items():
        print(f"LOOK {len(v)} times [{kind}] {checks.KINDS[kind]}: " + ", ".join(f"{q.shot} at {q.frame}" for q in v[:12]) + (" ..." if len(v) > 12 else "") + f". The first: {v[0].text}")
    if found:
        cells = [(picture(F, F.shot(q.shot), min(q.frame, F.shot(q.shot).n - 1), max(.25, 480 / F.w)), f"{q.shot} at {q.frame}  [{q.kind}] {q.text}") for q in (top + [v[0] for v in rest.values()])[:16]]
        print(f"All of them in one look: {save(board(cells, 480, 4), a.out or F.out / 'questions.jpg')}")
    for q in meant:
        print(f"   meant so, {F.shot(q.shot).row['meant'][q.kind]}: {q}")
    if not found:
        print(f"OK {len(a.shot or F.shots)} shots, {F.n / F.fps:.1f} seconds: no question")
    print(f"This cannot tell: {CANNOT['check']}")
    return 1 if found else 0


OWN = 8                                                        # new drawings a second of one person, at least. Our figures that were called cut-outs had 1 to 6, the same people alive 11 to 20


def standing(s, small, seconds=2.):
    """Who is seen for longer than two seconds and hardly has a drawing of their own: [(name, seconds, new drawings a second)]. Only the person is painted, so rain or a neighbour does not count."""
    import numpy as np
    out = []
    for who in dict.fromkeys(p.who for p in s.persons):
        mine = [p for p in s.persons if p.who == who]
        if any("wanted" in p.row for p in mine):               # not drawn yet: a grey figure stands there
            continue
        items = [q for q in s.items if q in mine or isinstance(q, film.Front) and q.person in mine]
        seen, new, old, last = 0, 0, None, None
        for f in range(s.n):
            here = [p for p in mine if p.there(f)]
            if not here or not items:
                continue
            x, y, k = checks.head_of(s, here[0], f)
            if checks.inside(x, y, k, s.film.w, s.film.h) < .5 or k < .08 * s.film.h:      # far away or outside: nobody asks
                continue
            seen += 1
            key = tuple(q.key(f) for q in items)
            if key == old:
                continue
            old = key
            u, s.camera.u = s.camera.u, lambda _: 0.           # the camera is no life
            try:
                im = np.asarray(s.picture(f, small, items).toarray()).astype(np.int16)
            finally:
                s.camera.u = u
            if last is None or int((np.abs(im - last).max(-1) > 40).sum()) >= 40 * min(1., (k / s.film.h / .25) ** 2):
                new, last = new + (last is not None), im
        if seen > seconds * s.film.fps and new / seen * s.film.fps < OWN:
            out.append((who, seen / s.film.fps, new / seen * s.film.fps))
    return out


def alive(F, a):
    """New drawings a second and the time in which nothing moves, before the film is printed: small pictures, and what one cannot see does not count. The same words as in filmstats.py: nothing moves = nothing new in the last four pictures. The camera is no life."""
    import numpy as np
    rows, dead, small = [], [], 480 / F.w
    for s in [F.shot(n) for n in a.shot] or F.shots:
        s.arrange(small)
        new, old, last = [], None, None
        for f in range(s.n):
            k, u = tuple(q.key(f) for q in s.merged), s.camera.u(f) if s.camera.moves else 0
            if old and k == old[0]:
                new.append(False)
            elif old and u != old[1]:                          # the camera goes: two pictures cannot be compared, so the drawings count as they are listed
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
        rows.append((s, sum(new), sum(still), longest + 3 if longest else 0, max(0, at - 3)))
        dead += [(s, *q) for q in standing(s, small)] if s.row.get("heat") != "quiet" else []
        s.forget()
    print("shot   seconds   new a second   nothing moves   longest stop")
    said = 0
    for s, new, still, longest, at in rows:
        warm = heat.of(s.row.get("heat"))
        bad = longest > warm["stop"] * F.fps or still > (warm["film"] + .25) * s.n
        said += bad
        print(f"{s.name:6} {s.n / F.fps:7.1f} {new / s.n * F.fps:14.1f} {100 * still / s.n:13.0f} %" + (f" {longest / F.fps:10.1f} s, from picture {at}" if longest else " " * 13) + ("   LOOK" if bad else ""))
    for s, who, seconds, own in dead:
        print(f"LOOK shot {s.name}: {who} is seen for {seconds:.1f} s and has {own:.1f} new drawings a second, less than {OWN}: a cut-out. \"lives\": true in the row of the person helps (night/alive.py), or \"heat\": \"quiet\" if the scene is meant so")
    said += len(dead)
    n = sum(r[0].n for r in rows)
    low, high = (sum(heat.of(r[0].row.get("heat"))[k] * r[0].n for r in rows) / n * m for k, m in (("drawings", 1), ("film", 100)))      # every shot counts by its length and its heat
    a_, b_ = sum(r[1] for r in rows) / n * F.fps, 100 * sum(r[2] for r in rows) / n
    low_life = not a.shot and (a_ < low or b_ > high)
    print(f"{'LOOK' if said or low_life else 'OK'} all together {a_:.1f} new drawings a second and nothing moves for {b_:.0f} % of the time. Professional films: 16 to 20, and 4 to 14 %. By the heat of the scenes aim at {low:.0f} or more, and {high:.0f} % or less.")
    if said or low_life:
        print("     What helps, in this order: \"lives\": true for everybody who talks or listens, a small movement with a cause (somebody shifts the weight, looks up, breathes out: chart.py new bend), something of the place that lives (wind, rain, light, somebody far away), a listener who answers with the body. Not faster cuts, and no fidgeting.")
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
    for name in "sheet frame clip print join check alive moves faces gate yes no".split():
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
        if name == "no":
            q.add_argument("why")
        for flag, how in (("--wide", dict(type=int)), ("--out", {}), ("--again", dict(action="store_true"))):
            q.add_argument(flag, **how)
    a = p.parse_args()
    try:
        F = film.Film(a.film) if a.command not in ("faces", "gate", "yes", "no") else _Folder(a.film)
        if a.command in ("yes", "no"):
            gate.answer(F.home, a.name, a.command == "yes", getattr(a, "why", ""))
            print(f"OK {a.name}: {a.command}")
        elif a.command == "join":
            print(f"OK {F.join(a.wide or usual_width(F))}")
        else:
            return dict(sheet=sheet, frame=frame, clip=clip, print=print_, check=check, alive=alive, moves=moves, faces=faces, gate=lambda F, a: faces(F, a, True))[a.command](F, a) or 0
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
