#!/usr/bin/env python3
"""A model of another maker watches the finished film as a film, moving and with its sound, and knows nothing about it. Nobody has to remember it: the gate "watched" (gates/watched.py) calls this for every
complete print, and what it says waits for your verdict beside the remarks of the other viewers. A film of 31 seconds took one call and a minute; it told the story right, twist and all, and named the hands first.

The switch stands in FILM/about.json. Pictures and sound of the film leave the computer, so somebody has to say who may have them:
  "watch": {"who": "gemini", "yes": "who allowed it, and when"}        from now on it watches every complete print by itself
  "watch": "no, and why"                                               nobody outside may see it, and nobody asks again

  watch.py FILM            watch now what has not been watched as it is now (the line does it by itself)
  watch.py FILM story      what it understood of the story, and the one thing it would repair
  watch.py FILM exam       says whether the critic can be reached, without sending anything

who: a critic of FILM/critics.json, or of assets/templates/critics.json, that has "clip" among its views and is called by a command. Ends with 0 = OK, 1 = LOOK, 2 = CANNOT RUN."""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
from material import Material, Wrong, read, sha, write

SECONDS = 45                                                   # one piece: in a long film it forgets the seconds
MOST, MINUTES = 12, 8                                          # remarks for each piece, as for every viewer; then a call is stopped
TEMPLATES = HERE.parent / "assets" / "templates"


def switch(home):
    """-> (name of the critic, "") or ("", why nobody watches) or (None, "") if nobody has decided yet"""
    w = (read(Path(home) / "about.json") or {}).get("watch")
    if isinstance(w, str) and len(w.split()) > 2 and w.strip().lower().startswith("no"):
        return "", w.strip()
    if isinstance(w, dict) and w.get("who") and len(str(w.get("yes", "")).split()) > 1:
        return str(w["who"]), ""
    return None, ""


def critic(home, name):
    """The critic of this name. That it may see the film stands in about.json, so it need not be switched on a second time in critics.json."""
    f = next((d / "critics.json" for d in (Path(home), *Path(home).resolve().parents) if (d / "critics.json").is_file()), TEMPLATES / "critics.json")
    c = next((c for c in (read(f) or {}).get("critics", ()) if c.get("name") == name), None) or next((c for c in read(TEMPLATES / "critics.json")["critics"] if c["name"] == name), None)
    if c is None or c.get("how") != "command" or "clip" not in c.get("views", ()):
        raise Wrong(f'about.json, "watch": {name!r} is no critic that can watch a clip. In {f.name} there can: ' + (", ".join(q["name"] for q in read(f)["critics"] if "clip" in q.get("views", ())) or "nobody"))
    return {**c, "on": True}


def due(M):
    """The parts of the newest complete print that this viewer has not seen as they are now: [[shot, ...]]"""
    import viewers
    B, now = viewers.book(M.home), viewers.prints(M)
    seen = {(s, p) for v in B["views"].values() if v.get("by") and v["answered"] for s, p in v["prints"].items()}
    out, part, t = [], [], 0.
    for s in M.shots():                                        # whole shots, together about as long as a viewer can keep the seconds apart
        if part and t + s["n"] / M.fps > SECONDS:
            out, part, t = [*out, part], [], 0.
        part, t = [*part, s], t + s["n"] / M.fps
    return [q for q in [*out, part] if q and any((s["shot"], now[s["shot"]]) not in seen for s in q)]


def asked(seconds, first):
    return (TEMPLATES / "task-watch.txt").read_text(encoding="utf-8").replace("[LENGTH]", f"{seconds:.0f}").replace("[MOST]", str(MOST)) \
        .replace("[WHERE]", "It is the whole film." if first is None else "It is cut out of a longer film, so it may begin and end in the middle of something.")


def heard(text, S, fps):
    """The answer of the critic -> the form of every other viewer (viewers.answer). Seconds become pictures of the film."""
    a = json.loads(text[text.index("{"):text.rindex("}") + 1])
    if not isinstance(a.get("bothers"), list):
        raise ValueError('"bothers" is missing')
    first, end, out = S[0]["first"], S[-1]["first"] + S[-1]["n"] - 1, []
    second = lambda v: next((60 * int(m[1] or 0) + float(m[2]) for m in [re.search(r"(?:(\d+):)?(\d+(?:\.\d+)?)", str(v))] if m), None)
    for b in a["bothers"][:MOST]:
        t = [second(b.get(k)) for k in ("from", "to")] if isinstance(b, dict) else [None, None]
        if t[0] is None or not str(b.get("seen", "")).strip():
            continue                                           # a remark without a second is worth nothing
        x, y = (min(end, max(first, first + round(v * fps))) for v in (t[0], max(t[0], t[1] if t[1] is not None else t[0])))
        shot = next(s["shot"] for s in reversed(S) if s["first"] <= x)
        out.append({"shot": shot, "pictures": f"{x}-{y}", "seen": ("SOUND: " if str(b.get("sense", "")).lower().startswith("s") else "") + str(b["seen"]), "why": b.get("why", ""), "cure": b.get("cure", ""),
                    "how_much": b.get("how_much", 2), "sure": b.get("sure", 2)})
    return {"bothers": out, **{k: str(a.get(k, "")) for k in ("story", "unclear", "one")}}


