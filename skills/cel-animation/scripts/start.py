#!/usr/bin/env python3
"""Begin a film in an empty folder.

    start.py machine setup FOLDER   once: brings the packages into FOLDER/.venv (from the internet, about 250 MB). Every program finds them there by itself
    start.py machine            is everything here that the programs need? What is missing, and the command that brings it
    start.py film FOLDER "Title"    the folders of a film, with a filled-in storyboard to change, and FOLDER/cel: a short way to call every program
    start.py where FOLDER       what this film has already, and what comes next

Any Python 3 can run this file."""
import json, os, shutil, subprocess, sys
from pathlib import Path
import board, mode, right_python

HERE = Path(__file__).resolve().parent
CEL = """#!/bin/sh
# Every program of the skill, with the right Python: cel board check .   cel chart make charts/x.json   cel night sheet .
here=$(cd "$(dirname "$0")" && pwd)
skill="%s"
if [ ! -f "$skill/start.py" ]; then       # an update puts the skill into a new folder: take the newest copy there is
  c="${CLAUDE_CONFIG_DIR:-$HOME/.claude}" x="${CODEX_HOME:-$HOME/.codex}"
  new=$(ls -t "$c"/plugins/cache/*/*/*/skills/cel-animation/scripts/start.py "$x"/plugins/cache/*/*/*/skills/cel-animation/scripts/start.py "$c"/skills/cel-animation/scripts/start.py "$x"/skills/cel-animation/scripts/start.py "$HOME"/.agents/skills/cel-animation/scripts/start.py 2>/dev/null | head -1)
  [ -n "$new" ] || { echo "the cel-animation skill is no longer in $skill. Write its scripts folder into $0"; exit 2; }
  skill=${new%%/start.py}
fi
first="%s"                                # the Python that began this film
for python in "$here/.venv/bin/python" "$here/../.venv/bin/python" "$first"; do [ -x "$python" ] && break; done
libs="%s"                                 # where that first Python found its packages, if not in its own folder
[ -n "$libs" ] && [ "$python" = "$first" ] && export PYTHONPATH="$libs${PYTHONPATH:+:$PYTHONPATH}"
name=${1:-help}
[ $# -gt 0 ] && shift
file="$skill/$name.py"
for place in night stage places soft toon; do [ -f "$file" ] || file="$skill/$place/$name.py"; done
if [ ! -f "$file" ]; then
  echo "cel PROGRAM ...: board, chart, night, swarm, start, mode, highres, movement, filmcheck, natural, faults, places, soundkit, wait_turn ... (all: $skill/README.md)"
  exit 2
fi
exec "$python" -B "$file" "$@"
"""
CHECKERS = {"level": "light", "tokens": 300000, "effort": "medium", "model": "sonnet", "neck_effort": "low", "neck_model": "opus", "at_once": 5}      # how much the swarm may use (swarm.py, references/joint-swarm.md); the client decides
FOLDERS = ("boards", "cast", "charts", "stage", "takes", "places", "things", "people", "sounds")


def version(python):
    done = subprocess.run([python, "-c", "import sys; print(*sys.version_info[:2])"], capture_output=True, text=True)
    return tuple(int(x) for x in done.stdout.split()) if done.returncode == 0 else (0, 0)


