#!/usr/bin/env python3
"""guard: the order of the work is kept by hooks and not by good intentions. Drawn, measured, looked at by somebody who did not draw it, repaired, looked at again, and only then printed. Page: references/guard.md

Claude Code and Codex use hooks/hooks.json. Codex runs the hooks after the user trusts them. Where there are no hooks, night.py print and line.py done refuse the same things, and `line.py next FILM` names the step.

  guard.py start FILM      a session begins: where the film stands, and the one next step
  guard.py changed FILM    after every tool: did a drawing, a chart, a storyboard change? Then it counts as not looked at. Says so once
  guard.py before FILM     before a command: printing although something stands ("--anyway") is asked of the person; what the film locks (below) waits until everything has passed; a movie that does not move like the style of the film is not joined, shown or sent; a helper changes no limit and no result
  guard.py handin FILM     a helper wants to hand in: the gate of the page is run. Faults go back to them, twice, then the page goes to somebody else
  guard.py end FILM        the session wants to stop and has changed something: it is measured now. Faults, and drawings nobody has looked at, keep it at work, three times in one turn, as long as it does something about it. Then it may stop, and the person reads what is open
  guard.py log FILM        how often it has spoken, and how often it was right

FILM/line.json: {"guard": false} switches it off. {"guard": {"times": 3, "watch": ["shots/*.py"], "locked": ["press.py print", "upload"], "measure": "python3 check.py {film}"}} for a film with a machine of its own: which files are drawings,
which commands hand over (parts of a command), what measures it (0 = passed; its last lines are the faults; CEL_EVENT is "before" or "end", CEL_COMMAND the command that waits, CEL_CHANGED the files of this turn, one on each line). It never breaks the work: if the guard itself fails, everything goes on, and out/line/guard.log says why."""
import csv
import glob
import json
import os
import re
import subprocess
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from books import write_mine

WATCH = ("boards/**/*.json", "charts/**/*.json", "cast/**/*.json", "people/**/*", "places/**/*", "things/**/*", "takes/*", "stage/**/*")      # what a drawing is made of
HELPERS = re.compile(r"(^|:)(drawer|planner|sound-maker)$")
PAGE = re.compile(r"(/[^\s\"'`]*?/out/line/orders/([^\s\"'`/]+?)\.md)")
WAIT = 100                                                     # seconds for measuring a movie inside a hook, which may take 120 (hooks.json)
TIMES, BACK = 3, 2                                             # so often the end of one turn is held up; so often a page goes back to the same helper


