#!/usr/bin/env python3
"""A second pass over an approved film, in a copy beside it. The film itself is never touched, and at the end there is a proof of that. Page: references/modes.md

  highres.py begin  FILM [NEW]             copies the film to FILM-high (or NEW), with its checksums. Needs "approved": "DATE, by whom" in about.json, and no open faults
  highres.py plan   FILM-high [claude]     the shots in the order in which a second pass pays most, with time and tokens. Or gpt, google
  highres.py pair   FILM-high 03           old and new beside each other as A and B, one clip and one sheet. Nobody is told which is which
  highres.py judge  FILM-high 03 A "why"   what a reader answered: A, B or equal. Several readers may answer
  highres.py keep   FILM-high 03 new       or old. The loser goes into FILM-high/tried, nothing is deleted. Without a clear answer for the new one the old one stays.
                                           Shots that share a drawing are decided together: keep FILM-high 03 05 old
  highres.py report FILM-high              what was replaced, what stayed, what nobody has decided, and whether the film is still the same, file by file

Only drawings may change: boards, sounds, film.json and the length of every take are compared with the film.
Not copied and not compared: .venv, .git, __pycache__, .DS_Store. Ends with 0 = OK, 1 = LOOK, 2 = CANNOT RUN."""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import csv
import ctypes
import gzip
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import mode
from mode import Wrong

HERE = Path(__file__).resolve().parent
STATE, SUMS = mode.COPY, "original.sha256"
NOT = {".venv", ".uv", ".git", "__pycache__", ".DS_Store"}
OURS = ("out/", "tried/", "pairs/", STATE, SUMS, "about.json", "cel")         # what may differ in the copy without a word
HELPERS = ("mode", "modes", "checkers", "approved", "screening")
ENOUGH, CLOSE = 16, .35                                        # new drawings a second in professional films; a head of this part of the height is near. The weights in plan are a guess


# -------------------------------------------------------------------- files
def walk(home, inside=(), at=""):
    """(name, path) of every file. A link is followed, so that it becomes a real file in the copy."""
    real = Path(home).resolve()
    if real in inside:
        raise Wrong(f"the link {at.rstrip('/')} leads back into itself")
    for p in sorted(Path(home).iterdir()):
        if p.name in NOT:
            continue
        if p.is_dir():
            yield from walk(p, (*inside, real), f"{at}{p.name}/")
        elif p.is_file():
            yield at + p.name, p
        elif p.is_symlink():
            raise Wrong(f"the link {at}{p.name} leads nowhere. Repair it or take it away, then begin again")


def sha(f):
    with open(f, "rb") as h:
        return hashlib.file_digest(h, "sha256").hexdigest()


def sums(home):
    return {n: sha(p) for n, p in walk(home)}


def copy(a, b):
    """A real file, never a link. On an APFS disk both share their room until one of them changes."""
    b.parent.mkdir(parents=True, exist_ok=True)
    try:
        done = ctypes.CDLL(None).clonefile(os.fsencode(a.resolve()), os.fsencode(b), 0) == 0
    except (AttributeError, OSError, TypeError):
        done = False
    if not done:
        shutil.copy2(a, b)
    b.chmod(b.stat().st_mode | 0o200)


def differences(old, new):
    return sorted(n for n in {*old, *new} if old.get(n) != new.get(n))


def call(what, *args, queue=False):
    """Another program of the skill. queue: it draws, so it waits for a place."""
    c = [sys.executable, "-B", str(HERE / what), *map(str, args)]
    r = subprocess.run([sys.executable, "-B", str(HERE / "wait_turn.py"), *c] if queue else c, capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr).strip()


# -------------------------------------------------------------------- begin
def missing(film):
    """What stands in the way of a second pass, in words."""
    bad, a = [], mode.about(film)
    ok = a.get("approved")
    if not (isinstance(ok, str) and re.search(r"\d", ok) and re.search(r"[^\W\d]{2}", ok)):
        bad.append('nobody has approved this film. When the client has said yes, write into about.json: "approved": "DATE, by whom"')
    if mode.of(film)[0] == "sketch":
        bad.append("the film is still a sketch. First mode.py FILM normal, and draw it")
    if (film / "boards").is_dir() and any((film / "boards").glob("*.json")):
        code, said = call("board.py", "check", film)
        if code:
            bad.append("the storyboard has open faults: board.py check FILM. The last line was: " + (said.splitlines() or ["nothing"])[-1][:300])
    with tempfile.TemporaryDirectory() as t:
        code, said = call("night/night.py", "check", film, "--out", Path(t) / "questions.jpg", queue=True)
    if code:
        asks = [q for q in said.splitlines() if q.startswith(("LOOK", "CANNOT RUN"))] or said.splitlines()[-1:]
        bad += [f"night.py check: {q[:300]}" for q in asks[:6]] + ([f"and {len(asks) - 6} more of them"] if len(asks) > 6 else [])
    n = sum(r["state"] == "FAULT" for r in swarm_says(film))
    if n:
        bad.append(f"{n} arms, hands or necks are FAULT in out/swarm/faults.csv. Draw them anew, then swarm.py film, run, judge. Is one of them a good drawing? Write \"good, because ...\" into its column state")
    return bad


