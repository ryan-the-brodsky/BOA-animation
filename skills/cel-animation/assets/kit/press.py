"""The press: prints the film at full size in short strips, and joins them.

    python press.py list                      what is printed, what is missing or out of date
    python press.py print [hands=3] [w=1920] [only=sprout]      print what is needed, several strips at once. Ctrl-C stops it; the same command goes on where it stopped
    python press.py join film.mp4 [w=1920]    put the strips together with the sound, and count the frames of the result

A strip is 48 frames or less of one shot. While it is printed, the press notes which functions of the kit it really used. After a change it prints only the strips
that used the changed function (or a constant that function names). Comments do not count as changes.
The strips lie in the folder strips/, one folder for each size and look. The press does not start when the disk is nearly full."""
import ast
import hashlib
import json
import os
import shutil
import signal
import subprocess
import sys
import time
from functools import lru_cache
from pathlib import Path
import film
import style

HERE = Path(__file__).resolve().parent
RUN = 48                                                      # frames in a strip
ROOM = 3e9                                                    # bytes that have to be free on the disk


# ------------------------------------------------------------------ which functions did a strip use?
USED = set()


def _note(code, _offset):
    if code.co_filename.startswith(str(HERE)):
        USED.add((str(Path(code.co_filename).relative_to(HERE)), code.co_qualname.split(".<locals>")[0]))
    return sys.monitoring.DISABLE                             # one note for each function is enough, so this costs nothing


def _listen():
    m = sys.monitoring
    if m.get_tool(3) is None:
        m.use_tool_id(3, "press")
        m.register_callback(3, m.events.PY_START, _note)
    USED.clear()
    m.set_events(3, m.events.PY_START)
    m.restart_events()


@lru_cache(None)
def _parts(path, _stamp):
    """A file taken apart: {function or constant: (its code, the names in it)}, and the loose lines that run when it is read."""
    parts, loose = {}, []

    def add(name, node):
        for n in ast.walk(node):                              # texts that only explain are not code, and neither is the title of a shot
            if isinstance(n, ast.FunctionDef):
                n.decorator_list = []
            if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.body and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant):
                n.body = n.body[1:] or [ast.Pass()]
        text = ast.dump(node)
        names = {n.id for n in ast.walk(node) if isinstance(n, ast.Name)} | {n.attr for n in ast.walk(node) if isinstance(n, ast.Attribute)}
        old = parts.get(name, ("", set()))
        parts[name] = old[0] + text, old[1] | names
    for n in ast.parse(Path(path).read_text()).body:
        if isinstance(n, ast.FunctionDef):
            add(n.name, n)
        elif isinstance(n, ast.ClassDef):
            for q in n.body:
                add(f"{n.name}.{q.name}" if isinstance(q, ast.FunctionDef) else f"{n.name}.", q)
        elif isinstance(n, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            for t in n.targets if isinstance(n, ast.Assign) else [n.target]:
                for q in ast.walk(t):
                    if isinstance(q, ast.Name):
                        add("=" + q.id, n)
        elif not (isinstance(n, (ast.Import, ast.ImportFrom)) or isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant) or isinstance(n, ast.If) and "__name__" in ast.dump(n.test)):
            loose.append(ast.dump(n))
    return parts, loose


def _imports(path):
    """The files of the kit that a file reads from."""
    out = set()
    for n in ast.walk(ast.parse(path.read_text())):
        for m in [n.module] if isinstance(n, ast.ImportFrom) else [a.name for a in n.names] if isinstance(n, ast.Import) else []:
            out |= {str(q.relative_to(HERE)) for q in (HERE / f"{m}.py", HERE / "shots" / f"{m}.py") if q.exists()}
    return out


