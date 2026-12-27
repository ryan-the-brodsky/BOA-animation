"""The press: night.py print, clip, join and check go through it. Every shot gets a program of its own, several side by side if you like, and only what is old is printed.

What it takes care of, each after a night in which it went wrong:
- A program gives its memory back when it ends, and not before. Two shots in one program grew to 1.5 GB, the check of a long film to more than that.
- Whoever prints a shot has claimed it (out/strips/.claims), so the same command in two windows shares the work. A claim ends with its program, however that ends.
- A program that began before a file was saved paints the old drawing, and its strip would count as new. Such a shot is printed once more.
- Below a limit of free disk or free memory no new shot begins. When there is room again, it goes on by itself.

The part that waits and counts needs nothing but Python: it stays small while the others paint."""
import contextlib
import hashlib
import json
import os
import pickle
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import traceback
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve()
ROOM, MEMORY = 1.5, .7                                         # GB of free disk and of free memory. With less no new shot begins
PATIENCE = 30.                                                 # minutes without room, then it ends and says how to go on
KEEP = 400e6                                                   # bytes. A program that goes from shot to shot ends when it holds more, and a new one takes over
TIMES = 3                                                      # so often a shot is begun again: a file was saved in the meantime, or the system ended its program
NEVER = "never printed"


# -------------------------------------------------------------------- what a strip was made of
@lru_cache(None)
def _digest(file, size, changed):
    return hashlib.sha256(Path(file).read_bytes()).hexdigest()[:12]


def digest(file):
    """A short number for what is in a file. It is only read again when it was saved again."""
    try:
        s = os.stat(file)
    except OSError:
        return "gone"
    return _digest(str(file), s.st_size, s.st_mtime_ns)


def short(v):
    """The same for a piece of the table."""
    return hashlib.sha256(json.dumps(v, sort_keys=True, default=str).encode()).hexdigest()[:12]


def packed(file):
    """What lies in a strip or a film: {"n": pictures, "size": (w, h), "seconds":, "sound": seconds or None, "how": how it is packed}. None: it cannot be read, for example because only half of it was written."""
    from .sound import tool
    r = subprocess.run([tool("ffprobe"), "-v", "error", "-count_packets", "-show_data_hash", "md5", "-show_entries",
                        "stream=codec_type,codec_name,profile,width,height,pix_fmt,r_frame_rate,time_base,color_range,color_space,extradata_hash,nb_read_packets,duration", "-of", "json", str(file)],
                       capture_output=True, text=True, stdin=subprocess.DEVNULL)
    try:
        streams = {q["codec_type"]: q for q in json.loads(r.stdout or "{}").get("streams", ())}
        v = streams["video"]
        n, seconds = int(v.pop("nb_read_packets")), float(v.pop("duration"))
    except (KeyError, ValueError):
        return None
    return dict(n=n, size=(v["width"], v["height"]), seconds=seconds, sound=float(streams["audio"]["duration"]) if "duration" in streams.get("audio", {}) else None, how=v)


def cuts(film, shots):
    """Every cut of a joined film on sheets beside it: the last picture of a shot, and right of it the first of the next one. shots: [(name, first, stop)]. A program of its own does it (filmcheck.py joins).
    -> what is to be said about it, line by line"""
    if len(shots) < 2:
        return []
    name = f"{film.stem}-cuts"
    with tempfile.TemporaryDirectory(prefix="cel-cuts-") as d:     # somebody else may join the same film at this moment
        lst = Path(d) / "shots.csv"
        lst.write_text("shot,first,stop\n" + "".join(f"{n},{a},{b}\n" for n, a, b in shots), encoding="utf-8")
        r = subprocess.run([sys.executable, "-B", str(HERE.parents[1] / "filmcheck.py"), "joins", str(film), str(lst), str(Path(d) / f"{name}.jpg")], capture_output=True, text=True, stdin=subprocess.DEVNULL)
        new = sorted(Path(d).glob("*.jpg"), key=lambda q: (len(q.name), q.name))
        if r.returncode not in (0, 1) or not new:
            return [f"the sheet of the cuts could not be made: {(r.stdout + r.stderr).strip()[-300:]}"]
        for q in new:
            shutil.move(str(q), str(film.with_name(q.name)))
    for old in film.parent.iterdir():                          # the film of before had more cuts
        if old.name.startswith(name) and old.suffix == ".jpg" and old.name not in {q.name for q in new}:
            old.unlink(missing_ok=True)
    n = len(shots) - 1
    return [f"{film.with_name(new[0].name)}{f' to {new[-1].name}' if len(new) > 1 else ''}: {n} cut{'s' * (n > 1)}, the last picture of a shot beside the first of the next. What was left behind? Who jumped?",
            *(q[2:] for q in r.stdout.splitlines() if q.startswith("  "))]


