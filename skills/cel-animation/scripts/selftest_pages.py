#!/usr/bin/env python3
"""Reads the pages of this skill the way somebody follows them: does every link lead somewhere, is every page found, is SKILL.md short enough? One second.

  selftest_pages.py [WORD ...]      WORD: names from your own film or client that must not stand in the skill (they are not stored)
"""
import json
import re
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
LONGEST = {"SKILL.md": 1900, "styles/README.md": 1800, "0-elements.md": 1000, "1-cut.md": 1100, "2-state.md": 1000, "3-body.md": 1100, "4-movement.md": 1400, "5-place-and-light.md": 1000, "6-acting-and-voice.md": 1000, "7-print.md": 1000, "bodies-in-3d.md": 900, "places.md": 900, "numbers.md": 740, "sound.md": 1300, "outside-viewer.md": 600, "judging.md": 900, "look-study.md": 900, "critics.md": 1200, "one-night.md": 1200, "whole-film.md": 2100, "clean-up.md": 1050, "drawn-over.md": 800, "modes.md": 700, "living.md": 700}      # words
bad = []


def say(page, text):
    bad.append(f"{page}: {text}")


def styles(there, anchor, names):
    """The pages of the styles and of the kits that are plugins of their own (kits/ of the repository): links, files, paths of one computer, long dashes, and nothing of others."""
    n, home = 0, SKILL.parent.parent
    for p in [*sorted((SKILL / "styles").rglob("*")), *sorted((home / "kits").rglob("*"))]:
        page = str(p.relative_to(SKILL if SKILL in p.parents else home))
        if not p.is_file() or "__pycache__" in page or p.name == ".DS_Store":
            continue
        if p.suffix.lower() not in (".md", ".json", ".py", ".swift", ".svg"):
            say(page, "neither text nor code. Pictures, clips and sounds of others never go into a kit")
            continue
        t = p.read_text(encoding="utf-8")
        for w in [rf"(?i)\b{re.escape(w)}\b" for w in names] + [r"/Users/\w|/home/\w|[A-Z]:\\\w+\\", r"[\w.]+@[\w-]+\.\w+"]:
            if re.search(w, t):
                say(page, f"holds '{re.search(w, t).group(0)}': a private name, address or path")
        if p.suffix != ".md":
            continue
        n += 1
        if re.search("[\u2013\u2014]", t):
            say(page, "a long dash")
        own = [anchor(h) for h in re.findall(r"^#+ (.+)$", t, re.M)]
        for f in re.findall(r"\]\(([^)\s]+)\)", t):
            f, _, a = f.partition("#")
            if f.startswith("http"):
                continue
            if f and not (p.parent / f).exists():
                say(page, f"the link {f} leads nowhere")
            elif a and a not in (own if not f else [anchor(h) for h in re.findall(r"^#+ (.+)$", (p.parent / f).read_text(encoding="utf-8"), re.M)]):
                say(page, f"the link #{a} leads nowhere")
        for f in re.findall(r"`((?:references|assets|systems|styles)/[\w/.-]+\.\w+)", t):
            if f not in there and not (p.parent / f).exists():
                say(page, f"names the file '{f}', which does not exist")
        if page in LONGEST and len(t.split()) > LONGEST[page]:
            say(page, f"{len(t.split())} words, at most {LONGEST[page]}")
    return n


def main(names):
    pages = [SKILL / "SKILL.md", *sorted((SKILL / "systems").glob("*.md")), *sorted((SKILL / "references").glob("*.md"))]
    old = sorted((SKILL / "references" / "archive").glob("*.md"))      # history: only no names and no paths
    texts = {p.name: p.read_text(encoding="utf-8") for p in pages}
    others = [*(SKILL / "scripts").glob("*.*"), *(q for q in (SKILL / "scripts").glob("*/*") if q.suffix in (".md", ".py", ".json", ".txt")), *(SKILL / "assets").rglob("*.md"), *(SKILL / "assets").rglob("*.txt"), *(SKILL / "assets").rglob("*.py")]
    there = {str(q.relative_to(SKILL)) for q in SKILL.rglob("*") if q.is_file()}
    anchor = lambda h: re.sub(r"[^\w\- ]", "", h.lower()).strip().replace(" ", "-")
    heads = {n: re.findall(r"^#+ (.+)$", t, re.M) for n, t in texts.items()}
    commands = set(re.findall(r"^  filmcheck\.py (\w+)", (SKILL / "scripts" / "filmcheck.py").read_text(encoding="utf-8"), re.M))
    for n, t in texts.items():
        links = re.findall(r"\]\(#([^)]+)\)", t)
        for a in links:
            if a not in map(anchor, heads[n]):
                say(n, f"the link #{a} leads nowhere")
        if "\nContents:" in t:
            for h in re.findall(r"^## (.+)$", t, re.M):
                if anchor(h) not in links:
                    say(n, f"'{h}' is missing in the line of contents")
        for f in re.findall(r"`((?:references|scripts|assets|systems|styles)/[\w/.-]+\.\w+)", t):
            if f not in there and "ID" not in f:
                say(n, f"names the file '{f}', which does not exist")
        for f in re.findall(r"`([\w-]+\.md)`", t):
            if not any(q.endswith("/" + f) or q == f for q in there):
                say(n, f"names the page '{f}', which does not exist")
        folder = next(p for p in pages if p.name == n).parent
        for f in re.findall(r"!\[[^\]]*\]\(([^)#]+)\)", t):
            if not (folder / f).exists():
                say(n, f"shows the picture '{f}', which does not exist")
        for f, h in re.findall(r"`(?:references/)?([\w-]+\.md)`, \"([^\"]+)\"", t):
            if f in heads and not any(h.lower().rstrip(".") in x.lower() for x in heads[f]):
                say(n, f"{f} has no section '{h}'")
        for c in re.findall(r"filmcheck\.py (\w+)", t):
            if c not in commands:
                say(n, f"there is no 'filmcheck.py {c}'")
        if n in LONGEST and len(t.split()) > LONGEST[n]:
            say(n, f"{len(t.split())} words, at most {LONGEST[n]}")
        if n != "SKILL.md" and n not in texts["SKILL.md"] and not any(n in texts[m] for m in texts if (SKILL / "systems" / m).exists()):
            say(n, "is not named in SKILL.md or in a systems page, so nobody finds it")
    for part in re.findall(r"^\*\*On a film that this skill has not made\*\*.*$", texts["line.md"], re.M):      # what it promises there must be asked there
        for q in re.findall(r"`(\w+)`", part):
            f = SKILL / "assets" / "forms" / f"{q}.json"
            if f.exists() and json.loads(f.read_text(encoding="utf-8")).get("own films only"):
                say("line.md", f"promises the question '{q}' for any film, but it is only for films of this skill")
    for p in [*pages, *old, *others]:
        t = p.read_text(encoding="utf-8", errors="ignore")
        if p.suffix in (".md", ".txt") and re.search(r"/Users/\w|/home/\w|[A-Z]:\\\w+\\", t):
            say(p.name, "a path of one computer")
        if p in pages and re.search("[\u2013\u2014]", t):
            say(p.name, "a long dash")
        for w in names:
            if re.search(rf"(?i)\b{re.escape(w)}\b", t):
                say(p.name, f"the name '{w}'")
    kits = styles(there, anchor, names)
    print("\n".join(bad) or f"ALL GOOD: {len(pages)} pages and {kits} of the styles, " + ", ".join(f"{n} {len(texts[n].split())} words" for n in LONGEST if n in texts))
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