def signature(used, size):
    """One number for all code that a strip depends on: the functions it ran, the constants they name, and whatever makes those constants."""
    files, more = set(), {f for f, _ in used}
    if any(not (HERE / f).exists() for f in more):
        return "gone"
    while more:
        files |= more
        more = {g for f in more for g in _imports(HERE / f)} - files
    files = sorted(files)
    got = {f: _parts(str(HERE / f), (HERE / f).stat().st_mtime_ns) for f in files}
    todo, seen, text = [(*u, False) for u in used if not u[1].endswith(("<module>", "<lambda>"))], set(), []
    while todo:
        f, q, made = u = todo.pop()                           # made: it runs while the file is read, to make a constant. The press cannot see that, so it follows the names
        if u in seen or q not in got[f][0]:
            continue
        seen.add(u)
        code, names = got[f][0][q]
        text.append(f"{f} {q} {code}")
        names = names | ({q.split(".")[0]} if "." in q else set())
        for g in files:
            have = got[g][0]
            todo += [(g, "=" + n, True) for n in names if "=" + n in have] + [(g, n + ".", made) for n in names if n + "." in have]
            if made:
                todo += [(g, m, True) for m in have if m.split(".")[0] in names]
    missing = [u for u in used if "<" not in u[1] and u[1] not in got[u[0]][0]]
    loose = [f"{f} {t}" for f in files for t in got[f][1]]
    return hashlib.sha1("\n".join(sorted(set(text)) + loose + [repr(sorted(missing)), repr(size), style.S.stamp()]).encode()).hexdigest()


# ------------------------------------------------------------------ strips
def pieces():
    """[(shot, first frame, stop, name of the strip)] for the whole film."""
    return [(s, a, min(a + RUN, s.n), f"{s.name}-{a:04d}-{min(a + RUN, s.n):04d}") for s in film.order() for a in range(0, s.n, RUN)]


def folder(w):
    """Where the strips of this size and this look lie, so that a small test never overwrites the large print."""
    return HERE / "strips" / f"{w}-{style.S.name}"


def status(w):
    """[(piece, is it up to date?)]"""
    out, OUT = [], folder(w)
    for p in pieces():
        q = OUT / (p[3] + ".json")
        ok = q.exists() and (OUT / (p[3] + ".mp4")).exists()
        if ok:
            d = json.loads(q.read_text())
            ok = d["signature"] == signature([tuple(u) for u in d["used"]], [w, p[0].name, p[1], p[2]])
        out.append((p, ok))
    return out


def ffmpeg(name="ffmpeg"):
    """Where the program is. Says so clearly if it is not there."""
    f = shutil.which(name)
    if not f:
        raise SystemExit(f"{name} is not installed (https://ffmpeg.org)")
    return f


def print_strip(piece, w):
    """Draw one strip and write it down with the list of what it used."""
    s, a, b, name = piece
    h = round(w * style.FIELD[1] / style.FIELD[0] / 2) * 2
    OUT = folder(w)
    tmp = OUT / f"{name}.{os.getpid()}.tmp.mp4"
    _listen()
    enc = subprocess.Popen([ffmpeg(), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(style.FPS), "-i", "-", "-vf",
                            "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709",
                            "-c:v", "libx264", "-crf", "15", "-preset", "fast", "-threads", "2", "-g", "48", "-bf", "2", "-video_track_timescale", "24000", str(tmp)],
                           stdin=subprocess.PIPE, start_new_session=True)
    try:
        for f in range(a, b):
            rgb, holes, _ = film.frame(s, f, w)
            if holes:
                raise RuntimeError(f"{s.name} frame {f} is not painted everywhere")
            enc.stdin.write(rgb.tobytes())
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError("ffmpeg could not write " + str(tmp))
        used = sorted(USED)
        tmp.rename(OUT / (name + ".mp4"))
        (OUT / (name + ".json")).write_text(json.dumps(dict(signature=signature(used, [w, s.name, a, b]), used=used)))
    finally:
        if enc.poll() is None:
            enc.kill()
        tmp.unlink(missing_ok=True)


def room(need=ROOM):
    """Refuse to go on when the disk is nearly full."""
    free = shutil.disk_usage(HERE).free
    if free < need:
        raise SystemExit(f"only {free / 1e9:.1f} GB free on this disk; the press wants {need / 1e9:.1f} GB (ROOM in press.py)")


