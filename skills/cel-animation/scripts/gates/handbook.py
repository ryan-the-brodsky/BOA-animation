"""bible.py lint: is anything typed twice, missing or too long in the cards of the people and places? Only if the film has a bible."""
import subprocess
import sys
from pathlib import Path


def look(m, P):
    B = [m.home / "bible"] if (m.home / "bible" / "film.md").is_file() else []
    if not B:
        return {}
    r = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve().parents[1] / "bible.py"), "lint", "--bible", str(B[0])], capture_output=True, text=True, cwd=m.home)
    if r.returncode > 1:
        raise RuntimeError((r.stdout + r.stderr).strip()[-300:])
    bad = [x.strip() for x in r.stdout.splitlines() if x.startswith("  ")]
    return {p.key: {"weight": 2, "say": "The bible: " + "; ".join(bad), "units": ["the bible"], "shots": []} for p in P} if r.returncode else {}
