#!/usr/bin/env python3
"""reading: everything two readers need to judge a hand-in, made from any video clip.

  reading.py CLIP.mp4 [more clips] --out FOLDER [--shots LIST.csv] [--first N] [--story FILE]

For each shot (a shot of more than 5 seconds is divided into parts of about 4) FOLDER gets, 1380 wide and under 400 KB:
  NAME-nine.jpg                       nine drawings: four spread evenly, five where most moves
  NAME-one.jpg  -one-a.jpg  -one-b.jpg   the drawing in the middle of the longest hold: whole, its left and its right half enlarged
  NAME-steps.jpg                      the three largest steps from one drawing to the very next, as pairs: before | after
and two pages to hand out: task-strip.txt (reader 1: nine and steps) and task-large.txt (reader 2: one, one-a, one-b).
Give them to two readers of DIFFERENT make. Their answers go to FOLDER/answers.

CLIP     a movie, or a folder of numbered pictures. CLIP=2204 says that its first picture is frame 2204 of the film.
--first  the same for a single clip. All frame numbers, also those in LIST.csv, are then frames of the film.
--shots  a csv with the columns first,stop (stop = the frame after the last one), also one of the whole film. Without it the cuts are looked for.
--story  a text file. A line "NAME: ..." goes to the pictures of the clip NAME, "NAME-02: ..." to its second shot, everything else to the top of both pages.
         Describe people by what one SEES ("bald, big round glasses, cream shirt"), not only by name.

More than two readers, of several makers, within a budget: reading.py critics (critics.py; page: references/critics.md).

Ends with 0 = done, 1 = done, but look at what it says, 2 = it could not run.
"""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go(must=False)
import argparse
import re
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
import filmcheck as fc                                         # reads movies and folders, finds cuts; says so if numpy, opencv or ffmpeg are missing

cv2, np = fc.cv2, fc.np
WIDE, HEAVY, BAR = 1380, 400_000, 22                           # width of every picture; most bytes; height of the line with the number
PART, LONGEST = 4., 5.                                         # seconds: a longer shot than LONGEST is divided into parts of about PART
PAPER, INK = (20, 16, 20), (225, 225, 225)
AT = {}                                                        # {scene: where it lies in which file}; build fills it
TEXTS = Path(__file__).resolve().parent.parent / "assets" / "templates"
# the ways to look at a scene, and the files each of them needs, in the order in which they are read
ENDS = {"strip": ("steps.jpg", "nine.jpg"), "large": ("one.jpg", "one-a.jpg", "one-b.jpg"), "clip": ("clip.mp4",),
        "cuts": tuple(f"cuts{k}.jpg" for k in ("", "-2", "-3", "-4", "-5", "-6", "-7", "-8")), "extremes": ("first.jpg", "far1.jpg", "far2.jpg", "last.jpg")}


# ------------------------------------------------------------------ measuring
def soft(im):
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    return cv2.GaussianBlur(cv2.resize(g, (480, 270), interpolation=cv2.INTER_AREA), (5, 5), 0).astype(np.float32)


def lines(g):
    """The drawing without its light: how each point stands out from what is round it."""
    g = g - cv2.GaussianBlur(g, (0, 0), 6)
    return g / (cv2.GaussianBlur(g * g, (0, 0), 12) ** .5 + 4)


def step(p, q):
    """How much of the picture is different, 0 to 1, after light and camera have been taken out. p, q: two soft pictures."""
    share = lambda a, b: float((np.abs(b - a - np.median(b - a)) > 12).mean())
    s = share(p, q)
    if s < .02:
        return s
    small = [cv2.resize(x, (240, 135), interpolation=cv2.INTER_AREA) for x in (p, q)]
    (x, y), _ = cv2.phaseCorrelate(*small, cv2.createHanningWindow((240, 135), cv2.CV_32F))
    if .2 < abs(x) + abs(y) < 60:                              # does one shift of everything explain most of it? Then it was the camera
        moved = cv2.warpAffine(p, np.float32([[1, 0, 2 * x], [0, 1, 2 * y]]), (480, 270), borderMode=cv2.BORDER_REPLICATE)
        m = int(2 * max(abs(x), abs(y))) + 4
        if 2 * m < 200:
            t = share(moved[m:-m, m:-m], q[m:-m, m:-m])
            s = t if t < .5 * s else s
    # a lamp or a flash changes much and leaves the lines where they were
    other = (np.abs(lines(p) - lines(q)) > .8).astype(np.uint8)
    return min(s, float(cv2.dilate(other, np.ones((9, 9), np.uint8)).mean()))


