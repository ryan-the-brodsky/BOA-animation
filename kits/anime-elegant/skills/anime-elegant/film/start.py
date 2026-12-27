#!/usr/bin/env python3
"""start.py FOLDER "Title": a new film in this style. It lays a small example into the folder, six shots with a lady and a gentleman, to be changed until nothing of it is left:
a shot table, two people, a room painted from three sides, a script, a context, noises, and FOLDER/cel, a short way to every program of this kit and of the main plugin.

    FOLDER/cel cut look 102       one shot on a sheet, in seconds
    FOLDER/cel cut proof all      films it, 1280 x 720; the gate looks on

Any Python 3 can run this file. It says what is missing on this computer."""
import json, os, shutil, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent / 'kit')); sys.dont_write_bytecode = True
import where

CEL = """#!/bin/sh
# Every program with the right Python: cel cut list   cel cut proof all   cel gate film   cel line round . free
here=$(cd "$(dirname "$0")" && pwd)
kit="%s"
if [ ! -f "$kit/cel.py" ]; then           # an update puts the kit into a new folder: take the newest copy there is
  c="${CLAUDE_CONFIG_DIR:-$HOME/.claude}" x="${CODEX_HOME:-$HOME/.codex}"
  new=$(ls -t "$c"/plugins/cache/*/*/*/skills/anime-elegant/film/cel.py "$c"/skills/anime-elegant/film/cel.py "$x"/skills/anime-elegant/film/cel.py "$HOME"/.agents/skills/anime-elegant/film/cel.py 2>/dev/null | head -1)
  [ -n "$new" ] || { echo "the kit anime-elegant is no longer in $kit. Write its folder film into $0"; exit 2; }
  kit=${new%%/cel.py}
fi
first="%s"                                # the Python that began this film
for python in "$here/.venv/bin/python" "$here/../.venv/bin/python" "$first"; do [ -x "$python" ] && break; done
libs="%s"                                 # where that first Python found its packages, if not in its own folder
[ -n "$libs" ] && [ "$python" = "$first" ] && export PYTHONPATH="$libs${PYTHONPATH:+:$PYTHONPATH}"
FILM="$here" exec "$python" -B "$kit/cel.py" "$@"
"""
GUARD = {'watch': ['scene*.py', 'style.json', 'own.py', 'cast/**/*', 'places/**/*', 'sounds/**/*'], 'locked': ['reel make', 'reel.py make'], 'measure': 'sh ./cel line_state hook'}      # references/guard.md of the main skill
OFF = {'stands': 'this style rests: in real series nothing moves for 24 to 60 % of the time (profile.json, film.nothing); cel manner asks that of every joined film',
       'drawings': 'a body has 2 to 8 new drawings a second in this style (profile.json, film.drawings); cel manner asks that of every joined film',
       'staging': 'this style stands still on purpose: a drawing holds while only lips and lids move, so somebody who waits for nothing is no fault',
       'silentlips': 'the lips come from the sheet of the voices (C.lips), so nobody moves them without a line',
       'cuff': 'coats of about 1800 have turned-back cuffs with a seam, and this question names every one of them',
       'wholearms': 'armsseen asks the same about the whole picture and finds more', 'joined': 'armsseen asks the same about the whole picture and finds more'}      # questions of the line that do not fit this style, or that another one asks better. Take a row out of line.json, and it is asked again


def main(folder, title):
    d = Path(folder)
    if d.exists() and any(f for f in d.iterdir() if f.name != '.venv'): return print(f'CANNOT RUN: {d} is not empty. A new film wants a folder of its own') or 2
    skill = where.skill(); shutil.copytree(HERE / 'example', d, dirs_exist_ok=True, ignore=shutil.ignore_patterns('__pycache__', 'out'))
    write = lambda n, t: (d / n).write_text(t if isinstance(t, str) else json.dumps(t, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    write('about.json', {'title': title, 'style': str(HERE.parent), 'checkers': {'level': 'light', 'tokens': 300000, 'at_once': 3}, 'special': ['The style is quiet: a drawing stands while only lips and lids move. That is meant.']})
    write('line.json', {'guard': GUARD, 'off': OFF}); write('cel', CEL % (HERE, sys.executable, os.environ.get('PYTHONPATH', ''))); (d / 'cel').chmod(0o755)
    print(f'{d}: ready, with the main plugin {where.version()}'); sys.stdout.flush()
    if subprocess.run([sys.executable, '-B', str(skill / 'scripts/start.py'), 'machine'], cwd=d).returncode: print(f'FIRST what is missing. The packages, once: python3 {skill}/scripts/start.py machine setup {d}'); return 1
    print(f'Next: {d}/cel cut look 102, then {d}/cel cut proof all. How a film is made: {HERE}/README.md'); return 0


if __name__ == '__main__': sys.exit(main(*sys.argv[1:]) if len(sys.argv) == 3 else print(__doc__) or 2)
