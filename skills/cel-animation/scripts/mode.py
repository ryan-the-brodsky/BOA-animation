#!/usr/bin/env python3
"""How good must this film be now, and what may it cost? One word in its about.json. Page: references/modes.md

    mode.py FILM                the mode of this film, and what it means for it
    mode.py FILM sketch         story, cuts, staging, timing and voices in grey, 960 wide. Everything may change
    mode.py FILM normal         the usual way. A film without the word is normal
    mode.py FILM high-res       only in the copy that highres.py begin has made: your finished film is never drawn over

The table is assets/modes.json. A film overrules any field of it in its own about.json: "modes": {"normal": {"swarm": "normal", "helpers": {"claude": {"model": "opus"}}}}
Any Python 3 can run this file."""
import json
import sys
from pathlib import Path

TABLE = Path(__file__).resolve().parent.parent / "assets" / "modes.json"
USUAL, COPY = "normal", "highres.json"                         # the file that highres.py begin writes into the copy
SWARM, CRITICS = ("off", "light", "normal", "full"), ("off", "small", "medium", "large", "own")


class Wrong(Exception):
    """Something the caller has to put right: CANNOT RUN."""


def about(film):
    f = Path(film) / "about.json"
    try:
        a = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    except ValueError as e:
        raise Wrong(f"{f} cannot be read: {e}") from None
    if not isinstance(a, dict):
        raise Wrong(f"{f} must be a list of names and values in {{ }}")
    return a


def save(film, a):
    f = Path(film) / "about.json"
    new = f.with_name("about.json.new")
    new.write_text(json.dumps(a, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    new.replace(f)


def _over(base, own, where):
    """The film's own words on top of the table. An unknown name is a slip of the pen, so it is refused."""
    if not isinstance(own, dict):
        raise Wrong(f"about.json, {where}: here belongs a group in {{ }}, not {own!r}")
    out = dict(base)
    for k, v in own.items():
        if k not in base:
            raise Wrong(f"about.json, {where}: there is no {k!r}. There are: {', '.join(base)}")
        out[k] = _over(base[k], v, f"{where}, {k}") if isinstance(base[k], dict) else v
    return out


def of(film, word=None):
    """-> (the word, the table of this mode with the film's own changes, does the film say a word itself?). word: another mode than that of the film."""
    a, table = about(film), json.loads(TABLE.read_text(encoding="utf-8"))["modes"]
    said = a.get("mode")
    word = word or said or USUAL
    if word not in table:
        raise Wrong(f"there is no mode {word!r}. There are: {', '.join(table)}")
    t = _over(table, a.get("modes", {}), '"modes"')[word]
    if t["swarm"] not in SWARM or t["swarm_before_print"] not in SWARM:
        raise Wrong(f"{word}: the swarm is one of {', '.join(SWARM)}")
    if t["critics"] not in CRITICS:
        raise Wrong(f"{word}: the critics are one of {', '.join(CRITICS)}")
    if not isinstance(t["wide"], int) or t["wide"] < 160 or t["wide"] % 2:
        raise Wrong(f"{word}: \"wide\" is an even number of pixels, not {t['wide']!r}")
    return word, t, bool(said)


def wide(film, most):
    """How wide this film is printed. most: the width of its frame. A film that says no mode is printed as always."""
    word, t, said = of(film)
    return min(most, t["wide"]) if said else most


def critics(place):
    """The budget for the critics of the film in which this file lies. None: critics.json decides, as always (no film, no mode, or normal without words of its own)."""
    p = Path(place).resolve()
    home = next((d for d in (p, *p.parents) if (d / "about.json").is_file()), None)
    if home is None:
        return None
    word, t, said = of(home)
    return t["critics"] if said and (word != USUAL or "critics" in about(home).get("modes", {}).get(word, {})) else None


def write(film, word):
    """Puts the word into about.json, and the level of the swarm that belongs to it. -> lines to say"""
    level, a = of(film, word)[1]["swarm"], about(film)
    c = a.get("checkers") or {}
    old, a["mode"], a["checkers"] = c.get("level"), word, {**c, "level": level}
    save(film, a)
    return [f"The level of the swarm in about.json was {old}, now it is {level}. Do you want another one with this mode? \"modes\": {{\"{word}\": {{\"swarm\": \"{old}\"}}}}"] if old not in (None, level) else []


def show(film):
    word, t, said = of(film)
    a = about(film)
    print(f"{word}: {t['means']}" + ("" if said else "   (the film says no mode, so it is normal)"))
    for who, h in t["helpers"].items():
        print(f"  helpers  {who:7} {h['model'] or '-'}, effort {h['effort'] or '-'}   ({h['note']})")
    level = a.get("checkers", {}).get("level", t["swarm"])
    print(f"  swarm    {level} after every redraw, {t['swarm_before_print']} before a scene is printed" + ("" if level == t["swarm"] else f"   (about.json says {level} under \"checkers\", the mode says {t['swarm']})"))
    print(f"  critics  {t['critics']}\n  print    {t['wide']} wide" + ("   (never tested above 1920)" if t["wide"] > 1920 else ""))
    print(f"  may change  {', '.join(t['may_change'])}" + (f"\n  LOCKED      {', '.join(t['locked'])}" if t["locked"] else ""))
    print(f"  checks   {', '.join(t['checks'])}")
    if "modes" in a and word in a["modes"]:
        print(f"  this film has its own words for {', '.join(a['modes'][word])}")


def main(words):
    if len(words) not in (1, 2) or words[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if words and words[0] in ("-h", "--help") else 2
    film = Path(words[0]).resolve()
    try:
        if not (film / "about.json").exists():
            raise Wrong(f'there is no about.json in {film}, so this is no film folder. Begin one: start.py film {words[0]} "Title"')
        if len(words) == 2:
            of(film, words[1])
            if words[1] == "high-res" and not (film / COPY).exists():
                raise Wrong(f"high-res is never set in the film itself, because its drawings would be replaced. highres.py begin {words[0]} makes a copy beside it and sets the mode there")
            for line in write(film, words[1]):
                print(line)
        show(film)
        return 0
    except Wrong as e:
        print(f"CANNOT RUN: {e}")
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