def measure(src):
    """For every picture: small copies for the cuts, change for the nine, change for the holds, size of the step from the one before."""
    T, D, C, J, a, p = [], [], [], [], None, None
    for _, im in src.read(480):
        b, q = cv2.cvtColor(cv2.resize(im, (160, 90), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY).astype(np.int16), soft(im)
        T.append(fc.thumb(im))
        D.append(0. if a is None else float(np.abs(b - a).mean()))
        C.append(0. if p is None else float((np.abs(q - p) > 12).mean()))
        J.append(0. if p is None or C[-1] < .0003 else step(p, q))
        a, p = b, q
    if not T:
        fc.stop(f"not one picture could be read from '{src.path.name}'.")
    return T, np.array(D), np.array(C), np.array(J)


def nine(D, a, b):
    """Four spread evenly, five where most moves, because that is where bad drawings hide."""
    n = b - a
    if n <= 9:
        return list(range(a, b))
    d = D[a:b].copy()
    d[0], d[d > 25] = 0, 0
    F = {int(round(x)) for x in np.linspace(min(2, n - 1), n - 2, 4)}
    for apart in (4, 3, 2, 1):                                 # a short shot has no room for four frames between them
        for i in np.argsort(-d):
            if len(F) < 9 and all(abs(int(i) - k) >= apart for k in F):
                F.add(int(i))
    return [a + i for i in sorted(F)]


def held(C, a, b):
    """The middle of the longest hold: 8 frames or more in which less than 1 per cent changes. No hold: the middle of the shot. Nobody chooses."""
    best, s = (a, 0), a
    for i in range(a + 1, b + 1):
        if i == b or C[i] >= .01:
            if i - s > best[1]:
                best = (s, i - s)
            s = i
    return best[0] + (best[1] - 1) // 2 if best[1] >= 8 else (a + b) // 2


def largest(J, a, b, cuts, perhaps, many=3):
    """The largest steps into the pictures a to b-1. Two steps of one movement only if there is nothing else worth showing."""
    can = [i for i in range(max(a, 1), b) if i not in cuts and i not in perhaps and J[i] >= .002]
    can.sort(key=lambda i: -J[i])
    take = []
    for i in can:
        if len(take) < many and all(abs(i - k) > 5 for k in take) and J[i] > .15 * J[can[0]]:
            take.append(i)
    take += [i for i in can if i not in take][:many - len(take)]
    return sorted(take, key=lambda i: -J[i]) + [i for i in perhaps if a <= i < b]


def movement(J, i, a, b):
    """First and last picture of the movement to which step i belongs. Drawings may stay for three frames."""
    on = lambda k: J[k] >= max(.002, .08 * J[i])
    u = v = i
    while any(k > a and on(k) for k in range(u - 3, u)):
        u = min(k for k in range(max(u - 3, a + 1), u) if on(k))
    while any(k < b and on(k) for k in range(v + 1, v + 4)):
        v = max(k for k in range(v + 1, min(v + 4, b)) if on(k))
    return max(u - 1, 0), v


# ------------------------------------------------------------------ drawing the sheets
def under(im, text):
    """A picture with a small line of text under it, so that nothing in the picture is covered."""
    bar = np.full((BAR, im.shape[1], 3), PAPER, np.uint8)
    cv2.putText(bar, text, (6, BAR - 6), cv2.FONT_HERSHEY_SIMPLEX, .5, INK, 1, cv2.LINE_AA)
    return np.vstack([im, bar])


def save(path, im):
    for q in (88, 82, 76, 70, 64, 58, 50, 42, 34):
        ok, b = cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, q])
        if ok and len(b) < HEAVY:
            break
    path.write_bytes(b.tobytes())