def lasts(file):
    """How many seconds of sound are in a file, or None."""
    from .sound import tool
    r = subprocess.run([tool("ffprobe"), "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=duration", "-of", "csv=p=0", str(file)], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    try:
        return float(r.stdout.split()[0])
    except (ValueError, IndexError):
        return None


def starts(file, fps):
    """The numbers of the pictures that stand for themselves, without the one before them. Every strip begins with one, so every shot of a joined film does."""
    from .sound import tool
    r = subprocess.run([tool("ffprobe"), "-v", "error", "-select_streams", "v:0", "-show_entries", "packet=pts_time,flags", "-of", "csv=p=0", str(file)], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    return {round(float(q[0]) * fps) for q in (row.split(",") for row in r.stdout.split()) if len(q) > 1 and "K" in q[1]}


_open = None                                                   # the files that were opened since listening() began, or None


def _heard(event, args):
    if event == "open" and _open is not None and args and isinstance(args[0], (str, bytes, os.PathLike)):
        _open.add(os.fsdecode(args[0]))


@lru_cache(1)
def _ears():
    sys.addaudithook(_heard)                                   # Python tells of every open(). Skia and OpenCV open files without Python, so their two ways get a word in front
    import cv2
    import skia

    def told(f):
        def g(file, *a, **k):
            _heard("open", (file,))
            return f(file, *a, **k)
        return g
    cv2.imread, skia.Image.open = told(cv2.imread), staticmethod(told(skia.Image.open))


@contextlib.contextmanager
def listening():
    """The names of all files that are opened in the meantime. A thing that loads a photograph tells nobody, and the strip would count as right when the photograph is another one.
    Inside another listening() it is the same list: a take that was opened before the painting began counts too."""
    global _open
    _ears()
    outer, files = _open, set() if _open is None else _open
    _open = files
    try:
        yield files
    finally:
        _open = outer


# -------------------------------------------------------------------- claims and room
def claim(strip):
    """The right to print this strip: an open file, or None if another program has it. The system gives it back when the program ends."""
    file = strip.parent / ".claims" / strip.stem
    file.parent.mkdir(parents=True, exist_ok=True)
    f = open(file, "a")
    try:
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return f
    except OSError:
        f.close()
        return None


def _free(strip):
    c = claim(strip)
    if c:
        c.close()
    return bool(c)


def held():
    """How many bytes this program really holds, with what the system has put on the disk for it. 0: this system does not say."""
    try:
        if sys.platform == "darwin":
            import ctypes
            v = (ctypes.c_uint64 * 24)()                       # rusage_info_v0: sixteen bytes of a name, seven counters, then the footprint
            return v[9] if ctypes.CDLL("/usr/lib/libproc.dylib").proc_pid_rusage(os.getpid(), 0, ctypes.byref(v)) == 0 else 0
        return 1024 * sum(int(r.split()[1]) for r in Path("/proc/self/status").read_text().splitlines() if r.startswith(("VmRSS", "VmSwap")))
    except (OSError, AttributeError, ValueError):
        return 0


def free_disk(folder):
    return shutil.disk_usage(folder).free


def free_memory():
    """How many bytes a new program can have before the system has to push others onto the disk. None: this system does not say."""
    try:
        if sys.platform == "darwin":
            if subprocess.run(["/usr/sbin/sysctl", "-n", "kern.memorystatus_vm_pressure_level"], capture_output=True, text=True).stdout.strip() == "4":
                return 0                                       # the Mac itself says that it is critical
            rows = dict(r.rstrip(".").rsplit(None, 1) for r in subprocess.run(["/usr/bin/vm_stat"], capture_output=True, text=True).stdout.splitlines()[1:])
            return os.sysconf("SC_PAGE_SIZE") * sum(int(rows[f"Pages {k}:"]) for k in ("free", "inactive", "speculative"))
        if os.name == "nt":
            import ctypes
            v = (ctypes.c_uint64 * 8)(64)                      # MEMORYSTATUSEX: its own length and the load, all memory, free memory ...
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(v))
            return v[2]
        return next(int(r.split()[1]) * 1024 for r in Path("/proc/meminfo").read_text().splitlines() if r.startswith("MemAvailable"))
    except (OSError, ValueError, KeyError, StopIteration, AttributeError):
        return None


def lacking(folder, room, memory):
    """What is missing before a new shot may begin, in words, or None."""
    disk, free = free_disk(folder) / 1e9, free_memory()
    if disk < room:
        return f"{disk:.1f} GB of the disk are free, and it takes {room:g}"
    if free is not None and free / 1e9 < memory:
        return f"{free / 1e9:.1f} GB of memory are free, and it takes {memory:g}"


# -------------------------------------------------------------------- the programs that paint
def _turn():
    """The queue of this computer (stage/turn.py). It is a light file, and whoever waits in it should not hold anything yet."""
    if "turn" not in sys.modules:
        sys.path.insert(0, str(HERE.parents[1] / "stage"))
        try:
            import turn
        finally:
            sys.path.pop(0)
    return sys.modules["turn"]


def _film(job):
    from . import film
    if job.get("quiet"):
        film._late.add(job["home"])
    F = film.Film(job["home"])
    F.out = Path(job["out"]) if job.get("out") else F.out
    return F


def _one(job, began, say):
    """Prints one shot. did: printed, right (it was not old any more), taken (another program has it), again (it has to be begun once more)."""
    strip = Path(job["out"]) / "strips" / f"{job['shot']}_{job['wide']}.mp4"
    if not _free(strip):
        return dict(did="taken")
    _turn().take("a place on the computer")                    # before numpy and the film are loaded. Who waits here has claimed nothing
    mine = claim(strip)
    if not mine:
        return dict(did="taken")
    say(did="began")
    from . import drawing, whatsnew
    with listening():
        table = digest(Path(job["home"]) / "film.json")
        F = _film(job)
        s, wide = F.shot(job["shot"]), job["wide"]
        why = F.why(s, wide)
        if why is None and not job["again"]:
            return dict(did="right")
        if young := [F.called(f) for f in F.sources(s) if began <= f.stat().st_mtime <= time.time()]:      # this program may have loaded them as they were before
            return dict(did="again", why=", ".join(young))
        strip.with_name(f"{strip.stem}.part.mp4").unlink(missing_ok=True)      # left behind by a program that was stopped
        whatsnew.keep(strip)
        F.print_shot(s, wide, True)
    drawing._needs.cache_clear()
    if digest(F.home / "film.json") != table:                  # the storyboards have changed while it painted
        F = _film(job)
        s = F.shot(s.name)
    late = F.why(s, wide)
    return dict(did="again" if late else "printed", why=late or why or "asked for")


def _look(F, s, state, job):
    return dict(n=s.n, why=F.why(s, job["wide"]), lacks=F.lacks(s)), None


def _check(F, s, state, job):
    """The questions about one shot, and a small picture for the first of each kind."""
    import skia as sk

    from . import checks
    asked = not job["names"] or s.name in job["names"]
    found, state = checks.follow(F, s, state, asked)
    seen = {}
    for q in found:
        if q.kind not in seen:
            seen[q.kind] = bytes(F.picture(s, min(q.frame, s.n - 1), max(checks.SMALL, 480 / F.w)).encodeToData(sk.kJPEG, 92))
    return ([(q.shot, q.frame, q.kind, q.text) for q in found], seen), state


def _through(job, began, say):
    """The same for one shot after the other, until this program holds too much. The next one goes on with the rest and with what this one knows."""
    from . import checks, film
    F = _film(job)
    if job["wide"] is None:
        job["wide"] = film.usual_width(F)
    F.size(job["wide"])                                        # a width that cannot be is said once, and not for every shot
    shots = [F.shot(n) for n in job["left"] or job["names"] or [s.name for s in F.shots]]
    if job["what"] == "check" and not job["left"]:
        shots = checks.needed(F, job["names"])
    out, state = [], job["state"]
    for i, s in enumerate(shots, 1):
        answer, state = dict(look=_look, check=_check)[job["what"]](F, s, state, job)
        s.forget()
        out.append((s.name, answer))
        if not 0 < held() < job["keep"]:
            break
    return dict(answers=out, state=state, left=[s.name for s in shots[i:]], wide=job["wide"])


def _child(file):
    """What the started program does: read what is asked, do it, write the answer beside it."""
    began = time.time()
    line = os.dup(0)                                           # the line to the program that started this one. It is cut? Then nobody waits for this any more
    os.dup2(os.open(os.devnull, os.O_RDONLY), 0)
    threading.Thread(target=lambda: (os.read(line, 1), os._exit(4)), daemon=True).start()
    job = pickle.loads(Path(file).read_bytes())

    def say(**v):
        part = Path(f"{file}.part")
        part.write_bytes(pickle.dumps(v))
        part.replace(f"{file}.answer")
    try:
        got = (_one if job["what"] == "print" else _through)(job, began, say)
    except (Exception, SystemExit) as e:
        plain = isinstance(e, SystemExit) or type(e).__name__ == "Wrong"      # the machine says in plain words what is wrong. For everything else the way to it is needed
        got = dict(did="failed", wrong=str(e) if plain else f"{type(e).__name__}: {e}", way="" if plain else traceback.format_exc())
    say(**got, held=held())
    sys.stdout.flush()


# -------------------------------------------------------------------- the program that waits and counts
_told = set()                                                  # films of which a program has said already that their storyboards are newer than the table


def _begin(desk, job, place=True):
    """Starts this file as a program of its own. place: it may use the place in the queue that we have ourselves. -> (the program, the file of its answer)"""
    file = Path(desk) / f"{time.monotonic_ns()}"
    file.write_bytes(pickle.dumps({**job, "quiet": job["home"] in _told}))
    _told.add(job["home"])
    env = {k: v for k, v in os.environ.items() if place or k != "STAGE_TURN"}
    env.setdefault("MallocLargeCache", "0")                    # a Mac keeps every large picture otherwise (right_python.py)
    alone = dict(creationflags=subprocess.CREATE_NEW_PROCESS_GROUP) if os.name == "nt" else dict(start_new_session=True)      # Ctrl-C reaches only this program, and it decides
    return subprocess.Popen([sys.executable, "-B", str(HERE), str(file), job["home"]], stdin=subprocess.PIPE, env=env, **alone), Path(f"{file}.answer")      # the drawing kit finds the look of the film by the folder in the command


def _end(p):
    """Ends a program that we have started. Its line is cut, and it ends by itself (_child)."""
    p.stdin.close()
    try:
        p.wait(5)
    except subprocess.TimeoutExpired:
        p.kill()
        p.wait()


def _answer(file):
    try:
        return pickle.loads(file.read_bytes())                 # our own file, in a folder that only we can read
    except (OSError, EOFError, pickle.UnpicklingError):
        return {}


def through(home, what, names=(), wide=None, out=None):
    """The same work for one shot after the other ("look" or "check"), without ever holding a whole film. -> (the width, [(name of the shot, answer), ...])"""
    from .drawing import Wrong
    lost, answers, job = 0, [], dict(what=what, home=str(Path(home).resolve()), out=str(out) if out else None, names=list(names), wide=wide, left=[], state=None, keep=KEEP)
    with tempfile.TemporaryDirectory(prefix="cel-press-") as desk:
        while True:
            p, file = _begin(desk, job)
            try:
                code = p.wait()
            finally:
                p.stdin.close()
            got = _answer(file)
            if "answers" not in got:
                if got.get("way"):
                    print(got["way"], file=sys.stderr)
                if "wrong" in got:
                    raise Wrong(got["wrong"])
                lost += 1
                if lost == TIMES:
                    raise RuntimeError(f"the program that goes through the shots was ended by the system {lost} times ({code}), most often for want of memory. It stood at {(job['left'] or ['the first shot'])[0]}")
                continue
            lost, answers = 0, answers + got["answers"]
            job.update(state=got["state"], left=got["left"], wide=got["wide"])
            if not got["left"]:
                return got["wide"], answers
            _turn().next_please()


def clock(seconds):
    return f"{seconds:.0f} s" if seconds < 90 else f"{seconds / 60:.0f} min"


def print_shots(home, names=(), wide=None, out=None, again=False, hands=1, room=ROOM, memory=MEMORY, patience=PATIENCE, only_say=False, final=False):
    """Prints what is old, and says every shot as soon as it is finished. final: a stand-in in one of the shots stops it before it begins.
    -> {"wide":, "rows": [(name, {"n", "why", "lacks"})], "printed": [names], "failed": {name: why}, "left": [names], "stopped": why it ended before everything was printed, or None,
        "held": bytes of the largest program}"""
    home = Path(home).resolve()
    out = Path(out).resolve() if out else home / "out"
    wide, rows = through(home, "look", names, wide, out)
    rows, n = dict(rows), len(rows)
    old = [k for k, q in rows.items() if q["why"] or again]
    done = dict(wide=wide, rows=list(rows.items()), printed=[], failed={}, left=old, stopped=None, held=0)
    if only_say or not old:
        return done
    if final:
        from .film import Wrong, not_final
        if lost := not_final((k, q["lacks"]) for k, q in rows.items()):
            raise Wrong(f"this will not be the final film. {'; '.join(lost[:8])}{' ...' if len(lost) > 8 else ''}")
    todo = sorted(old, key=lambda k: rows[k]["why"] != NEVER)   # what nobody has seen yet comes first, the rest in the order of the film
    strip = lambda k: out / "strips" / f"{k}_{wide}.mp4"
    strip("").parent.mkdir(parents=True, exist_ok=True)
    pictures, said, tries, count, kids, wish = sum(rows[k]["n"] for k in todo), set(), {}, {}, {}, []
    print(f"   {len(todo)} of {n} shots are old, {pictures} pictures" + (f", {hands} shots at once" if hands > 1 else ""), flush=True)

    def once(what, text):
        if what not in said:
            said.add(what)
            print(f"   {text}", flush=True)

    def stop(*_):
        wish.append(1)
        if len(wish) > 1:
            raise KeyboardInterrupt
        os.write(1, b"   No new shot begins, and those at work are finished. Once more: it ends at once\n")
    before = {s: signal.signal(s, stop) for s in (signal.SIGINT, signal.SIGTERM)} if threading.current_thread() is threading.main_thread() else {}
    since, spent, painted = time.time(), 0., 0
    try:
        with tempfile.TemporaryDirectory(prefix="cel-press-") as desk:
            while kids or todo and not wish:
                # ---- who has finished?
                for hand, (name, p, file, t) in list(kids.items()):
                    if p.poll() is None:
                        continue
                    del kids[hand]
                    p.stdin.close()
                    got, since = _answer(file), time.time()
                    done["held"] = max(done["held"], got.get("held", 0))
                    did, why = got.get("did"), got.get("why") or got.get("wrong", "")
                    did = "printed" if did == "right" and name in tries else did      # it was changed and changed back
                    full = did == "failed" and free_disk(out) / 1e9 < room
                    if did == "taken":
                        todo.append(name)
                    elif did == "printed" or did == "right":
                        done["left"].remove(name)
                        done["printed"] += [name] if did == "printed" else []
                        spent, painted = spent + time.time() - t, painted + rows[name]["n"]
                        rest = sum(rows[k]["n"] for k in done["left"])
                        go = f"   about {clock(spent / painted * rest / hands)} to go" if rest else ""
                        print(f"   {name}  {rows[name]['n']} pictures, " + (f"printed in {clock(time.time() - t)} ({why or tries[name]})" if did == "printed" else "was printed by another program") + go, flush=True)
                    elif did == "failed" and not full:
                        done["failed"][name] = why
                        print(got["way"] + f"LOOK shot {name} cannot be printed: {why}", flush=True)
                    else:                                      # "again", or a full disk, or no answer because the system has ended it
                        count[name] = count.get(name, 0) + 1
                        why = f"changed in the meantime: {why}" if did == "again" else "the disk ran full while it was painted" if full else f"the system has ended its program ({p.returncode}), most often for want of memory"
                        hands = hands if did == "again" else max(1, hands - 1)
                        tries[name] = why
                        if count[name] < TIMES:
                            todo.insert(0, name)
                            print(f"   {name}  once more: {why}", flush=True)
                        else:
                            done["failed"][name] = why
                            print(f"LOOK shot {name} was begun {TIMES} times and is not right yet: {why}", flush=True)
                # ---- who can begin?
                while todo and len(kids) < hands and not wish:
                    name = next((k for k in todo if _free(strip(k))), None)
                    if name is None:
                        if not kids:
                            once("others", f"{', '.join(todo)}: another program is at it. This one waits until it has finished")
                        break
                    if lack := lacking(out, room, memory * (1 + sum(time.time() - q[3] < 10 for q in kids.values()))):      # who has just begun has not taken its memory yet
                        if not kids:
                            once("room", f"it waits: {lack}. It goes on by itself when there is room")
                            if time.time() - since > patience * 60:
                                done["stopped"] = lack
                                return done
                            _turn().next_please()              # it may have a place in the queue itself (wait_turn.py). Whoever needs less room goes first
                        break
                    if not kids:
                        _turn().next_please()
                    since = time.time()
                    said.discard("room")
                    hand = next(i for i in range(hands) if i not in kids)
                    todo.remove(name)
                    kids[hand] = name, *_begin(desk, dict(what="print", home=str(home), out=str(out), shot=name, wide=wide, again=again), hand == 0), time.time()
                # ---- one of the others still stands in the queue, and the hand with our own place has nothing to do
                if not todo and kids and 0 not in kids:
                    waits = next((h for h, q in kids.items() if q[1].poll() is None and time.time() - q[3] > 2 and not _answer(q[2])), None)
                    if waits is not None:
                        name, p = kids.pop(waits)[:2]
                        _end(p)
                        todo.append(name)
                        continue
                time.sleep(1 if todo and len(kids) < hands else .1)      # a hand waits for room or for another program: asking once a second is enough
    except KeyboardInterrupt:
        wish.append(1)
    finally:
        for name, p, *_ in kids.values():
            _end(p)
        for s, f in before.items():
            signal.signal(s, f)
    if wish and done["left"]:
        done["stopped"] = "you have stopped it"
    return done


if __name__ == "__main__":
    sys.path[0] = str(HERE.parents[1])                         # so this is night.press, and nothing in this folder hides a file of Python
    from night import press
    press._child(sys.argv[1])