class Film:
    def __init__(s, home):
        s.home, s.out = Path(home).resolve(), Path(home).resolve() / "out" / "line"
        s.rules = read(s.home / "line.json", {}).get("guard", {})
        s.on = s.rules is not False
        s.rules = s.rules if isinstance(s.rules, dict) else {}
        s.file = s.out / "guard.json"
        s.now, s.was = read(s.file, {}), read(s.file, {})
        s.own = not (s.home / "boards").is_dir()               # a machine of its own

    def keep(s):
        s.out.mkdir(parents=True, exist_ok=True)
        write_mine(s.file, s.was, s.now)                       # several helpers draw at once, and each has hooks of its own
        s.was = json.loads(json.dumps(s.now))

    def drawings(s):
        """{file: mark} of everything a drawing is made of. Some hundred files take a few milliseconds."""
        found = {}
        for w in s.rules.get("watch", ()) or WATCH:
            for f in s.home.glob(w):
                if f.is_file() and "__pycache__" not in f.parts and not f.name.endswith((".new", ".lock")):
                    q = f.stat()
                    found[str(f.relative_to(s.home))] = f"{q.st_mtime_ns} {q.st_size}"
        return found

    def python(s):
        """The Python that has the packages of this film, found as its file "cel" finds it -> (path, environment)"""
        cel = (s.home / "cel").read_text(encoding="utf-8", errors="replace") if (s.home / "cel").is_file() else ""
        word = lambda k: (re.search(rf'^{k}="([^"]*)"', cel, re.M) or [""] * 2)[1]
        for p in (s.home / ".venv/bin/python", s.home.parent / ".venv/bin/python", s.home / ".venv/Scripts/python.exe"):
            if p.exists():
                return str(p), None
        if word("first") and Path(word("first")).exists():
            return word("first"), {**os.environ, "PYTHONPATH": os.pathsep.join(filter(None, (word("libs"), os.environ.get("PYTHONPATH"))))}
        return sys.executable, None

    def ask(s, *words, wait=540):
        """line.py of this skill -> (0, 1 or 2, what it said)"""
        python, env = s.python()
        r = subprocess.run([python, "-B", str(HERE / "line.py"), *map(str, words)], capture_output=True, text=True, cwd=s.home, timeout=wait, env=env)
        return r.returncode, (r.stdout.strip() or r.stderr.strip())

    def stands(s, files=(), event="end", command=""):
        """What line.py next says, for everything or for what these files have to do with; for a film with a machine of its own what its "measure" says. That one is told what it is about: a studio with several films in one folder asks only for the one that is meant."""
        if s.own:
            if not s.rules.get("measure"):
                return None
            r = subprocess.run(s.rules["measure"].replace("{film}", str(s.home)), shell=True, capture_output=True, text=True, cwd=s.home, timeout=540, env={**os.environ, "CEL_EVENT": event, "CEL_COMMAND": command, "CEL_CHANGED": "\n".join(files)})
            said = (r.stdout + r.stderr).strip().splitlines()[-14:]
            return {"step": "repair" if r.returncode else "print", "why": "its own check names faults" if r.returncode else "everything has passed", "do": s.rules["measure"], "shots": [], "faults": [{"gate": "check", "key": "", "say": x} for x in said] if r.returncode else [], "measure": [], "look": [], "passed": 0, "of": 0}
        code, said = s.ask("next", s.home, "json", *files)
        try:
            return json.loads(said.splitlines()[-1])
        except (ValueError, IndexError):
            raise RuntimeError(f"line.py next: {said[-300:]}")

    def note(s, what, did, why=""):
        """One row for each time it has spoken: `guard.py log` counts how often something was really repaired afterwards."""
        f = s.out / "guard.csv"
        s.out.mkdir(parents=True, exist_ok=True)
        new = not f.exists()
        with open(f, "a", encoding="utf-8", newline="") as h:
            c = csv.writer(h)
            if new:
                c.writerow(["when", "hook", "did", "why"])
            c.writerow([time.strftime("%Y-%m-%d %H:%M:%S"), what, did, why[:300]])