def sheets(src, name, out, F, one, S, J, a, b, first, perhaps):
    say = lambda i: str(first + i)
    num = src.numbers                                          # a folder counts with the numbers in its file names
    third, half = WIDE // 3, WIDE // 2 - 2
    P = src.grab([num[i] for i in F], third)
    cells = [under(P[num[i]], say(i)) for i in F]
    while len(cells) % 3:
        cells.append(np.full_like(cells[0], PAPER))
    save(out / f"{name}-nine.jpg", np.vstack([np.hstack(cells[i:i + 3]) for i in range(0, len(cells), 3)]))

    save(out / f"{name}-one.jpg", under(src.grab([num[one]], WIDE)[num[one]], say(one)))
    w, h = round(src.w * .625), round(src.h * .625)            # more than half, so that a hand in the middle is whole on one of them
    boxes = (((0, 0, w, src.h), "left half"), ((src.w - w, 0, w, src.h), "right half"))
    if src.h > src.w:                                          # a film for a phone
        boxes = (((0, 0, src.w, h), "upper half"), ((0, src.h - h, src.w, h), "lower half"))
    for k, (box, side) in zip("ab", boxes):
        im = src.grab([num[one]], WIDE, box)[num[one]]
        save(out / f"{name}-one-{k}.jpg", under(im, f"{say(one)}, {side}"))

    if not S:
        return
    P = src.grab([num[k] for i in S for k in (i - 1, i)], half)
    rows = []
    for i in S:
        u, v = movement(J, i, a, b)
        more = "; perhaps a cut" if i in perhaps else f"; the whole movement runs from {say(u)} to {say(v)}" if v - u < .7 * (b - a) else ""
        text = f"{say(i)} (the next drawing{more})"
        L, R = under(P[num[i - 1]], f"{say(i - 1)} (before)"), under(P[num[i]], text)
        rows.append(np.hstack([L, np.full((L.shape[0], WIDE - 2 * half, 3), PAPER, np.uint8), R]))
    save(out / f"{name}-steps.jpg", np.vstack(rows))


def cut_pairs(src, clip, out, cuts, first):
    """The last drawing before each cut beside the first one after it, three cuts on a picture."""
    num, half, rows = src.numbers, WIDE // 2 - 2, []
    P = src.grab([num[k] for i in cuts for k in (i - 1, i)], half)
    for i in cuts:
        L, R = under(P[num[i - 1]], f"{first + i - 1}, last drawing before the cut"), under(P[num[i]], f"{first + i}, first drawing after the cut")
        rows.append(np.hstack([L, np.full((L.shape[0], WIDE - 2 * half, 3), PAPER, np.uint8), R]))
    for end, k in zip(ENDS["cuts"], range(0, len(rows), 3)):
        save(out / f"{clip}-{end}", np.vstack(rows[k:k + 3]))