def swarm_says(film):
    f = film / "out" / "swarm" / "faults.csv"
    if not f.exists():
        return []
    with open(f, encoding="utf-8", newline="") as h:
        return list(csv.DictReader(h))


def begin(film, new=None):
    film = Path(film).resolve()
    new = Path(new).absolute() if new else film.with_name(film.name + "-high")
    if not (film / "film.json").exists() or not (film / "about.json").exists():
        raise Wrong(f"{film} has no film.json or no about.json, so there is no film to go over")
    if (film / STATE).exists():
        raise Wrong(f"{film} is a second pass already")
    if os.path.lexists(new):
        raise Wrong(f"{new} is there already. I never write over it. Give another name: highres.py begin {film} NEW")
    new = new.parent.resolve() / new.name
    if film in new.parents:
        raise Wrong("the copy must lie beside the film, not inside it")
    before = sums(film)
    if bad := missing(film):
        raise Wrong("this film is not ready for a second pass:\n  - " + "\n  - ".join(bad))
    new.mkdir(parents=True)
    for n, p in walk(film):
        copy(p, new / n)
    if lost := differences(before, sums(new)):
        raise Wrong(f"the copy in {new} is not equal to the film, or somebody works in the film right now: {', '.join(lost[:8])}. Do not use it")
    (new / SUMS).write_text("".join(f"{h}  {n}\n" for n, h in before.items()), encoding="utf-8")
    write(new, {"original": str(film), "begun": time.strftime("%Y-%m-%d %H:%M"), "shots": {}})
    own_python(film, new)
    for line in mode.write(new, "high-res"):
        print(line)
    print(f"OK {len(before)} files copied to {new}, their checksums stand in {SUMS}. The film in {film} stays as it is: work only in the copy\nLOCKED: {', '.join(mode.of(new)[1]['locked'])}. Then: highres.py plan {new}")
    return 0


def own_python(film, new):
    """The packages are not copied (250 MB): a small file in the copy calls the Python of the film."""
    have = next((d / ".venv" / "bin" / "python" for d in (film, film.parent) if (d / ".venv" / "bin" / "python").exists()), None)
    if have and have.parents[2] != new.parent:
        f = new / ".venv" / "bin" / "python"
        f.parent.mkdir(parents=True)
        f.write_text(f'#!/bin/sh\nexec "{have}" "$@"\n', encoding="utf-8")
        f.chmod(0o755)