def run(M, name):
    """Lets the critic watch what is due. -> (how many parts it has watched, what went wrong)"""
    import critics
    import filmcheck
    import line
    import outside
    import viewers
    c, film = critic(M.home, name), viewers.movie(M)
    Q, whole = due(M), M.shots()
    if not Q:
        return 0, ""
    d, B, now, src, mark = viewers.folder(M.home), viewers.book(M.home), viewers.prints(M), filmcheck.Source(film), line.file_mark(M, film)
    fps, jobs = float(src.fps), []
    for q in Q:
        n = f"{name}-{q[0]['shot']}-{sha(mark, [now[s['shot']] for s in q])[:6]}"
        w = d / "outside" / n
        w.mkdir(parents=True, exist_ok=True)
        a, z = q[0]["first"], q[-1]["first"] + q[-1]["n"]
        if not (w / "film.mp4").is_file():
            outside.cut(src, a, z, w / "film.mp4")
        (w / "sent.txt").write_text((c["say"] + "\n\n" if c.get("say") else "") + asked((z - a) / fps, None if len(q) == len(whole) else a), encoding="utf-8")
        jobs.append((n, q, w))
    ok, why = critics.there(c)
    if not ok:
        return 0, why

    def one(job):
        n, q, w = job
        text, wrong = critics.call(c, w / "sent.txt", [w / "film.mp4"], w, w / "raw.txt", 60 * min(MINUTES, c.get("minutes", MINUTES)))
        (w / "said.txt").write_text(text, encoding="utf-8")
        if wrong:
            return n, q, None, wrong
        try:
            return n, q, heard(text, q, fps), ""
        except (ValueError, KeyError, IndexError, StopIteration) as e:
            return n, q, None, f"its answer cannot be read ({e}): {w / 'said.txt'}"
    with ThreadPoolExecutor(max(1, int(c.get("at_once", 2)))) as pool:
        got = list(pool.map(one, jobs))
    B["movie"], good = str(film), 0
    for n, q, a, wrong in got:
        if a is None:
            continue
        write(d / "answers" / f"{n}.json", a)
        B["views"][n] = {"round": 1, "shots": [s["shot"] for s in q], "prints": {s["shot"]: now[s["shot"]] for s in q}, "film": mark, "made": time.strftime("%Y-%m-%d %H:%M"), "answered": "", "by": name}
        good += 1
    write(d / "book.json", B, indent=0)
    viewers.take(M)
    return good, "; ".join(f"{n}: {wrong}" for n, _, a, wrong in got if a is None)


def gate(M):
    """The result for the line: gates/watched.py."""
    import viewers
    name, no = switch(M.home)
    if name is None:
        return {"weight": 1, "say": 'Nobody has decided whether a model of another maker may watch this film. It sees it moving and hears it, which no checker here can. Ask the client, then write into about.json: "watch": {"who": "gemini", "yes": "who allowed it, and when"} '
                                    'or "watch": "no, and why". After a yes it watches every complete print by itself'}
    if not name:
        return {"weight": 0, "say": ""}
    good, wrong = run(M, name)
    B = viewers.book(M.home)
    mine, V = [n for n, v in B["views"].items() if v.get("by") == name and v["answered"]], viewers.verdicts(M, B)
    left = [k for k, q in B["claims"].items() if q["view"] in mine and not V[k] and k in {p.key for p in viewers.pieces(M)}]
    if wrong:
        return {"weight": 1, "open": f"{name} has not watched all of the film: {wrong}. The next round asks again", "say": f"{name} has not watched all of the film: {wrong}"}
    return {"weight": 0, "say": "", "numbers": {"parts": len(mine), "remarks that wait": len(left)}}


def story(M):
    import viewers
    d = viewers.folder(M.home)
    for n, v in viewers.book(M.home)["views"].items():
        if v.get("by") and v["answered"]:
            a = read(d / "answers" / f"{n}.json") or {}
            print(f"{v['by']}, shots {v['shots'][0]} to {v['shots'][-1]}, {v['answered']}\n  STORY    {a.get('story', '')}\n  UNCLEAR  {a.get('unclear', '')}\n  ONE      {a.get('one', '')}\n")
    return 0


def main(W):
    if not W or W[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    M = Material(W[0])
    if W[1:] == ["story"]:
        return story(M)
    name, no = switch(M.home)
    if not name:
        print(f"LOOK {no or 'nobody has decided yet: ' + gate(M)['say']}")
        return int(name is None)
    if W[1:] == ["exam"]:
        import critics
        ok, why = critics.there(critic(M.home, name))
        print(f"{'OK' if ok else 'LOOK'} {name} {'can be reached' if ok else 'cannot be reached: ' + str(why)}. Nothing was sent")
        return int(not ok)
    good, wrong = run(M, name)
    print(f"{'LOOK ' + wrong if wrong else 'OK'} {name} has watched {good} parts. What it said: viewers.py list {W[0]}. The story as it understood it: watch.py {W[0]} story")
    return int(bool(wrong))


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Wrong as e:
        print(f"CANNOT RUN: {e}")
        sys.exit(2)