def setup(folder):
    """One command: a Python of its own for the film, with the four packages. The newest Python is often too new for them, so the tried ones come first."""
    env = Path(folder).absolute() / ".venv"
    have = right_python.inside(env.parent)
    if have and right_python.complete(have):
        print(f"OK: {env} has everything already")
        return machine(have)
    if have is None and env.exists() and any(env.iterdir()):
        print(f"CANNOT RUN: {env} is there, but it is no Python folder. Give another FOLDER")
        return 2
    ways, seen = [], set()
    for name in ("python3.12", "python3.13", "python3.14", sys.executable, "python3"):
        q = shutil.which(name)
        if q and (v := version(q)) >= (3, 12) and v not in seen:
            seen.add(v); ways.append((f"Python {v[0]}.{v[1]}", [[q, "-m", "venv", "--clear", str(env)]], None))
    if (uv := shutil.which("uv")):
        ways.append(("uv, which brings its own Python 3.12", [[uv, "venv", "--clear", "--python", "3.12", str(env)]], uv))
    if not ways:
        print("CANNOT RUN: there is no Python 3.12 or newer. On a Mac: brew install python@3.12. On Linux: apt install python3.12 python3.12-venv")
        return 2
    env.parent.mkdir(parents=True, exist_ok=True)
    clean = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "VIRTUAL_ENV")}
    why = []
    for name, begin, uv in ways:
        print(f"{name}: loading {', '.join(right_python.NEEDS.values())} into {env}. This takes a minute or two", flush=True)
        done = subprocess.run(begin[0], capture_output=True, text=True, env=clean)
        if done.returncode == 0:
            python = str(right_python.inside(env.parent))
            bring = [uv, "pip", "install", "--quiet", "--only-binary", ":all:", "--python", python] if uv else [python, "-m", "pip", "install", "--quiet", "--disable-pip-version-check", "--only-binary", ":all:"]
            done = subprocess.run([*bring, *right_python.NEEDS.values()], capture_output=True, text=True, env=clean)
            if done.returncode == 0 and right_python.complete(python):
                print("OK: the packages are there. Every program of the skill finds them by itself, if you call it with this film or from its folder")
                return machine(python)
        why.append(f"  - {name}: " + ((done.stderr or done.stdout).strip().splitlines() or ["the packages do not start"])[-1][:300])
    print("\n".join(["CANNOT RUN: nothing worked. Is there internet?", *why]))
    return 2


def machine(python=None):
    """What the programs need, asked of the Python that will draw: the .venv if there is one."""
    bad = []
    if python is None and right_python.missing():
        python = next((q for q in right_python.others() if right_python.complete(q)), None)
    if python is None:
        miss = right_python.missing()
        if miss:
            bad.append(f"this Python has no {', '.join(miss)}. One command brings them, once:\n      python3 {HERE / 'start.py'} machine setup FOLDER        (FOLDER is your film folder)")
        elif sys.version_info < (3, 12):
            bad.append(f"this Python is {sys.version.split()[0]}, 3.12 or newer is needed: python3 {HERE / 'start.py'} machine setup FOLDER")
    for name in ("ffmpeg", "ffprobe"):
        if not (os.environ.get(name.upper()) or shutil.which(name)):
            bad.append(f"no {name}. On a Mac: brew install ffmpeg. On Linux: apt install ffmpeg")
    free = shutil.disk_usage(Path.cwd()).free / 1e9
    if free < 2:
        bad.append(f"only {free:.1f} GB of disk are free. A film of five minutes needs about 2")
    if not bad:                                                # the small C part is built here, once, for this processor
        built = subprocess.run([str(python or sys.executable), "-c", f"import sys; sys.path.insert(0, {str(HERE / 'stage')!r}); import fast; sys.exit(0 if fast.lib() else 1)"], capture_output=True, text=True)
        if built.returncode:
            bad.append("no C compiler. Finished drawings and places need one, once. On a Mac: xcode-select --install. On Linux: apt install gcc")
    print(f"{free:.1f} GB free, {os.cpu_count()} processors, Python {'.'.join(map(str, version(str(python or sys.executable))))} at {python or sys.executable}")
    for b in bad:
        print("  -", b)
    print("CANNOT RUN: repair these first" if bad else "OK")
    return 2 if bad else 0