def read(f, other=None):
    try:
        return json.loads(Path(f).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return other


def is_agy(j):
    return "conversationId" in j


def sid(j):
    return j.get("session_id") or j.get("conversationId") or ""


def answer(event, **what):
    """hookSpecificOutput for everything that belongs to one event; decision, reason and systemMessage stand beside it."""
    top = {k: what.pop(k) for k in ("decision", "reason", "systemMessage") if k in what}
    print(json.dumps({**top, **({"hookSpecificOutput": {"hookEventName": event, **what}} if what else {})}, ensure_ascii=False))


def list_of(faults, most=8):
    L = [f"- {x['gate']} {x['key']}: {x['say'][:260]}" + (f" ({x['picture']})" if x.get("picture") else "") for x in faults[:most]]
    return "\n".join(L + ([f"- and {len(faults) - most} more"] if len(faults) > most else []))


# ---------------------------------------------------------------- the hooks
def start(F, j):
    F.now["files"] = F.drawings()
    F.keep()
    msg = "boa-animation guard is active."
    if not F.own and ((F.out / "rounds.csv").exists() or (F.out / "gates").exists()):
        q = F.stands()
        msg += f" The film {F.home}: {q['passed']} of {q['of']} shots have passed everything, {len(q['faults'])} faults stand, {len(q['look'])} pieces nobody has looked at. The one next step is \"{q['step']}\", because {q['why']}: {q['do']}"
    if is_agy(j):
        print(json.dumps({"injectSteps": [{"systemMessage": {"systemMessage": msg}}]}, ensure_ascii=False))
    else:
        answer("SessionStart", additionalContext=msg)


def changed(F, j):
    now, old = F.drawings(), F.now.get("files")
    new = [] if old is None else sorted([k for k in now if old.get(k) != now[k]] + [k for k in old if k not in now])
    if old is None or new:
        F.now["files"] = now
    if new:
        who = sid(j)
        t = F.now.setdefault("turns", {}).setdefault(who, {})
        t["prompt"], t["since"], t["what"] = j.get("prompt_id") or t.get("prompt", ""), time.time(), sorted(set(t.get("what", [])) | set(new))[:60]
        told, t["told"] = t.get("told"), True
        F.now["turns"] = dict(sorted(F.now["turns"].items(), key=lambda x: x[1].get("since", 0))[-8:])
        if not told and not HELPERS.search(j.get("agent_type") or ""):
            F.keep()
            if is_agy(j):
                return print("{}")
            return answer("PostToolUse", additionalContext=f"Changed in the film: {', '.join(new[:4])}{' ...' if len(new) > 4 else ''}. It counts as not measured and not looked at until the line has seen it. The order is fixed: draw, measure (line.py gate), "
                          f"let others look (line.py round), repair, look again, then print. When this turn ends, what has changed is measured by itself.")
    if old is None or new:
        F.keep()


# ---- movement: a movie of a film whose style has measured how it moves is joined, shown and sent only if it moves like that (limited.py)
MOVIE = r"[^\s\"'`;|&<>()=,]*\.(?:mp4|mov|m4v|webm|mkv|gif)\b"
JOINS = re.compile(r"\bconcat\b|\bxfade\b|\bmkvmerge\b|\bMP4Box\b.*-cat|\bconcatenate_videoclips\b")
SHOWS = re.compile(r"(^|[\s;|&(/])(open|xdg-open|vlc|mpv|ffplay|qlmanage|scp|sftp|rsync|rclone|curl|wrangler|aws|gsutil|gh|cp|mv|ln|ditto|osascript|upload\S*|publish\S*|send\S*|share\S*|screening\.py|deploy\S*)(?=[\s\"']|$)|\b\w*(upload|publish|deploy|send)\w*\.(py|sh|js|mjs|ts)\b", re.M)
MOVES = re.compile(r"^\s*(cp|mv|ln|ditto|rsync)\s")
GIVES = re.compile(r"publish|upload|send|file|artifact|attach|asset|share|deliver|video|media|copy", re.I)      # tools of others that hand something over, by their names. To mention a movie in a note is no showing
WATCHED = {"Bash", "Write", "Edit", "MultiEdit", "Read"}
AGY = {"run_command": "Bash", "read_file": "Read", "write_file": "Write", "edit_file": "Edit"}


def movies(F, text, at, inside=True):
    """The movies in FILM/out that these words name. A list for ffmpeg and a page are opened too; a variable is read as "whatever stands there"."""
    known = dict(re.findall(r"(?:^|[\s;&])([A-Za-z_]\w*)=[\"']?([^\s\"';&|]+)", text))
    out, words = [], re.findall(MOVIE, text, re.I)
    for f in re.findall(r"[^\s\"'`;|&<>()=,]+\.(?:txt|ffconcat|html?)\b", text) if inside else ():
        p = Path(at, os.path.expanduser(f))
        if p.is_file() and p.stat().st_size < 5e6:
            out += [m for m in movies(F, p.read_text(encoding="utf-8", errors="replace"), p.parent, False)]
    for w in words:
        for _ in range(4):
            w = re.sub(r"\$\{?(\w+)\}?", lambda m: known.get(m[1], "*"), w)
        w = os.path.expanduser(w)
        w = w if os.path.isabs(w) else os.path.join(at, w)
        for f in sorted(glob.glob(w)) if re.search(r"[*?\[]", w) else [w]:
            f = Path(f).resolve()
            if f.is_file() and f.is_relative_to(F.home / "out"):
                out.append(f)
    return list(dict.fromkeys(out))


def hands_over(F, j):
    """Does this call join, show or send a movie of the film? -> the movies"""
    tool, what, at = j.get("tool_name", ""), j.get("tool_input") or {}, j.get("cwd") or str(F.home)
    if is_agy(j):                                              # Antigravity (Gemini) has other names for the same tools
        tc = j.get("toolCall") or {}
        what = tc.get("args") or {}
        tool, at = AGY.get(tc.get("name") or "", tc.get("name") or ""), what.get("Cwd") or at
        what = {**what, "command": what.get("CommandLine") or ""}
    if tool != "Bash":
        return movies(F, json.dumps(what, ensure_ascii=False).replace("\\n", "\n"), at) if tool not in WATCHED and GIVES.search(tool) else []
    said, out = re.sub(r"\\\n", " ", what.get("command", "")), []
    for m in re.finditer(r"(?:^|[\s;&|(])cd\s+[\"']?([^\s\"';&|)]+)", said):
        at = os.path.join(at, os.path.expanduser(m[1]))
    if JOINS.search(said):                                     # what is joined, and not the name it gets
        out = movies(F, said, at)
    for part in re.split(r"&&|\|\||[;\n|]", said):
        if SHOWS.search(part) and not re.search(r"\bcurl\b(?!.*(-T|-F|--upload-file|--data-binary|--form)\b)", part):
            words = part.split()
            to = os.path.join(at, os.path.expanduser(words[-1].strip("\"'"))) if MOVES.match(part) and len(words) > 2 else ""
            if to and Path(to).resolve().is_relative_to(F.home):      # it stays in the film
                continue
            names = "\n".join(f"{k}={v}" for k, v in re.findall(r"(?:^|[\s;&])([A-Za-z_]\w*)=[\"']?([^\s\"';&|]+)", said))
            out += movies(F, names + "\n" + part, at) if "$" in part else movies(F, part, at)
    return list(dict.fromkeys(out))


def moves_right(F, j):
    """-> None (nothing to ask), ("deny", why) or ("said", the reasons that are meant so)"""
    if not (found := hands_over(F, j)):
        return None
    import limited
    if not (R := limited.style(F.home)):
        return None
    python, env = F.python()
    all_ = f"limited.py check {found[0]} {F.home}"
    try:
        r = subprocess.run([python, "-B", str(HERE / "limited.py"), "pass", str(F.home), *map(str, found)], capture_output=True, text=True, timeout=WAIT, env=env)
    except subprocess.TimeoutExpired:
        return "deny", f"{len(found)} movies are measured for their movement before they are joined, shown or sent, and that takes longer than a hook may. Run it first, then come back: limited.py pass {F.home} {' '.join(map(str, found[:6]))}"
    L = r.stdout.strip().splitlines()
    if r.returncode == 0:
        return ("said", "\n".join(L)) if L else None
    if r.returncode == 1 and L:
        return "deny", (f"This does not move like {R['name']}, so it is not joined, shown or sent. What to change:\n" + "\n".join(x[:420] for x in sorted(L, key=lambda x: not x.startswith("REFUSED"))[:8]) + f"\nPicture by picture: {all_}\n"
                        "There is no word that goes around this. If the story needs it, the storyboard says so and it is printed every time: \"meant\": {\"motion\": \"why\"} in a shot that glides on purpose, \"moves\": {\"is\": \"talk\", \"meant\": \"why\"} for a whole scene that moves so much.")
    return "deny", f"The movement of {found[0].name} could not be measured, and what nobody has measured is not handed over: {(L or r.stderr.strip().splitlines() or ['no answer'])[-1][:300]}\nTry: {all_}"


def before(F, j):
    agy = is_agy(j)
    if agy:
        tc = j.get("toolCall") or {}
        tool, what, who = tc.get("name") or "", tc.get("args") or {}, ""
        is_shell, is_read = tool == "run_command", tool == "read_file"
        file_path, said = what.get("Path") or "", what.get("CommandLine") or ""
        no = lambda d, why: (F.note("before", d, why), print(json.dumps({"decision": d, "reason": why}, ensure_ascii=False)))
    else:
        tool, what, who = j.get("tool_name", ""), j.get("tool_input") or {}, j.get("agent_type") or ""
        is_shell, is_read = tool == "Bash", tool == "Read"
        file_path, said = what.get("file_path") or "", what.get("command", "")
        no = lambda d, why: (F.note("before", d, why), answer("PreToolUse", permissionDecision=d, permissionDecisionReason=why))
    if "files" not in F.now:                                   # what there was before the very first change
        F.now["files"] = F.drawings()
        F.keep()
    if (t := F.now.get("turns", {}).get(sid(j), {})).get("held", {}).get("still"):
        t["held"]["still"] = False                             # after a reminder something is being done
        F.keep()
    if (q := moves_right(F, j)) and q[0] == "deny":
        return no("deny", q[1])
    if q:
        F.note("before", "meant", q[1])
        if not agy:                                            # there "allow" would answer for the person, so it is only written down
            return answer("PreToolUse", systemMessage=f"The movement is meant so, by the storyboard:\n{q[1]}")
    if not is_shell:
        try:
            f = str(Path(file_path).resolve().relative_to(F.home))
        except ValueError:
            return
        if is_read:
            if (m := re.fullmatch(r"out/line/orders/(.+)\.md", f)) and HELPERS.search(who) and j.get("agent_id"):
                F.now["pages"] = {**dict(list(F.now.get("pages", {}).items())[-30:]), j["agent_id"]: m[1]}
                F.keep()
            return
        if f.startswith(("out/line/gates/", "out/line/guard", "out/motion/")):
            return no("deny", "A result is measured, never written by hand. If a gate is wrong about a piece: line.py verdict FILM GATE KEY no \"why\", or a \"waive\" with a reason in line.json.")
        if f == "line.json" and HELPERS.search(who):
            return no("deny", "A helper does not change what a gate lets through. Repair the cause, or say in your report that the gate is wrong and why.")
        return
    if HELPERS.search(who) and re.search(r"line(\.py)? +verdict\b", said):
        return no("deny", "Whoever drew it does not judge it. Say in your report that the gate is wrong and why.")
    if "--anyway" in said and re.search(r"night(\.py)?[\"']? +(print|join)\b", said):
        q = F.stands()
        if q and (q["faults"] or q["measure"] or q["look"]):
            return no("ask", f"Print although {len(q['faults'])} faults stand and {len(q['measure']) + len(q['look'])} pieces have not been looked at? Next would be: {q['why']} ({', '.join(q['shots'][:8])}).")
        return
    lock = next((x for x in F.rules.get("locked", ()) if x in said), None)
    if lock:
        q = F.stands(event="before", command=said)
        if q and q["step"] in ("measure", "repair", "look", "answer"):
            return no("deny", f"\"{lock}\" is locked in this film until everything has passed. Now: {q['why']}.\n{list_of(q['faults'])}\nNext: {q['do']}")


def page_of(F, j):
    """The page a helper was given. It opens it (before() has noted who), or it stands at the beginning of what was said to it: "Read PAGE and do exactly what it says." """
    if (p := F.now.get("pages", {}).get(j.get("agent_id", ""))):
        return p, p
    f = Path(j.get("agent_transcript_path") or "")
    if f.is_file():
        with open(f, encoding="utf-8", errors="replace") as h:
            for _, x in zip(range(12), h):
                if m := PAGE.search(x):
                    return m[1], m[2]
    return None


def handin(F, j):
    p = page_of(F, j)
    o = (read(F.out / "orders" / "given.json", {}) or {}).get(p[1]) if p else None
    if not o:
        return
    tries = F.now.setdefault("tries", {})
    n = tries[p[1]] = tries.get(p[1], 0) + 1
    F.keep()
    code, said = F.ask("gate", F.home, *o["shots"], *(["station=plan"] if o["station"] == "plan" else [f"until={o['station']}"]))
    faults = [x for x in said.splitlines() if x.startswith(("FAULT", "open "))]
    if code == 1 and faults and n <= BACK:
        F.note("handin", "back to the helper", f"{p[1]}, time {n}: {len(faults)} left. {faults[0]}")
        return answer("SubagentStop", decision="block", reason=f"The gate of your page has not passed ({len(faults)} left):\n" + "\n".join(x[:300] for x in faults[:10]) + "\nLook at each one large. Repair the cause, not the gate: no limits, no line.json. Then hand in again. "
                      + ("If one of them is wrong, say why in your report." if n < BACK else "This was the last time it comes back to you: what you cannot repair, say so in your report, and why."))
    F.note("handin", "handed in" if code == 0 else "handed in with faults", f"{p[1]}, time {n}")
    tries.pop(p[1], None)
    F.keep()


def end(F, j):
    agy, who = is_agy(j), sid(j)
    t = F.now.get("turns", {}).get(who, {})
    if not t.get("what") or j.get("background_tasks") or j.get("fullyIdle") is False or j.get("terminationReason") in ("USER_CANCELED", "ERROR", "MAX_INVOCATIONS", "MAX_FORCED_INVOCATIONS", "MAX_TOKEN_BUDGET_EXCEEDED"):
        return
    if agy:
        held = t["held"] = t.get("held", {"prompt": "", "times": 0}) if j.get("continuationActive") else {"prompt": "", "times": 0}
    else:
        prompt = j.get("prompt_id") or t.get("prompt", "")
        held = t["held"] = t["held"] if t.get("held", {}).get("prompt") == prompt else {"prompt": prompt, "times": 0}
    q = F.stands(t["what"])
    if q and q["step"] == "measure":                           # what costs nothing is done here and now
        F.ask("gate", F.home, *q["shots"])
        q = F.stands(t["what"])
        if q and q["step"] == "measure":                       # a gate that cannot run must not hold up anybody
            q["step"] = "repair" if q["faults"] else "look" if q["look"] else "answer" if q.get("hints") else "print"
    if not q or q["step"] not in ("repair", "look", "answer"):
        F.now["turns"].pop(who, None)
        F.note("end", "let go", q["step"] if q else "nothing measures this film")
        return F.keep()
    mine = {"repair": q["why"] if F.own else f"{len(q['faults'])} faults stand", "answer": f"{len(q.get('hints', ()))} hints stand to which nobody has said yes, no or small"}.get(q["step"], f"{len(q['look'])} pieces have not been looked at by anybody who did not draw them")
    names = f" ({', '.join(q['shots'][:10])}{' ...' if len(q['shots']) > 10 else ''})" if q["shots"] else ""
    if held["times"] < int(F.rules.get("times", TIMES)) and not held.get("still"):      # still: it was told, did nothing and stops again. It has its reason, and has said it
        held["times"], held["still"] = held["times"] + 1, True
        F.keep()
        F.note("end", "goes on", f"{q['step']}: {mine}{names}")
        why = (f"What you changed in {F.home.name} in this turn is not finished: {mine}{names}.\n{list_of(q['faults'] or q.get('hints', ()))}\nThe one next step: {q['do']}\n"
               "Do this step now. If the person has to decide something first, or asked you only for a part, then stop, but say in plain words what is drawn and what nobody has looked at yet. Do not call it finished.")
        if agy:
            return print(json.dumps({"decision": "continue", "reason": why}, ensure_ascii=False))
        return answer("Stop", decision="block", reason=why)
    F.now["turns"].pop(who, None)
    F.keep()
    F.note("end", "let go with open work", f"{q['step']}: {mine}{names}")
    if not agy:
        answer("Stop", systemMessage=f"{F.home.name} is not finished: {mine}{names}. Next: {q['do']}")


def log(F):
    f = F.out / "guard.csv"
    if not f.exists():
        return print("the guard has not spoken in this film yet") or 0
    with open(f, encoding="utf-8", newline="") as h:
        R = list(csv.DictReader(h))
    for k in dict.fromkeys((r["hook"], r["did"]) for r in R):
        print(f"{sum((r['hook'], r['did']) == k for r in R):4} times  {k[0]}: {k[1]}")
    back = [r["why"].split(",")[0] for r in R if r["did"] == "back to the helper"]
    good = {r["why"].split(",")[0] for r in R if r["did"] == "handed in"}
    if back:
        print(f"{len(set(back))} pages went back to their helper, {len(set(back) & good)} of them passed after that")
    return 0


def main(W):
    if len(W) != 2 or W[0] not in ("start", "changed", "before", "handin", "end", "log"):
        print(__doc__)
        return 2
    F = Film(W[1])
    if W[0] == "log":
        return log(F)
    try:
        j = json.loads(sys.stdin.read() or "{}")
        if F.on:
            {"start": start, "changed": changed, "before": before, "handin": handin, "end": end}[W[0]](F, j)
    except Exception:                                          # a guard that is broken must not hold up anybody
        try:
            F.out.mkdir(parents=True, exist_ok=True)
            with open(F.out / "guard.log", "a", encoding="utf-8") as h:
                h.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {W[0]}\n{traceback.format_exc()}\n")
        except OSError:
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
