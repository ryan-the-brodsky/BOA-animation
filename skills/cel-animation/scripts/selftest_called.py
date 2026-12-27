#!/usr/bin/env python3
"""Is every program of this skill started by somebody? A tool that has to be discovered and remembered does not exist: who works on a film has other things in mind, and draws by hand what the tool would have drawn.
So each one is called by the line (assets/stations, assets/forms), by a hook, by another program, or it stands in an order or on the page of a role at the moment when it is needed. What only a page in references names is an orphan. One second."""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
BY_HAND = {                                                    # who works on the skill itself starts these, never somebody who makes a film
    "evals.py": "the exam of the checks, after every change of the skill",
    "neck_examples.py": "draws assets/neck-examples.jpg anew",
    "stage/make_body.py": "makes the body of the stage out of its source",
    "stage/make_blend.py": "makes the Blender file of the stage",
    "stage/types_sheet.py": "a sheet of all builds, looked at after a change of the bodies",
    "toon/thingsheet.py": "what it finds, gates/early_things.py asks by itself; the sheet is for the eye of whoever draws a thing",
}
bad = []


def ok(what, good, more=""):
    print(("ok    " if good else "WRONG ") + what + ("" if good else f"   {more}"), flush=True)
    good or bad.append(what)


def read(paths):
    return {p.relative_to(SKILL).as_posix(): p.read_text(encoding="utf-8") for p in paths if p.is_file() and "__pycache__" not in p.parts}


def orphans(programs, calls):
    """The programs that no other program imports or names, and that no table, order or page of a role names. calls: the texts of all these."""
    out = []
    for n in programs:
        stem = re.escape(Path(n).stem)
        here = re.compile(rf"(^|\n)\s*(from\s+[\w.]*\b{stem}\s+import|from\s+[\w.]*\s*import\s+[^\n#]*\b{stem}\b|import\s+[^\n#]*\b{stem}\b)|\b{stem}\.py\b|[\"']{stem}[\"':]")
        if not any(here.search(t) for m, t in calls.items() if m != f"scripts/{n}"):
            out.append(n)
    return out


P = read(HERE.rglob("*.py"))
P = {n: t for n, t in P.items() if not re.search(r"/(selftest|test_)|/__init__|/examples/|/test-film/", n)}
O = read([SKILL / "SKILL.md", *(SKILL / "systems").glob("*.md"), *(q for d in ("stations", "forms", "templates") for q in (SKILL / "assets" / d).rglob("*"))])
hooks = SKILL.parent.parent / "hooks"
O.update({q.name: q.read_text(encoding="utf-8") for q in hooks.glob("*") if q.is_file()} if hooks.is_dir() else {})
names = [n.removeprefix("scripts/") for n in P]
code = {n: re.sub(r'^\s*(#![^\n]*\n)?\s*"""(.|\n)*?"""', "", t) for n, t in P.items()}      # what one program says about another at its top starts nothing
lost = orphans(names, {**code, **O})
ok("every program is started by the line, a hook, another program, an order or the page of a role", set(lost) <= set(BY_HAND), sorted(set(lost) - set(BY_HAND)))
ok("the list of those that somebody starts by hand is not longer than it has to be", set(BY_HAND) <= set(lost), sorted(set(BY_HAND) - set(lost)))


def alone(folder, calls):
    """Does nobody outside a folder of programs name it, or one of them that stands nowhere else?"""
    inside = [Path(n).stem for n in names if n.startswith(folder + "/")]
    own = [q for q in inside if sum(Path(n).stem == q for n in names) == 1]
    r = re.compile(rf"\b{folder}/\w|[\"']{folder}[\"']|\bfrom\s+{folder}\b|\bimport\s+{folder}\b" + "".join(rf"|\b{q}\.py\b|\bimport\s+{q}\b" for q in own))
    return not any(r.search(t) for m, t in calls.items() if not m.startswith(f"scripts/{folder}/") and m != "scripts/start.py")


lonely = [f for f in sorted({Path(n).parts[0] for n in names if len(Path(n).parts) > 1}) if alone(f, {**code, **O})]
ok("no folder of programs lives for itself: somebody outside names it", not lonely, lonely)
ok("  and one that nobody names is found", alone("stylekit", {m: t for m, t in {**code, **O}.items() if m != "SKILL.md"}))
ok("a new tool that only a reference page names is an orphan", orphans(["newtool.py"], {**code, **O}) == ["newtool.py"])
ok("  and it is none as soon as the line knows it", orphans(["newtool.py"], {**code, **O, "assets/stations/99.json": '{"id": "newtool", "station": "motion"}'}) == [])
print("ALL GOOD" if not bad else f"WRONG: {len(bad)}: " + "; ".join(bad))
sys.exit(bool(bad))