def film(folder, title):
    f = Path(folder)
    if (f / "about.json").exists():
        print(f"{f} is a film already. start.py where {f}")
        return 1
    for name in FOLDERS:
        (f / name).mkdir(parents=True, exist_ok=True)
    (f / "about.json").write_text(json.dumps({"title": title, "voices": {}, "rooms": {}, "beds": [], "mode": "normal", "checkers": CHECKERS}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    done = subprocess.run([sys.executable, str(HERE / "board.py"), "new", "1-first", str(f)], capture_output=True, text=True)
    print((done.stdout + done.stderr).strip())
    (f / "cel").write_text(CEL % (HERE, sys.executable, os.environ.get("PYTHONPATH", "")), encoding="utf-8")
    (f / "cel").chmod(0o755)
    print(f"Call every program like this: {f}/cel board check {f}")
    if right_python.missing() and not (right_python.inside(f) or right_python.inside(f.absolute().parent)):
        print(f"FIRST the packages, once: python3 {HERE / 'start.py'} machine setup {f}")
    print(f"{f}: ready. Next: the people (cast/NAME.json, systems/3-body.md), then the storyboard (systems/1-cut.md)")
    return done.returncode


def where(folder):
    """The chain, link by link: what is there, and the first thing that is not."""
    f = Path(folder)
    if not (f / "about.json").exists():
        print(f'there is no film in {f}. start.py film {f} "Title"')
        return 2
    names = lambda d, *ends: sorted({p.name.split(".")[0] for e in ends for p in (f / d).glob("*" + e)})
    cast, boards, charts, places = names("cast", ".json"), names("boards", ".json"), names("charts", ".json"), names("places", ".py", ".json")
    takes, rough = [], []
    for c in charts:
        t, q = f / "takes" / f"{c}.json.gz", f / "charts" / f"{c}.json"
        if t.exists() and t.stat().st_mtime >= q.stat().st_mtime:
            takes.append(c)
        else:
            rough.append(c)
    ordered, used, late = set(), set(), []
    if (f / "film.json").exists():
        table = json.loads((f / "film.json").read_text(encoding="utf-8"))
        late = board.older(f, table)
        for s in table.get("shots", []):
            used.add(s.get("place"))
            ordered |= {p["take"] for p in s.get("people", []) if p.get("take")}
    movie = sorted((f / "out").glob("*.mp4")) if (f / "out").exists() else []
    print(f"people    {', '.join(cast) or '-'}\nboards    {', '.join(boards) or '-'}\nplaces    {', '.join(places) or '-'}\ncharts    {', '.join(charts) or '-'}")
    try:
        print(f"mode      {mode.of(f)[0]}   (mode.py {folder} says what that means)")
    except mode.Wrong as e:
        print(f"mode      LOOK: {e}")
    steps = [
        (not cast, "write cast/NAME.json for each person and look at a sheet of them (systems/3-body.md)"),
        (not boards, "write the storyboard: board.py new NAME FILM (systems/1-cut.md, 2-state.md)"),
        (not (f / "film.json").exists(), "board.py check FILM/boards/*.json, then board.py film FILM"),
        (bool(late), f"film.json is older than {', '.join(late)}: board.py film FILM"),
        (bool(used - set(places) - {None}), f"paint: {', '.join(sorted(x for x in used - set(places) if x))} (systems/5-place-and-light.md). Until then a grey place stands there"),
        (bool(ordered - set(charts)), f"charts are missing: {', '.join(sorted(ordered - set(charts)))} (systems/4-movement.md)"),
        (bool(rough), f"no drawing yet, or the chart is newer: {', '.join(rough)}. chart.py test, correct, then chart.py make"),
        (not movie, "night.py check FILM, night.py sheet FILM, night.py print FILM"),
        (True, "look at the printed film, two readers, repair, hand over (systems/7-print.md)")]
    print("next      " + next(t for yes, t in steps if yes))
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:2] == ["machine", "setup"] and len(a) <= 3:
        sys.exit(setup(a[2] if len(a) == 3 else "."))
    if a == ["machine"]:
        sys.exit(machine())
    if a[:1] == ["film"] and len(a) == 3:
        sys.exit(film(a[1], a[2]))
    if a[:1] == ["where"] and len(a) == 2:
        sys.exit(where(a[1]))
    print(__doc__)