def silent(src, name, out, a, b, wide=960):
    """The scene as a small movie without sound, for a reader who can watch."""
    w, h = wide, round(wide * src.h / src.w / 2) * 2
    p = subprocess.Popen([fc.FF, "-nostdin", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", str(src.fps), "-i", "-", "-an", "-threads", "2",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "24", "-pix_fmt", "yuv420p", str(out / f"{name}-clip.mp4")], stdin=subprocess.PIPE)
    for _, im in src.read(w, h, start=src.numbers[a], end=src.numbers[b - 1] + 1):
        p.stdin.write(im.tobytes())
    p.stdin.close()
    if p.wait():
        fc.stop(f"the small movie of {name} could not be written.")


def extremes(src, name, out, a, b, first):
    """The first drawing, the last one, and the two that differ most from these and from each other: whole and large. Nobody chooses."""
    num = src.numbers
    at = {num[i]: i for i in range(a, b)}
    I = {at[n]: soft(im) for n, im in src.read(480, start=num[a], end=num[b - 1] + 1) if (at[n] - a) % 3 == 0 or at[n] == b - 1}
    take = [a, b - 1]
    near = {k: min(step(I[t], q) for t in take) for k, q in I.items()}
    for _ in range(2):
        far = max(near, key=near.get)
        take.append(far)
        near = {k: min(v, step(I[far], I[k])) for k, v in near.items()}
    P = src.grab([num[i] for i in take], WIDE)
    for i, end in zip(take, ("first", "last", "far1", "far2")):
        save(out / f"{name}-{end}.jpg", under(P[num[i]], str(first + i)))


# ------------------------------------------------------------------ the clips and the two pages
def cut_up(src, first, T, D, given):
    """[(a, b)] parts to show, the cuts, the places that may be cuts. All counted from 0."""
    n, cuts, perhaps = len(T), [], []
    if given:
        far = SimpleNamespace(numbers=range(0, 10 ** 9), notes=[])
        whole = [(max(a - first, 0), min(b - first, n)) for a, b, _ in fc.read_shots(given, far)]
        whole = [(a, b) for a, b in whole if b > a]
        if not whole:
            fc.stop(f"'{given}' has no shot in the frames {first} to {first + n - 1} of '{src.path.name}'. Does --first (or CLIP=N) fit?")
        cuts = [a for a, _ in whole if a]
    else:
        found = fc.find_cuts(T)
        cuts, perhaps = [i for i, sure in found if sure], [i for i, sure in found if not sure]
        whole = list(zip([0, *cuts], [*cuts, n]))
    parts, fps = [], float(src.fps)
    for a, b in whole:
        k = 1 if b - a <= LONGEST * fps else round((b - a) / (PART * fps))
        e = [round(x) for x in np.linspace(a, b, max(k, 1) + 1)]
        parts += zip(e, e[1:])
    return parts, set(cuts), perhaps


def names_for(clips):
    clean = lambda t: re.sub(r"[^\w-]+", "-", t).strip("-") or "clip"
    stem = lambda p: clean(p.name if p.is_dir() else p.stem)
    twice = [stem(p) for p in clips]
    out = [clean(p.resolve().parent.name) + "-" + s if twice.count(s) > 1 else s for p, s in zip(clips, twice)]
    return [f"{s}-{k + 1}" if out.count(s) > 1 else s for k, s in enumerate(out)]


def story(path, names):
    """({clip: text}, everything else)"""
    if not path:
        return {}, ""
    if not Path(path).is_file():
        fc.stop(f"there is no story file '{path}'.")
    own, rest = {}, []
    for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
        head, colon, text = line.lstrip("- ").partition(":")
        head = head.strip().removesuffix(".mp4")
        hit = next((n + head[len(n):] for n in names if re.fullmatch(re.escape(n) + r"(-\d\d+)?", head, re.I)), None) if colon else None
        if hit:
            own[hit] = (own.get(hit, "") + " " + text.strip()).strip()
        else:
            rest.append(line)
    return own, "\n".join(rest).strip()


def pictures(kind, out, name):
    return [out / f"{name}-{e}" for e in ENDS[kind] if (out / f"{name}-{e}").exists()]


def page(kind, out, made, own, rest, answers=None):
    """The page for one way of looking, filled in: task-strip.txt, task-large.txt, task-clip.txt, task-cuts.txt or task-extremes.txt."""
    rows = []
    for clip, name in made:
        have = pictures(kind, out, name)
        what = own.get(name) or own.get(clip, "")              # a line for a whole clip need not fit each of its shots, and a wrong description misleads
        rows += [name + (": " if what else "") + ("(somewhere in this clip) " if what and name not in own and name != clip else "") + what] + [f"    {p}" for p in have]
    t = (TEXTS / f"task-{kind}.txt").read_text(encoding="utf-8")
    who = rest or ("What happens stands with the pictures." if own else "Nobody has written down who these people are.") + " Describe everybody by what you see."
    for a, b in (("[STORY]", who), ("[PICTURES]", "\n".join(rows)), ("[ANSWERS]", str(answers or out / "answers" / f"{kind}-READER.csv"))):
        t = t.replace(a, b)
    return t


def asked(argv, prog="reading.py", about=__doc__, more=lambda ap: None):
    ap = argparse.ArgumentParser(prog=prog, description=about, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("clips", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--shots")
    ap.add_argument("--first", type=int)
    ap.add_argument("--story")
    more(ap)
    return ap.parse_args(argv)


def build(o, out, views=()):
    """All pictures for the clips of o, into the folder out. views: what is wanted beside strip and large. -> scenes [(clip, scene)], clips with cuts, story, lines to print, lines to look at"""
    if o.first is not None and len(o.clips) > 1:
        fc.stop("--first is for one clip. For several clips write CLIP.mp4=2204 OTHER.mp4=3010.")
    clips = []
    for c in o.clips:
        m = re.fullmatch(r"(.+)=(\d+)", c)
        clips.append((Path(m[1]), int(m[2])) if m and not Path(c).exists() else (Path(c), o.first))
    out.mkdir(parents=True, exist_ok=True)
    names = names_for([p for p, _ in clips])
    own, rest = story(o.story, names)
    made, joined, rows, look = [], [], [], []
    for (path, first), clip in zip(clips, names):
        src = fc.Source(path)
        first = src.numbers[0] if first is None else first
        T, D, C, J = measure(src)
        parts, cuts, perhaps = cut_up(src, first, T, D, o.shots)
        for old in out.glob(f"{clip}-*.*"):                    # pictures of an older version must not stay beside the new ones
            if re.fullmatch(re.escape(clip) + r"(-\d\d+)?-(" + "|".join(re.escape(e) for v in ENDS.values() for e in v) + ")", old.name):
                old.unlink()
        if "cuts" in views and (cuts or perhaps):
            cut_pairs(src, clip, out, sorted({*cuts, *perhaps}), first)
            joined.append((clip, clip))
        for k, (a, b) in enumerate(parts):
            name = clip if len(parts) == 1 else f"{clip}-{k + 1:02d}"
            F, one, S = nine(D, a, b), held(C, a, b), largest(J, a, b, cuts, perhaps)
            sheets(src, name, out, F, one, S, J, a, b, first, perhaps)
            if "clip" in views:
                silent(src, name, out, a, b)
            if "extremes" in views:
                extremes(src, name, out, a, b, first)
            made.append((clip, name))
            AT[name] = SimpleNamespace(path=path, first=first, a=a, b=b, seconds=(b - a) / float(src.fps))
            rows.append(f"{name}: frames {first + a} to {first + b - 1}, large drawing {first + one}, " +
                        ("largest steps into " + ", ".join(f"{first + i} ({J[i]:.0%})" for i in S) if S else "nothing moves, so there is no picture of steps"))
        if cuts:
            rows.append(f"{clip}: cuts at {', '.join(str(first + i) for i in sorted(cuts))}" + ("" if o.shots else ". If one of them is no cut but a jump of a figure, say where the cuts are with --shots"))
        if perhaps:
            look.append(f"{clip}: perhaps a cut at {', '.join(str(first + i) for i in perhaps)}; shown among the steps")
    lost = [n for n in names if not any(k == n or k.startswith(n + "-") for k in own)]
    if not o.story:
        look.append("no story was given (--story): the readers do not know who is who")
    elif lost and own:
        look.append(f"the story has no line for {', '.join(lost)}")
    return made, joined, own, rest, rows, look


def main(argv):
    if argv and argv[0] == "critics":
        import critics
        return critics.main(argv[1:])
    o = asked(argv)
    out = Path(o.out).resolve()
    (out / "answers").mkdir(parents=True, exist_ok=True)
    made, _, own, rest, rows, look = build(o, out)
    for kind in ("strip", "large"):
        (out / f"task-{kind}.txt").write_text(page(kind, out, made, own, rest), encoding="utf-8")
    if len(made) > 16:
        look.append(f"{len(made)} scenes. One reader was tested with up to 16; divide the list of pictures between several")
    return fc.tell(look, f"{len(made)} scene{'s' * (len(made) != 1)} for two readers in {out}. Hand out task-strip.txt and task-large.txt.", look + rows,
                   "whether anything is wrong. A movement without a jump can still be stiff: run filmcheck.py stiff as well. What lies between the pictures shown is seen by nobody.")


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
