#!/usr/bin/env python3
"""cel.py NAME ...: a program of this kit or of the main plugin by its name, for the film in FILM. FOLDER/cel calls it: cel cut list, cel neckfit -v, cel line round . free. The kit goes first: its living, stage and gate are meant, not the others."""
import os, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent / 'kit')); sys.dont_write_bytecode = True
import where


def find(name): S = where.skill() / 'scripts'; return next((f for f in (d / f'{name}.py' for d in (*map(Path, where.OURS), S, *(S / x for x in ('night', 'stage', 'places', 'soft', 'toon', 'stylekit')))) if f.is_file()), None)


if __name__ == '__main__':
    f = find(sys.argv[1]) if len(sys.argv) > 1 else None
    if f is None: sys.exit(print(f'cel PROGRAM ...: cut, gate, reel, sound, speech, wants, company, context, hand_over, line_state ... ({HERE}/README.md), and those of the main plugin: line, viewers, wait_turn ... ({where.skill()}/scripts/README.md)') or 2)
    os.execv(sys.executable, [sys.executable, '-B', str(f), *sys.argv[2:]])