def print_all(w=1920, hands=3, only=None):
    """Print every strip that is missing or out of date. Each strip is drawn by a process of its own."""
    room()
    OUT = folder(w)
    OUT.mkdir(parents=True, exist_ok=True)
    for p in OUT.glob("*.tmp.mp4"):
        if not _alive(int(p.name.split(".")[-3])):
            p.unlink()                                        # left behind by a press that was stopped
    todo = [p for p, ok in status(w) if not ok and (not only or p[0].name == only)]
    print(f"{len(todo)} strips to print, {sum(p[2] - p[1] for p in todo)} frames", flush=True)
    kids, bad, done, t0 = {}, [], 0, time.time()
    for s in (signal.SIGINT, signal.SIGTERM):                 # also when it runs in the background
        signal.signal(s, _stop)
    try:
        while todo or kids:
            while todo and len(kids) < hands:
                room()
                piece = todo.pop(0)
                pid = os.fork()
                if not pid:
                    code = 1
                    try:
                        print_strip(piece, w)
                        code = 0
                    except KeyboardInterrupt:
                        pass
                    except BaseException as e:
                        print(f"FAILED {piece[3]}: {type(e).__name__}: {e}", flush=True)
                    finally:
                        os._exit(code)
                kids[pid] = piece
            pid, code = os.wait()
            piece = kids.pop(pid)
            done += 1
            if code:
                bad.append(piece[3])
            else:
                left = (time.time() - t0) / done * (len(todo) + len(kids))
                print(f"  {piece[3]}  printed, about {left / 60:.1f} min to go", flush=True)
    except (KeyboardInterrupt, SystemExit) as e:
        for k in kids:
            if _alive(k):
                os.kill(k, signal.SIGTERM)
        for k in kids:
            try:
                os.waitpid(k, 0)
            except ChildProcessError:
                pass
        raise SystemExit(str(e) or "stopped. Run the same command again to go on")
    if bad:
        print("not printed:", ", ".join(bad))
    return len(bad)


def _stop(*_):
    signal.signal(signal.SIGINT, signal.SIG_IGN)              # one wish to stop is enough
    raise KeyboardInterrupt


def _alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def join(out, w=1920):
    """Put all strips together with the sound. The result has exactly as many frames as the film."""
    out = Path(out).resolve()
    late = [p[3] for p, ok in status(w) if not ok]
    if late:
        raise SystemExit(f"{len(late)} strips are missing or out of date ({', '.join(late[:4])} …). First: python press.py print w={w}")
    OUT = folder(w)
    room(3e8 + 1.1 * sum((OUT / (p[3] + ".mp4")).stat().st_size for p in pieces()))      # the film is as large as its strips
    t, rows = 0, ["ffconcat version 1.0"]
    for s, a, b, name in pieces():
        q = lambda n: round(n * 1e6 / style.FPS)
        path = str(OUT / (name + ".mp4")).replace("'", "'\\''")
        rows += [f"file '{path}'", f"duration {(q(t + b - a) - q(t)) / 1e6:.6f}"]
        t += b - a
    lst, wav = OUT / "join.txt", OUT / "sound.wav"
    lst.write_text("\n".join(rows) + "\n")
    import sound
    has = sound.write(wav)
    subprocess.run([ffmpeg(), "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), *(["-i", str(wav), "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "192k"] if has else []),
                    "-c:v", "copy", "-video_track_timescale", "24000", "-movflags", "+faststart", str(out)], check=True)
    lst.unlink()
    r = subprocess.run([ffmpeg("ffprobe"), "-v", "error", "-select_streams", "v:0", "-count_frames", "-show_entries", "stream=nb_read_frames,width,height,color_space,color_range,avg_frame_rate",
                        "-of", "json", str(out)], capture_output=True, text=True, check=True)
    v = json.loads(r.stdout)["streams"][0]
    n = int(v["nb_read_frames"])
    if n != t or v.get("color_space") != "bt709" or v.get("color_range") != "tv":
        raise SystemExit(f"{out} is wrong: {n} frames instead of {t}, colour {v.get('color_space')} {v.get('color_range')}")
    print(f"{out}  {v['width']}x{v['height']}, {n} frames ({n / style.FPS:.2f} s), {'with' if has else 'without'} sound, {out.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    a = [v for v in sys.argv[1:] if "=" not in v]
    opt = dict(v.split("=") for v in sys.argv[1:] if "=" in v)
    w = int(opt.get("w", 1920))
    if not a or a[0] not in ("list", "print", "join") or a[0] == "join" and len(a) < 2:
        raise SystemExit(__doc__)
    if a[0] == "list":
        r = status(w)
        for p, ok in r:
            print(f"  {'printed ' if ok else 'TO PRINT'}  {p[3]}")
        print(f"{sum(ok for _, ok in r)} of {len(r)} strips are up to date at {w} wide")
    elif a[0] == "print":
        raise SystemExit(print_all(w, int(opt.get("hands", 3)), opt.get("only")))
    else:
        join(a[1], w)