# -------------------------------------------------------------------- the copy knows where it comes from
def write(high, state):
    new = high / (STATE + ".new")
    new.write_text(json.dumps(state, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    new.replace(high / STATE)


def opened(high):
    high = Path(high).resolve()
    if not (high / STATE).exists() or not (high / SUMS).exists():
        raise Wrong(f"{high} was not made by highres.py begin")
    state = json.loads((high / STATE).read_text(encoding="utf-8"))
    film = Path(state["original"])
    if not film.is_dir():
        raise Wrong(f"the film is no longer in {film}. Was it moved? Write its new place into {high / STATE}")
    old = dict(reversed(x.split("  ", 1)) for x in (high / SUMS).read_text(encoding="utf-8").splitlines())
    return high, film, state, old


def machine(home):
    if str(HERE) not in sys.path:
        sys.path.insert(0, str(HERE))
    from night import film
    try:
        return film.Film(home)
    except film.Wrong as e:
        raise Wrong(f"{home}: {e}") from None


def files(F, name):
    """The names of the files that make the drawings of a shot: takes with their charts and strips, people, place, things."""
    shot = next((s for s in F.shots if s.name == name), None)
    if shot is None:
        raise Wrong(f"there is no shot {name}. There are: {', '.join(s.name for s in F.shots)}")
    out = {f.relative_to(F.home).as_posix() for f in F.files(shot) if f.is_relative_to(F.home) and f.exists()}
    for take in {q["take"] for q in shot.row.get("people", []) if "take" in q}:
        out |= {f.relative_to(F.home).as_posix() for d in ("charts", "takes") for f in (F.home / d).glob(glob_safe(take) + ".*") if f.is_file()}
    return out


def glob_safe(name):
    return re.sub(r"([*?\[])", r"[\1]", name)


class Shots:
    """Both films, and which files of which shot are different."""

    def __init__(self, high, film):
        self.high, self.film = high, film
        new, old = machine(high), machine(film)
        self.names = [s.name for s in new.shots]
        if self.names != [s.name for s in old.shots]:
            raise Wrong("the shots are no longer those of the film, but the cuts are locked. Put film.json and boards back: highres.py report names what differs")
        self.of = {n: files(new, n) | files(old, n) for n in self.names}
        now = lambda home, n: sha(home / n) if (home / n).exists() else None
        self.new = {n for n in set().union(*self.of.values()) if now(high, n) != now(film, n)}

    def changed(self, name):
        if name not in self.of:
            raise Wrong(f"there is no shot {name}. There are: {', '.join(self.names)}")
        return sorted(self.of[name] & self.new)

    def sign(self, name):
        """Changes when somebody draws at this shot again, so an old answer does not count for a new drawing."""
        return hashlib.sha256("".join(f"{n} {sha(self.high / n) if (self.high / n).exists() else '-'}\n" for n in self.changed(name)).encode()).hexdigest()[:20]


def untouched(film, old, names):
    if bad := [n for n in names if old.get(n) != (sha(film / n) if (film / n).exists() else None)]:
        raise Wrong(f"THE FILM ITSELF HAS CHANGED since begin: {', '.join(bad[:8])}. It is no longer the approved one, so nothing is compared with it. highres.py report names all")


# -------------------------------------------------------------------- plan
def plan(high, who="claude"):
    high = Path(high).resolve()
    t = mode.of(high, "high-res")[1]
    if who not in t["helpers"]:
        raise Wrong(f"there is no {who!r}. There are: {', '.join(t['helpers'])}")
    helper, M = t["helpers"][who], json.loads(mode.TABLE.read_text(encoding="utf-8"))["measured"]
    own = [r for r in M["rows"] if r["provider"] == who and r["model"] == helper["model"]]
    row = next((r for r in own if r["effort"] == helper["effort"]), own[0] if own else None)
    F = machine(high)
    code, said = call("night/night.py", "alive", high, queue=True)
    life = {m[1]: (float(m[2]), int(m[3])) for m in re.finditer(r"^(\S+) +[\d.]+ +([\d.]+) +(\d+) %", said, re.M)}
    if code == 2 or not life:
        raise Wrong("night.py alive: " + (said.splitlines() or ["no answer"])[-1])
    found, R = {}, []
    for r in swarm_says(high):
        found.setdefault(r["picture"].rpartition("_")[0], []).append({"FAULT": 2, "look": 1, "one weak sign": .5}.get(r["state"], 0))
    for s in F.shots:
        s.layout(1.)
        seconds, near, people = s.n / F.fps, max([p.size for p in s.persons], default=0) / F.h, len({p.who for p in s.persons})
        new, still = life.get(s.name, (0., 100))
        weak = sum(found.get(s.name, []))
        pays = seconds * (max(0, 1 - new / ENOUGH) + min(1, weak / 4) + min(1, near / CLOSE))
        share = max(.5, seconds / M["seconds"]) * max(1, people)                  # half a shot costs more than half
        R.append((pays, s.name, seconds, new, still, weak, near, share))
    R.sort(key=lambda r: -r[0])
    print("What a second pass pays, the best first: seconds x (few new drawings + faults + people near the camera). The weights are a guess")
    print("shot   seconds   new a second   nothing moves   faults   largest head" + ("   minutes     tokens   hours so far" if row else ""))
    hours = tokens = 0
    for _, name, seconds, new, still, weak, near, share in R:
        hours += share * row["minutes"] / 60 if row else 0
        tokens += share * row["tokens"] if row else 0
        print(f"{name:6} {seconds:7.1f} {new:14.1f} {still:13d} % {weak:8.1f} {100 * near:12.0f} %" + (f" {share * row['minutes']:9.0f} {share * row['tokens']:10,.0f} {hours:14.1f}" if row else ""))
    if row:
        print(f"OK {len(R)} shots, one after the other: about {hours:.1f} hours and {tokens:,.0f} tokens with {row['name']}, without swarm and critics. Three helpers at once need about a third of the hours, not of the tokens.")
        print(f"This comes from ONE shot of {M['seconds']} seconds with one person ({row['minutes']} minutes, {row['tokens']:,} tokens, effort {row['effort']}" + ("" if row["effort"] == helper["effort"] else f"; effort {helper['effort']} was never measured") + "), so it may be wrong by half or double. No time for all? Begin at the top and stop where the night ends: what nobody has touched stays as it was")
    else:
        print(f"LOOK {who}, {helper['model'] or 'no model chosen'}: nobody has measured it, so there is no time and no price here. Draw one shot and note both")
    return 0 if row else 1


# -------------------------------------------------------------------- pair and judge
ASK = """Two versions of the same shot, A and B: `pair.mp4` (A left, B right) and `sheet.jpg` (A above, B below). You did not draw them.
Look at both, large. Which one has the better drawings and movement: hands, faces, weight, lines, nothing that jumps?
Answer with one word, A, B or equal, and one sentence why, with the number of a picture. If you have to search for a difference, the answer is equal.
"""


def pair(high, name):
    high, film, state, old = opened(high)
    S = Shots(high, film)
    new = S.changed(name)
    if not new:
        print(f"OK nothing of shot {name} was drawn anew, so there is nothing to judge")
        return 0
    untouched(film, old, S.of[name])
    n = 1
    while (out := high / "pairs" / f"{name}-{n}").exists():
        n += 1
    with tempfile.TemporaryDirectory() as t:
        t, clip = Path(t), {}
        for which, home in (("old", film), ("new", high)):
            code, said = call("night/night.py", "clip", home, name, "--wide", 960, "--out", t / which, queue=True)
            made = list((t / which).glob("*.mp4"))
            if code or len(made) != 1:
                raise Wrong(f"the {which} shot {name} cannot be printed: {(said.splitlines() or ['no answer'])[-1]}")
            clip[which] = made[0]
        code, said = call("filmcheck.py", "changed", clip["old"], clip["new"], t / "changed.csv", t / "changed.jpg")
        if code == 2:
            raise Wrong(f"filmcheck.py changed: {said[-300:]}")
        entry = state["shots"][name] = {"pair": out.name, "sign": S.sign(name), "answers": []}
        if code == 0:
            entry["answers"] = [{"said": "equal", "means": "equal", "why": "filmcheck.py changed sees no difference"}]
            write(high, state)
            print(f"OK the two versions of shot {name} look the same, so nobody has to judge: the old one stays. Then: highres.py keep {high} {name} old")
            return 0
        A = secrets.choice(("old", "new"))
        B = "new" if A == "old" else "old"
        out.mkdir(parents=True)
        beside(clip[A], clip[B], out / "pair.mp4", t)
        many = next(s.n for s in machine(high).shots if s.name == name)
        frames = sorted({round(i * (many - 1) / 11) for i in range(12)})
        code, said = call("filmcheck.py", "pair", clip[A], clip[B], out / "sheet.jpg", *frames, "w=640", "cols=3", "rows=4")
        if code == 2:
            raise Wrong(f"filmcheck.py pair: {said[-300:]}")
    (out / "ask.md").write_text(ASK, encoding="utf-8")
    entry.update(A=A)
    write(high, state)
    print(f"OK shot {name}: {len(new)} files are new ({', '.join(new[:6])}{' ...' if len(new) > 6 else ''}).\nGive somebody who did not draw it only this: \"Read {out / 'ask.md'} and do what it says.\" Which one is new stands in {STATE}: do not look, and do not say\nThen: highres.py judge {high} {name} A \"why\"   (or B, or equal)")
    return 0


def beside(a, b, file, t):
    """Both clips in one, with a letter above each. The sound is the same in both, so one is enough."""
    import cv2
    import numpy as np
    w = int(cv2.VideoCapture(str(a)).get(cv2.CAP_PROP_FRAME_WIDTH))
    bar = np.full((40, 2 * w, 3), 24, np.uint8)
    for i, letter in enumerate("AB"):
        cv2.putText(bar, letter, (i * w + w // 2 - 10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (240, 240, 240), 2, cv2.LINE_AA)
    cv2.imwrite(str(t / "bar.png"), bar)
    r = subprocess.run([os.environ.get("FFMPEG", "ffmpeg"), "-y", "-v", "error", "-i", str(a), "-i", str(b), "-i", str(t / "bar.png"), "-filter_complex", "[0:v][1:v]hstack=shortest=1,pad=iw:ih+40:0:40[p];[p][2:v]overlay=0:0,format=yuv420p[v]",
                        "-map", "[v]", "-map", "0:a?", "-map_metadata", "-1", "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-c:a", "aac", "-movflags", "+faststart", str(file)], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    if r.returncode:
        raise Wrong(f"ffmpeg cannot put the clips beside each other: {r.stderr[-300:]}")


def better(entry):
    """The new one needs more than half of all answers. A tie keeps the old one."""
    A = [a["means"] for a in entry["answers"]]
    return "new" if 2 * A.count("new") > len(A) else "old"


def judge(high, name, said, why=""):
    high, film, state, _ = opened(high)
    entry = state["shots"].get(name)
    if not entry or "A" not in entry:
        raise Wrong(f"there is no pair of shot {name} to judge. First: highres.py pair {high} {name}")
    word = {"a": "A", "b": "B", "equal": "equal"}.get(said.lower())
    if not word:
        raise Wrong(f"the answer is A, B or equal, not {said!r}")
    if entry["sign"] != Shots(high, film).sign(name):
        raise Wrong(f"shot {name} was drawn again after this pair was made. First: highres.py pair {high} {name}")
    entry["answers"].append({"said": word, "means": "equal" if word == "equal" else entry["A"] if word == "A" else "new" if entry["A"] == "old" else "old", "why": why})
    write(high, state)
    A, win = [a["means"] for a in entry["answers"]], better(entry)
    print(f"OK {len(A)} answers for shot {name}: {A.count('new')} for the new one, {A.count('old')} for the old one, {A.count('equal')} equal. Then: highres.py keep {high} {name} {win}")
    return 0


# -------------------------------------------------------------------- keep
def keep(high, names, which):
    high, film, state, old = opened(high)
    S, names = Shots(high, film), list(dict.fromkeys(names))
    new = sorted(set().union(*(S.changed(n) for n in names)))
    also = {f: [n for n in S.names if n not in names and f in S.of[n]] for f in new}
    others = sorted({n for v in also.values() for n in v})
    if which == "new":
        for n in names:
            e = state["shots"].get(n, {})
            if not S.changed(n):
                raise Wrong(f"nothing of shot {n} was drawn anew")
            if not e.get("answers") or e.get("sign") != S.sign(n):
                raise Wrong(f"nobody has judged shot {n} as it is now. First: highres.py pair {high} {n}")
            if better(e) == "old":
                raise Wrong(f"the readers did not prefer the new shot {n}, and a tie keeps the old one: highres.py keep {high} {n} old. Does the client see it differently? That is an answer too: highres.py judge")
    elif others:
        f = next(f for f in new if also[f])
        raise Wrong(f"{f} is also seen in {', '.join(also[f])}. One file, one decision, so name all of them: highres.py keep {high} {' '.join(n for n in S.names if n in names or n in others)} old")
    untouched(film, old, new)
    loser = "old" if which == "new" else "new"
    base = "+".join(names) if len(names) < 7 else f"{names[0]}+{len(names) - 1}"
    n = 1
    while (box := high / "tried" / (base if n == 1 else f"{base}-{n}")).exists():
        n += 1
    for f in new:
        if which == "new":
            if (film / f).exists():
                copy(film / f, box / loser / f)
        else:
            if (high / f).exists():
                (box / loser / f).parent.mkdir(parents=True, exist_ok=True)
                (high / f).replace(box / loser / f)
            if (film / f).exists():
                copy(film / f, high / f)
    for n in names:
        state["shots"].setdefault(n, {"answers": []}).update(kept=which, sign=S.sign(n), files=[f for f in new if f in S.of[n]])
    write(high, state)
    print(f"OK shot {', '.join(names)}: the {which} drawings stay, {len(new)} files. The {loser} ones lie in {box}" if new else f"OK shot {', '.join(names)}: nothing is new, the old drawings stay")
    others = [n for n in others if state["shots"].get(n, {}).get("kept") != "new" or state["shots"][n]["sign"] != S.sign(n)]
    if which == "new" and others:
        print(f"LOOK some of these files are also seen in {', '.join(others)}. Make a pair of those shots too")
        return 1
    return 0


# -------------------------------------------------------------------- report
def broken_locks(high, film):
    """Cuts, staging, timing, voices and sound must be those of the film."""
    bad = [f"{n} differs from the film" for d in ("boards", "sounds") for n in differences(*({f"{d}/{k}": v for k, v in (sums(h / d) if (h / d).is_dir() else {}).items()} for h in (film, high)))]
    a, b = (json.loads((h / "film.json").read_text(encoding="utf-8")) for h in (film, high))
    if a != b:
        rows = [q.get("shot", "?") for q, r in zip(a.get("shots", []), b.get("shots", [])) if q != r]
        bad.append("film.json differs from the film" + (f" in shot {', '.join(rows)}" if rows else ""))
    a, b = ({k: v for k, v in mode.about(h).items() if k not in HELPERS} for h in (film, high))
    if a != b:
        bad.append(f"about.json differs from the film in {', '.join(sorted(k for k in {*a, *b} if a.get(k) != b.get(k)))}")
    for t in sorted((film / "takes").glob("*.json.gz")):
        u = high / "takes" / t.name
        if u.exists() and sha(t) != sha(u):
            p, q = (json.loads(gzip.decompress(x.read_bytes())).get("length") for x in (t, u))
            if p != q:
                bad.append(f"the take {t.name[:-8]} is {q} pictures long, in the film it is {p}")
    return bad


def report(high):
    high, film, state, old = opened(high)
    code, now = 0, sums(film)
    print(f"Second pass of {film}, begun {state['begun']}")
    gone = differences(old, now)
    locks = broken_locks(high, film)
    if locks:
        code = 1
        print("LOOK these are LOCKED in a second pass:\n  - " + "\n  - ".join(locks))
    try:
        S = Shots(high, film)
    except Wrong as e:
        S, code = None, 1
        print(f"LOOK {e}")
    if S:
        G = {"replaced": [], "tried, the old one stays": [], "NOBODY HAS DECIDED": [], "not touched": []}
        for n in S.names:
            e, new = state["shots"].get(n, {}), S.changed(n)
            fine = e.get("kept") == "new" and e.get("sign") == S.sign(n)
            G["replaced" if new and fine else "NOBODY HAS DECIDED" if new else "tried, the old one stays" if e.get("kept") else "not touched"].append(n)
        for k, v in G.items():
            print(f"  {k}: {len(v)}" + (f"   {', '.join(v)}" if v else ""))
        for n in S.names:
            for a in state["shots"].get(n, {}).get("answers", []):
                print(f"     {n}: {a['means']}" + (f", {a['why']}" if a["why"] else ""))
        if G["NOBODY HAS DECIDED"]:
            code = 1
            print("LOOK these shots have new drawings that nobody has judged: highres.py pair, judge, keep")
        seen = set().union(*S.of.values())
        rest = [n for n in differences(old, sums(high)) if n not in seen and not n.startswith((*OURS, "boards/", "sounds/", "film.json", "takes/kept/")) and (n in old or n.startswith(("cast/", "stage/", "places/", "people/", "things/")))]
        if rest:
            code = 1
            print(f"LOOK {len(rest)} changed files belong to no shot, so no pair has shown them: {', '.join(rest[:8])}{' ...' if len(rest) > 8 else ''}. A new take made from them would look different: put them back, or judge every shot of that person or place")
    if gone:
        print("=" * 60 + f"\nLOOK THE FILM ITSELF HAS CHANGED since begin: {len(gone)} files\n  " + "\n  ".join(f"{n}   {'is gone' if n not in now else 'is new' if n not in old else 'has another content'}" for n in gone) + "\n" + "=" * 60)
        return 1
    print(f"{'OK' if not code else 'But'} the film itself is untouched: all {len(now)} files have the same checksums as on {state['begun']}")
    if not code:
        print(f"Then print the copy: night.py print {high}, and check it like every film (systems/7-print.md)")
    return code


# -------------------------------------------------------------------- the words
def main(a):
    if a and a[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    try:
        what, n = (a[0], len(a)) if a else ("", 0)
        if what == "begin" and n in (2, 3) or what == "plan" and n in (2, 3) or what == "pair" and n == 3 or what == "judge" and n in (4, 5) or what == "report" and n == 2:
            return {"begin": begin, "plan": plan, "pair": pair, "judge": judge, "report": report}[what](*a[1:])
        if what == "keep" and n >= 4 and a[-1] in ("old", "new"):
            return keep(a[1], a[2:-1], a[-1])
        print(__doc__)
        return 2
    except Wrong as e:
        print(f"CANNOT RUN: {e}")
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
