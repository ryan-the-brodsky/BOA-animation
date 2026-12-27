"""Every program calls this first: is this the Python that has the packages? If not, it goes on by itself with the one that
`start.py machine setup FILM` has made (FILM/.venv). It looks beside the files it was called with, and in the folder where you stand."""
import importlib.util, os, subprocess, sys
from pathlib import Path

NEEDS = {"numpy": "numpy", "skia": "skia-python", "cv2": "opencv-python-headless", "scipy": "scipy"}


def missing():
    return [pip for name, pip in NEEDS.items() if importlib.util.find_spec(name) is None]


def inside(folder):
    """The Python of a .venv in this folder, or None."""
    return next((p for p in (Path(folder) / ".venv" / "bin" / "python", Path(folder) / ".venv" / "Scripts" / "python.exe") if p.exists()), None)


def complete(python):
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    return subprocess.run([str(python), "-c", "import " + ", ".join(NEEDS)], capture_output=True, env=env).returncode == 0


def others():
    seen = set()
    for a in [*sys.argv[1:], "."]:
        p = Path(a).absolute() if len(a) < 1000 and "\n" not in a else None
        if p is None or not (p.exists() or p.parent.exists()): continue
        for f in (p, *p.parents):
            if f not in seen:
                seen.add(f)
                if (q := inside(f)): yield q
    for f in sorted(Path(".").glob("*/.venv")):                # the film folder lies in the folder where you stand
        if (q := inside(f.parent)): yield q


def lean():
    """On a Mac the system keeps every large picture that a program has let go: a take of 82 drawings grew to 1.2 GB, with this switch it stays near half of that.
    The switch is only read when a program starts, so it starts again once."""
    if sys.platform != "darwin" or os.environ.get("MallocLargeCache") or not getattr(sys, "orig_argv", None) or not sys.argv[0] or not Path(sys.argv[0]).exists(): return
    sys.stdout.flush(); os.execve(sys.executable, [sys.executable, *sys.orig_argv[1:]], {**os.environ, "MallocLargeCache": "0"})


def one_thread():
    """The queue has found the computer full when this program was started (stage/turn.py). numpy reads that by itself, OpenCV has to be told from inside."""
    if os.environ.get("STAGE_ONE_THREAD"):
        import cv2
        cv2.setNumThreads(1)


def go(must=True):
    """must=False: this program can do a part of its work without the packages, so only look for a better Python."""
    if not missing(): lean(); return one_thread()
    if not os.environ.get("CEL_SECOND_PYTHON"):
        for q in others():
            if complete(q):
                env = {**{k: v for k, v in os.environ.items() if k != "PYTHONPATH"}, "CEL_SECOND_PYTHON": "1", "MallocLargeCache": "0"}
                sys.stdout.flush()
                if os.name == "nt": raise SystemExit(subprocess.run([str(q), "-B", *sys.argv], env=env).returncode)
                os.execve(str(q), [str(q), "-B", *sys.argv], env)
    if not must: return
    print(f"CANNOT RUN: this Python ({sys.version.split()[0]}) has no {', '.join(missing())}. One command brings them, once:\n  python3 {Path(__file__).resolve().parent / 'start.py'} machine setup FILM", file=sys.stderr)
    raise SystemExit(2)
