#!/usr/bin/env python3
"""critics: several critics of several makers look at a hand-in, each at another kind of picture, and another maker tries to refute what they say.

  reading.py critics init                                  writes critics.json into this project: who may look, how they are called, the budgets
  reading.py critics check [NAME ...]                      asks each critic that is on one tiny question with a picture; who does not answer is switched off
  reading.py critics plan CLIP.mp4 [more] --out FOLDER [--budget small|medium|large|own] [--views large,clip] [--shots CSV --first N --story FILE]
                                                           makes the pictures and says who looks at what, how many calls, about how many tokens and minutes. Sends nothing
  reading.py critics run FOLDER [--instead A=B] [--go-on]  does it, all makers at the same time. Call it again until it says that all is done
  reading.py critics report FOLDER [--least 2]             equal findings once, with who said them: artist.csv, and refuted.csv for the director
  reading.py critics exam FOLDER [NAME ...]                the exam of the skill for the critics that are on; then run FOLDER, then mark FOLDER
  reading.py critics mark FOLDER                           what each critic found and missed in the exam, and the false alarms

--settings FILE   another critics.json. Without it: the one in this folder or in a folder above it.
--instead A=B     what A has not answered goes to B, for the clip as the strip of nine if B cannot watch.
--gaps            ask again for what nobody could look at (when a quota is back).
--go-on           do not wait for answers that are still missing.
A critic without quota is asked once and not again before the time of its reset, which is noted in critics.json. Its work goes to the next critic
in "who" for the same kind of picture. Is there none, the report says which kind of picture is missing, for which scenes.
A program cannot start the sub-agents of your session: run writes their pages and says what to start.
Ends with 0 = done, 1 = something is still missing or needs a look, 2 = it could not run.
"""
import argparse
import csv
import io
import json
import math
import os
import random
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mode
import reading as rd
import wait_turn

fc, np = rd.fc, rd.np
stop = fc.stop
HOME = Path(__file__).resolve().parent.parent / "assets"
VIEWS = {"large": "one drawing, whole and in two enlarged halves", "clip": "the clip as a movie", "cuts": "the drawings before and after every cut",
         "strip": "nine small drawings and the largest steps", "extremes": "four whole drawings: first, last, the two most different"}
TOKENS = {"strip": 6000, "large": 7500, "cuts": 8000, "clip": 15000, "extremes": 8000}   # for one scene. strip, large, cuts: counted on 37 scenes (December 2026). clip, extremes: a guess
CLAIMS, PER_CLAIM, ONE_CALL = 11, 1500, 15                     # findings of grade 2 and 3 for one scene of a first version (counted); tokens for one second look (a guess); claims in one call
# client's own complaints, faults everybody sees, faults one sees when the picture stops: found of 100. 37 scenes, 22 December 2026, provisional
FOUND = {("large",): (45, 32, 52), ("clip",): (60, 43, 35), ("strip",): (56, 51, 28), ("cuts",): (17, 30, 17), ("clip", "large"): (71, 59, 68),
         ("clip", "cuts", "large"): (76, 75, 75), ("clip", "cuts", "large", "strip"): (79, 82, 78)}
MEASURE = "What no critic finds has to be measured: heights at a table, the same chair and the same distance across a cut, length of the arms, thickness of the lines beside the approved sheet."


# ------------------------------------------------------------------ the settings
def settings(given=None):
    p = Path(given) if given else next((d / "critics.json" for d in (Path.cwd(), *Path.cwd().parents) if (d / "critics.json").is_file()), None)
    if not p or not p.is_file():
        stop("there is no critics.json in this project. Write one with: reading.py critics init")
    text = p.read_text(encoding="utf-8")
    if re.search(r"\b(sk|pk|xai|gsk|ghp|hf)[-_][\w-]{16,}|\bAIza[\w-]{20,}|Bearer\s+[\w.-]{16,}", text):
        stop(f"something in '{p.name}' looks like a key. Take it out, put it into an environment variable, and write only the NAME of that variable into needs_env.")
    try:
        s = json.loads(text)
        names = [c["name"] for c in s["critics"]]
        assert len(set(names)) == len(names), "two critics have the same name"
        for c in s["critics"]:
            assert re.fullmatch(r"[\w-]+", c["name"]), f"the name '{c['name']}' may have letters, numbers and - only"
            assert set(c["views"]) <= set(VIEWS), f"{c['name']}: views can be {', '.join(VIEWS)}"
            assert c["how"] in ("command", "sub-agent"), f"{c['name']}: how is 'command' or 'sub-agent'"
            assert c["how"] == "sub-agent" or c.get("command"), f"{c['name']} has no command"
    except (ValueError, KeyError, AssertionError) as e:
        stop(f"'{p.name}' cannot be used: {e if not isinstance(e, KeyError) else f'{e} is missing'}.")
    return s, p.resolve()


def there(c):
    """Can this critic be called from this computer at all? -> (yes, why not)"""
    if c["how"] == "sub-agent":
        return (True, "") if os.environ.get("CLAUDECODE") else (False, "you are not in a session that has sub-agents")
    lost = [k for k in c.get("needs_env", []) if not os.environ.get(k)]
    if not shutil.which(str(c["command"][0])):
        return False, f"the program '{c['command'][0]}' is not on this computer"
    return (False, f"the environment variable {', '.join(lost)} is empty") if lost else (True, "")


# ------------------------------------------------------------------ no quota left
REFUSED = re.compile(r"\b429\b|quota|rate.?limit|usage.?limit|too many requests|resource.?exhausted|limit reached|out of credits", re.I)


def reset_time(text, now=None):
    """When the maker says that it answers again: "Resets in 3h21m", "try again in 2 hours 5 minutes", "resets at 5:10 PM". -> (time, whether it was said)"""
    now = now or datetime.now()
    m = re.search(r"(?:reset\w*|again|retry\w*|available)\s+(?:in|after)\s+((?:\d+(?:\.\d+)?\s*(?:days?|d|hours?|hrs?|h|minutes?|mins?|m|seconds?|secs?|s)\b[\s,]*(?:and\s+)?|\d+[dhms](?=\d))+)", text, re.I)
    if m:
        far = sum(float(n) * {"d": 86400, "h": 3600, "m": 60, "s": 1}[u.lower()] for n, u in re.findall(r"(\d+(?:\.\d+)?)\s*([dhms])", m[1], re.I))
        return now + timedelta(seconds=far + 60), True
    m = re.search(r"(?:reset\w*|again|available)\s+at\s+(\d{1,2})(?::(\d\d))?\s*([ap]m)?", text, re.I)
    if m and int(m[1]) < 24:
        h = int(m[1]) % 12 + 12 * (m[3].lower() == "pm") if m[3] else int(m[1])
        t = now.replace(hour=h, minute=int(m[2] or 0), second=0, microsecond=0)
        return t + timedelta(days=t <= now), True
    return now + timedelta(hours=1), False                     # nothing was said: not before an hour has passed


def refused(c):
    """Until when this critic has no quota, or an empty text."""
    t = c.get("no_quota_until") or ""
    try:
        return t if t and datetime.fromisoformat(t) > datetime.now() else ""
    except ValueError:
        return ""


def usable(c):
    return bool(c["on"]) and not refused(c)


def note(path, changes):
    """Writes a few fields of some critics into the settings, and leaves everything else as it stands there now."""
    s = json.loads(Path(path).read_text(encoding="utf-8"))
    for c in s["critics"]:
        c.update(changes.get(c["name"], {}))
    new = Path(path).with_suffix(".new")
    new.write_text(json.dumps(s, indent=1, ensure_ascii=False), encoding="utf-8")
    new.replace(path)


def init(argv):
    p = Path(argv[0] if argv else "critics.json")
    if p.exists():
        stop(f"'{p}' is there already. I never write over it. Change it by hand, or take another name.")
    s, rows = json.loads((HOME / "templates" / "critics.json").read_text(encoding="utf-8")), []
    for c in s["critics"]:
        ok, why = there(c)
        c["on"] = bool(ok and c["name"] != "own-program" and c["name"] not in ("claude-middle", "claude-small"))      # one size of a maker is enough to begin with
        rows.append(f"{c['name']:14s} {'ON ' if c['on'] else 'off'}  {c['maker']}" + (f": {why}" if why else "" if c["on"] else ": is there, switch it on if you want it"))
    p.write_text(json.dumps(s, indent=1, ensure_ascii=False), encoding="utf-8")
    send = sorted({c["maker"] for c in s["critics"] if c["on"]})
    return fc.tell([], f"{p} is written. Budget: {s['budget']}.", rows, more=[
        f"ON means: pictures of this project go to that company ({', '.join(send) or 'nobody yet'}). Ask the client before the first run. Then: reading.py critics check"])


# ------------------------------------------------------------------ calling a critic
def words(c, page, pictures, folder, output, seconds):
    """The command of a critic with everything filled in, and what the program reads."""
    prompt = page.read_text(encoding="utf-8")
    fill = lambda t: str(t).replace("{page}", str(page)).replace("{output}", str(output)).replace("{folder}", str(folder)).replace("{seconds}", str(int(seconds))).replace("{prompt}", prompt)
    cmd = []
    for w in c["command"]:
        if isinstance(w, list):
            cmd += [fill(t).replace("{picture}", str(p)) for p in pictures for t in w]
        elif w == "{pictures}":
            cmd += [str(p) for p in pictures]
        else:
            cmd.append(fill(w))
    return cmd, fill(c.get("stdin", ""))


def call(c, page, pictures, folder, output, seconds):
    """Asks once, never twice. -> (what the critic said, what went wrong)"""
    ok, why = there(c)
    if not ok:
        return "", why
    output.unlink(missing_ok=True)
    cmd, said = words(c, page, pictures, folder, output, seconds)
    with wait_turn.looking():                                  # one line for all who are asked something on this computer
        p = subprocess.Popen(cmd, cwd=folder, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, errors="replace", start_new_session=True)
        try:
            out, err = p.communicate(said, timeout=seconds + 20)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGTERM)                   # its own group: only what was started here
            p.communicate()
            return "", f"no answer after {seconds / 60:.0f} minutes, stopped"
    text = output.read_text(encoding="utf-8", errors="replace") if output.is_file() else out
    if REFUSED.search(err[-3000:]) and (p.returncode or not text.strip()):
        return text, f"no quota: {' '.join(err[-3000:].split())}"
    return text, "" if text.strip() else f"said nothing. {fc.last(err)[:200]}"


def check(argv):
    ap = argparse.ArgumentParser(prog="reading.py critics check")
    ap.add_argument("names", nargs="*")
    ap.add_argument("--settings")
    o = ap.parse_args(argv)
    s, path = settings(o.settings)
    ask = [c for c in s["critics"] if (c["name"] in o.names if o.names else c["on"])]
    if not ask:
        stop("no critic is on. Switch one on in critics.json, or name one: reading.py critics check codex")

    def one(c):
        if c["how"] == "sub-agent":
            ok, why = there(c)
            return c, ok, why or "you start it yourself, it cannot be asked from here", 0
        if refused(c):
            return c, False, f"has no quota until {refused(c)}. Not asked. If that is no longer true, empty no_quota_until in {path.name}", 0
        with tempfile.TemporaryDirectory() as tmp:
            d, number, t = Path(tmp).resolve(), str(random.randint(100, 999)), time.time()
            im = np.full((160, 320, 3), 235, np.uint8)
            rd.cv2.putText(im, number, (60, 110), rd.cv2.FONT_HERSHEY_SIMPLEX, 3, (30, 30, 30), 6, rd.cv2.LINE_AA)
            rd.cv2.imwrite(str(d / "number.jpg"), im)
            (d / "page.txt").write_text(f"Which number stands in the picture number.jpg? Answer with the number and nothing else. {c.get('say', '')}\n", encoding="utf-8")
            text, why = call(c, d / "page.txt", [d / "number.jpg"], d, d / "answer.txt", 150)
            right = number in text
            if not right and REFUSED.search(why + text[-3000:]):
                t0, sure = reset_time(why + text[-3000:])
                c["no_quota_until"] = f"{t0:%Y-%m-%d %H:%M}"
                return c, False, f"no quota left. Not asked again before {c['no_quota_until']}" + ("" if sure else " (it did not say when; an hour is my guess)"), 0
            return c, right, "" if right else why or f"answers, but does not see the picture. It said: {' '.join(text.split())[-160:]}", time.time() - t
    with ThreadPoolExecutor(8) as pool:
        done = list(pool.map(one, ask))
    rows, new = [], {}
    for c, ok, why, t in done:
        rows.append(f"{c['name']:14s} " + ("answers and sees pictures, " + f"{t:.0f} s" if ok and t else why))
        if c["how"] == "command" and refused(c):               # an empty quota comes back: it stays on
            new[c["name"]] = dict(no_quota_until=c["no_quota_until"])
        elif c["how"] == "command":
            new[c["name"]] = dict(on=ok, no_quota_until="", checked=f"{date.today()}: " + ("answers" if ok else "does not answer"))
    note(path, new)
    dead = [c["name"] for c, ok, _, _ in done if not ok and not refused(c)]
    wait = [c["name"] for c, _, _, _ in done if refused(c)]
    return fc.tell(dead + wait, f"{len(done) - len(dead) - len(wait)} of {len(done)} can be used now" + (f". Switched off in {path.name}: {', '.join(dead)}" if dead else "") + ".", rows)


# ------------------------------------------------------------------ who looks at what
def shared(s, budget):
    """[(view, critic)] and views for which there is nobody. The kind of picture matters more than the make, so every kind is given away once."""
    on = {c["name"]: c for c in s["critics"] if usable(c)}
    if not on:
        stop("no critic can be used now: " + ("; ".join(f"{c['name']} has no quota until {refused(c)}" for c in s["critics"] if c["on"]) or "none is on in critics.json") + ".")
    order = lambda v: [on[n] for n in [*s["who"].get(v, []), *on] if n in on and v in on[n]["views"]]
    want, none = list(dict.fromkeys(budget["views"])), []
    if "clip" in want and not order("clip"):                   # nobody can watch: nine drawings and the largest steps also show stiff bodies
        want = list(dict.fromkeys("strip" if v == "clip" else v for v in want))
        none.append("clip")
    if budget.get("one_critic"):
        able = [c for c in on.values() if set(want) <= set(c["views"])] or [c for c in on.values() if want[0] in c["views"]]
        able.sort(key=lambda c: ("clip" not in c["views"], c.get("price", 2)))
        return [(v, able[0]) for v in want if able and v in able[0]["views"]], none + [v for v in want if not able or v not in able[0]["views"]]
    out, makers = [], set()
    for v in sorted(want, key=lambda v: (len(order(v)), want.index(v))):       # the hardest to give away first
        can = order(v)
        if not can:
            none.append(v)
            continue
        c = next((c for c in can if c["maker"] not in makers), can[0]) if v in ("clip", "large", "strip") else can[0]
        makers.add(c["maker"])
        out.append((v, c))
    return sorted(out, key=lambda t: want.index(t[0])), none


def pieces(names, many):
    k = max(1, -(-len(names) // many))
    e = [round(x) for x in np.linspace(0, len(names), k + 1)]
    return [names[a:b] for a, b in zip(e, e[1:])]


def for_critic(text, c, answer, pictures):
    """A page as this critic needs it: relative names and an answer in words for a program, a file for a sub-agent."""
    if c["how"] == "sub-agent":
        text = re.sub(r"Answer file: .*", lambda _: f"Answer file: {answer}", text)
        return text.replace("Ask nobody and start no helpers.", "Ask nobody and start no helpers. Open ALL pictures of the list in one single message, side by side, not one after the other: that saves half an hour. Write the table once, at the end.")
    text, n = re.subn(r"Answer file: .*", "You cannot write files. Your whole answer is text: a line BEGIN, then the lines of the table, then a line END. Nothing before it and nothing after it.", text)
    text, m = re.subn(r"Read no other file of this project.*?(?=THE PICTURES\n)", lambda _: f"{c.get('say', '')} Open nothing else, use no shell commands, ask nobody, start no helpers. Do not write a plan first and do not ask for permission: look, then answer.\n\n", text, flags=re.S)
    assert n == m == 1, "a page without its two places"
    return text.replace(str(pictures) + os.sep, "")


def write_job(D, job, c, text, names, pictures, kind):
    (D / "pages").mkdir(exist_ok=True)
    (D / "pages" / f"{job}.txt").write_text(for_critic(text, c, D / kind / f"{job}.csv", D / "pictures"), encoding="utf-8")
    return dict(job=job, critic=c["name"], kind=kind, scenes=names, pictures=[p.name for p in pictures])


def view_jobs(D, P, v, c, names, tail=""):
    """The calls for one way of looking."""
    out, B = [], D / "pictures"
    clips = {n: q["clip"] for n, q in P["scenes"].items()}
    made = [(clips.get(n, n), n) for n in names]
    for k, part in enumerate(pieces(made, c.get("clips", 4) if v == "clip" else c.get("scenes", 8)), 1):
        pics = [p for _, n in part for p in rd.pictures(v, B, n)]
        job = f"{v}-{c['name']}{tail}-{k}"
        text = rd.page(v, B, part, P["own"], P["rest"], D / "answers" / f"{job}.csv")
        out.append(dict(write_job(D, job, c, text, [n for _, n in part], pics, "answers"), view=v))
    return out


def minutes(jobs, by):
    """All critics work at the same time, each one with at_once calls."""
    t = defaultdict(float)
    for j in jobs:
        c = by[j["critic"]]
        t[j["critic"]] += len(j["scenes"]) * c.get("seconds_per_scene", 60) / 60 / min(c.get("at_once", 1), sum(q["critic"] == j["critic"] for q in jobs))
    return max(t.values(), default=0)


def save(D, P):
    (D / "plan.json").write_text(json.dumps(P, indent=1, ensure_ascii=False), encoding="utf-8")


def load(folder):
    D = Path(folder).resolve()
    if not (D / "plan.json").is_file():
        stop(f"there is no plan in '{folder}'. First: reading.py critics plan CLIP.mp4 --out {folder}")
    return D, json.loads((D / "plan.json").read_text(encoding="utf-8"))


def plan(argv):
    def more(ap):
        ap.add_argument("--budget")
        ap.add_argument("--views")
        ap.add_argument("--settings")
    o = rd.asked(argv, "reading.py critics plan", "Makes the pictures and says who looks at what, and what it costs. Sends nothing.", more)
    s, path = settings(o.settings)
    try:
        m = mode.critics(o.clips[0])                            # the film says how good it must be now: sketch, normal, high-res
    except mode.Wrong as e:
        stop(str(e))
    b = "own" if o.views else o.budget or (m or s["budget"])
    if b == "off":
        stop(f"in the mode of this film the critics are off (mode.py FILM). Do you want them all the same? --budget small")
    if b not in s["budgets"]:
        stop(f"there is no budget '{b}' in {path.name}. There are: {', '.join(s['budgets'])}.")
    budget = dict(s["budgets"][b], **({"views": o.views.split(",")} if o.views else {}))
    if set(budget["views"]) - set(VIEWS):
        stop(f"kinds of pictures are: {', '.join(VIEWS)}.")
    D = Path(o.out).resolve()
    if any((D / k).is_dir() and any((D / k).iterdir()) for k in ("answers", "second")):
        stop(f"'{o.out}' holds answers already. They belong to other pictures. Take a new folder.")
    who, none = shared(s, budget)
    made, joined, own, rest, _, look = rd.build(o, D / "pictures", {v for v, _ in who} | ({"clip"} if any("clip" in c["views"] for c in s["critics"] if c["on"]) else set()))
    P = dict(settings=str(path), budget=b, second_look=int(budget.get("second_look") or 0), own=own, rest=rest, jobs=[], jobs2=[], claims={}, gaps=[], moved=[],
             scenes={n: dict(clip=c, path=str(rd.AT[n].path.resolve()), base=rd.AT[n].first, first=rd.AT[n].first + rd.AT[n].a, last=rd.AT[n].first + rd.AT[n].b - 1, seconds=round(rd.AT[n].seconds, 3)) for c, n in made})
    for old in ("answers", "second", "raw", "pages"):
        (D / old).mkdir(parents=True, exist_ok=True)
    by, rows, tokens = {c["name"]: c for c in s["critics"]}, [], 0
    for v, c in who:
        names = [n for _, n in (joined if v == "cuts" else made)]
        if not names:
            look.append("no clip has a cut in it, so nobody compares before and after. Give the shots before and after as well, in one clip")
            continue
        J = view_jobs(D, P, v, c, names)
        P["jobs"] += J
        t = 2000 * len(J) + TOKENS[v] * len(names)
        tokens += t
        rows.append(f"{v:9s} {c['name']} ({c['maker']}{', you start it' if c['how'] == 'sub-agent' else ''}): {len(J)} call{'s' * (len(J) > 1)}, {sum(len(j['pictures']) for j in J)} {'clips' if v == 'clip' else 'pictures'}, about {t:,} tokens, {minutes(J, by):.0f} min")
    if not P["jobs"]:
        stop("nothing is left to look at. " + " ".join(look))
    time_, seen = minutes(P["jobs"], by), tuple(sorted({j["view"] for j in P["jobs"]}))
    if P["second_look"]:
        n = CLAIMS * len(made) // (1 if P["second_look"] < 3 else 3)
        rows.append(f"then a second look at every finding from grade {P['second_look']} on, by another maker: up to {n} findings, {-(-n // ONE_CALL)} calls, about {n * PER_CLAIM:,} tokens")
        tokens += n * PER_CLAIM
        time_ += max(3, n * 20 / 60 / 2)
    rows.append(f"TOGETHER about {tokens:,} tokens and {time_:.0f} minutes" + (", most of it for sub-agents" if any(by[j["critic"]]["how"] == "sub-agent" for j in P["jobs"]) else ""))
    if seen in FOUND:
        rows.append("Found in our measurement with these pictures: {} of 100 of the client's own complaints, {} of what everybody sees, {} of what one sees when the picture stops (37 scenes, 22 December 2026, provisional)".format(*FOUND[seen]))
    look += [f"{c['name']} has no quota until {refused(c)}, so others take its place" for c in s["critics"] if c["on"] and refused(c)]
    if none:
        look.append(f"nobody who can be used now can look at: {', '.join(none)}" + (". The strip of nine takes the place of the clip" if "clip" in none and any(v == "strip" for v, _ in who) else ""))
    rows.append(f"The pictures go to: {', '.join(sorted({c['maker'] for _, c in who}))}")
    save(D, P)
    return fc.tell(look, f"budget {b}, {len(made)} scene{'s' * (len(made) > 1)}. Nothing has been sent yet. To begin: reading.py critics run {o.out}", look + rows, MEASURE)


# ------------------------------------------------------------------ reading what came back
def table(text, columns):
    """The rows of an answer, whatever stands round it. A comma inside a sentence without quotes does not cost us the grade."""
    m = re.search(r"BEGIN\s*\n(.*?)(?:\n\s*END\b|\Z)", text, re.S)
    lines = [t for t in (m[1] if m else text).splitlines() if t.strip() and not t.strip().startswith("```")]
    k = next((i for i, t in enumerate(lines) if t.strip().lower().replace(" ", "").startswith(columns[0] + ",")), None)
    if k is None and not m:
        return []
    out, n, t = [], len(columns), columns.index("fault") if "fault" in columns else len(columns) - 1
    for x in csv.reader(io.StringIO("\n".join(lines[k + 1 if k is not None else 0:])), skipinitialspace=True):
        x = [y.strip() for y in x]
        while len(x) > n and not x[-1]:
            x.pop()
        if len(x) > n:                                         # commas in the sentence: put it together again
            more = len(x) - n
            x = x[:t] + [", ".join(x[t:t + 1 + more])] + x[t + 1 + more:]
        if len(x) >= min(3, n):
            out.append(dict(zip(columns, x + [""] * (n - len(x)))))
    return out


def scene_named(t, names):
    t = re.sub(r".*/|-(clip|cuts(-\d)?|one(-[ab])?|nine|steps|first|last|far\d)?(\.\w+)$|\.\w{3}$", "", (t or "").strip().strip('"'))
    return t if t in names else next((n for n in names if n.lower() == t.lower()), None)


def findings(D, P, by):
    """All faults of the first round, and what is odd about the answers."""
    F, odd = [], []
    for j in P["jobs"]:
        f = D / "answers" / f"{j['job']}.csv"
        if not f.is_file():
            continue
        v, seen = j["view"], set()
        rows = table(f.read_text(encoding="utf-8-sig", errors="replace"), ["clip", "second" if v == "clip" else "frame", "person", "fault", "where", "grade"])
        for r in rows:
            n = scene_named(r["clip"], j["scenes"])
            if not n:
                odd.append(f"{j['job']}: a line about '{r['clip'][:30]}', which was not on its page")
                continue
            seen.add(n)
            g = int((re.findall(r"[0-3]", r["grade"]) or ["2"])[0])
            if g == 0 or r["fault"].lower().strip(' ."') in ("nothing", "none", "no fault", ""):
                continue
            num = re.findall(r"\d+(?:\.\d+)?", r["second" if v == "clip" else "frame"])
            q = P["scenes"].get(n)
            if v == "clip":
                fr = q["first"] + round(float(num[0]) / q["seconds"] * (q["last"] - q["first"] + 1)) if num else q["first"]
            else:
                fr = int(float(num[-1])) if num else (q or {}).get("first", 0)
            if v == "cuts":                                    # a cut belongs to the shot after it
                n = next((k for k, x in P["scenes"].items() if x["clip"] == n and x["first"] <= fr <= x["last"]), next(k for k, x in P["scenes"].items() if x["clip"] == n))
            q = P["scenes"][n]
            F.append(dict(scene=n, frame=min(max(fr, q["first"]), q["last"]), person=r["person"], fault=r["fault"], where=r["where"], grade=g, critic=j["critic"], maker=by[j["critic"]]["maker"], view=v))
        lost = [n for n in j["scenes"] if n not in seen]
        if lost:
            odd.append(f"{j['job']}: no line about {', '.join(lost[:6])}{' ...' if len(lost) > 6 else ''}")
    return F, odd


# ------------------------------------------------------------------ equal findings once
PUSH = re.compile(r"glid|slid|\blift|sink|rises|rising|float|stiff|cut-?out|as one|one piece|without a push|nothing push|travel|drift|frozen|only the mouth|does not (move|react)", re.I)
IDLE = set("the a an and of with at in on his her their its he she they it is are to from by for one both all each other man woman men women person people that this".split())
SAME = .3                                                      # how alike two sentences must be, 0 to 1


def kind(f):
    if f["view"] == "cuts" and "in the drawing" not in f["fault"].lower():
        return "cut"
    return "push" if f["view"] == "clip" or PUSH.search(f["fault"]) else "still"


def side(f):
    t = f"{f['where']} {f['fault']}".lower()
    a, b = bool(re.search(r"\bleft\b", t)), bool(re.search(r"\bright\b", t))
    return "l" if a and not b else "r" if b and not a else ""


def weights(F):
    """For each sentence its words, a rare word heavier than a common one."""
    D = [Counter(w[:5] for w in re.findall(r"[a-z]{3,}", f"{f['fault']} {f['where']} {f['where']} {f['person']}".lower()) if w not in IDLE) for f in F]
    many, out = Counter(w for d in D for w in d), []
    for d in D:
        v = {w: (1 + math.log(n)) * math.log(1 + len(F) / many[w]) for w, n in d.items()}
        long = math.sqrt(sum(x * x for x in v.values())) or 1
        out.append({w: x / long for w, x in v.items()})
    return out


def grouped(F):
    """The same fault in other words goes into one group. Careful: two that are kept apart cost a glance, two that are thrown together can cost a fault.
    One critic with one kind of picture does not say the same thing twice, left is not right, and everybody in a group must fit everybody else."""
    order = sorted(range(len(F)), key=lambda i: (F[i]["scene"], -F[i]["grade"], F[i]["frame"], F[i]["fault"]))
    W, G = weights(F), []
    fits = lambda i, k: (F[i]["scene"] == F[k]["scene"] and (F[i]["critic"], F[i]["view"]) != (F[k]["critic"], F[k]["view"]) and {side(F[i]), side(F[k])} != {"l", "r"}
                         and sum(x * W[k].get(w, 0) for w, x in W[i].items()) >= SAME)
    for i in order:
        g = next((g for g in G if all(fits(i, k) for k in g)), None)
        g.append(i) if g else G.append([i])
    return [[F[i] for i in g] for g in G]


# ------------------------------------------------------------------ somebody has no quota: the next one, or a gap that everybody can see
def order_of(s, by, view, not_these=()):
    """Who can take this kind of picture now, in the order of "who"."""
    names = dict.fromkeys([*s["who"].get(view, []), *(by if view != "second_look" else ())])
    return [by[n] for n in names if n in by and usable(by[n]) and n not in not_these and (view == "second_look" or view in by[n]["views"])]


def hand_on(D, P, j, s, by, why, to=None):
    """The work of a critic that refuses goes to the next one for the SAME kind of picture. Another kind is not the same check: then it is a gap."""
    a, v = j["critic"], j["view"]
    P[("jobs", "jobs2")[v == "second"]].remove(j)
    if v == "second":
        left = give_claims(D, P, {c: P["claims"][c] for c in j["scenes"]}, s, by, a)
        if left:
            P["gaps"].append(dict(view="second look", critic=a, scenes=left, why=why))
        return
    if v == "exam":                                            # an exam is about this critic and nobody else
        P["gaps"].append(dict(view="exam", critic=a, scenes=j["scenes"], why=why))
        return
    can = [to] if to else order_of(s, by, v, (a,)) if by[a].get("if_refuses", "next") == "next" else []
    if not can:
        P["gaps"].append(dict(view=v, critic=a, scenes=j["scenes"], why=why))
        return
    v2 = v if v in can[0]["views"] else "strip"
    names = [n for n in j["scenes"] if not any(q["critic"] == can[0]["name"] and q["view"] == v2 and n in q["scenes"] for q in P["jobs"])]
    if names:
        P["jobs"] += view_jobs(D, P, v2, can[0], names, f"-for-{j['job']}")
    P["moved"].append(f"{v}: {can[0]['name']} instead of {a}" + (f", as {v2}" if v2 != v else "") + f" ({why})")


# ------------------------------------------------------------------ the second look: another maker tries to refute
def evidence(D, P, g, c, cache={}):
    """What the refuting critic sees: the cut, the clip or twelve drawings for a movement, otherwise the drawing itself, whole and in halves."""
    B, f = D / "pictures", g[0]
    q = P["scenes"][f["scene"]]
    if kind(f) == "cut":
        have = rd.pictures("cuts", B, q["clip"])
        if have:
            return have
    if kind(f) == "push":
        film = B / f"{f['scene']}-clip.mp4"
        if "clip" in c["views"] and film.is_file():
            return [film]
        a, b = q["first"], q["last"]
        start = min(max(a, a + (f["frame"] - a - 6) // 12 * 12), max(a, b - 22))
        p, F = B / f"{f['scene']}-from-{start}.jpg", [k for k in range(start, start + 24, 2) if k <= b]
        out, wide = [p], rd.WIDE // 3
    else:
        p, F = B / f"{f['scene']}-at-{f['frame']}.jpg", [f["frame"]]
        out, wide = [p, *(p.with_name(f"{p.stem}-{k}.jpg") for k in "ab")], rd.WIDE
    if all(x.exists() for x in out):
        return out
    src = cache[q["path"]] if q["path"] in cache else cache.setdefault(q["path"], fc.Source(q["path"]))
    n = lambda k: src.numbers[k - q["base"]]
    I = src.grab([n(k) for k in F], wide)
    cells = [rd.under(I[n(k)], str(k)) for k in F if n(k) in I]
    if kind(f) == "push":
        while len(cells) % 3:
            cells.append(np.full_like(cells[0], rd.PAPER))
        rd.save(p, np.vstack([np.hstack(cells[i:i + 3]) for i in range(0, len(cells), 3)]))
        return out
    rd.save(p, cells[0])
    w = round(src.w * .625)
    for path, x, which in ((out[1], 0, "left half"), (out[2], src.w - w, "right half")):
        rd.save(path, rd.under(src.grab([n(F[0])], rd.WIDE, (x, 0, w, src.h))[n(F[0])], f"{F[0]}, {which}"))
    return out


def give_claims(D, P, C, s, by, not_this=""):
    """Every claim goes to a critic of another maker than those who said it; with only one maker, to a fresh one. -> claims that nobody can take"""
    can, heap = order_of(s, by, "second_look", (not_this,)), defaultdict(list)
    if not can:
        return list(C)
    for cid, g in C.items():
        said = {f["maker"] for f in g}
        c = next((c for c in can if c["maker"] not in said), next((c for c in can if c["maker"] != g[0]["maker"]), can[0]))
        heap[c["name"]].append((cid, g))
    text = (rd.TEXTS / "task-refute.txt").read_text(encoding="utf-8")
    for n, L in heap.items():
        for part in pieces(L, ONE_CALL):
            pics, rows, who = [], [], {}
            for cid, g in part:
                e, f = evidence(D, P, g, by[n]), g[0]
                pics += [p for p in e if p not in pics]
                rows.append(f"{cid} | {f['scene']}, frame {f['frame']} | {f['person']} | {f['fault']} | {f['where']} | look at: {', '.join(p.name for p in e)}")
                who[f["scene"]] = P["own"].get(f["scene"]) or P["own"].get(P["scenes"][f["scene"]]["clip"], "")
            story = "\n".join(filter(None, [P["rest"], *(f"{k}: {t}" for k, t in who.items() if t)])) or "Nobody has written it down. Describe everybody by what you see."
            t = text.replace("[STORY]", story).replace("[PICTURES]", "\n".join(f"    {p}" for p in pics) + "\n\nTHE CLAIMS (claim | scene, frame | who | what is said to be wrong | where | what to look at)\n" + "\n".join(rows))
            P["count"] = P.get("count", 0) + 1
            P["jobs2"].append(dict(write_job(D, f"second-{n}-{P['count']}", by[n], t, [cid for cid, _ in part], pics, "second"), view="second"))
    return []


def second_jobs(D, P, s, by):
    """New findings of this grade or worse become claims. Those of an earlier run keep their number and their verdict."""
    known = {json.dumps(f, sort_keys=True) for g in P["claims"].values() for f in g}
    new = {}
    for g in grouped(findings(D, P, by)[0]):
        if g[0]["grade"] >= P["second_look"] and not any(json.dumps(f, sort_keys=True) in known for f in g):
            new[f"C{len(P['claims']) + 1:03d}"] = g
            P["claims"][f"C{len(P['claims']) + 1:03d}"] = g
    if new:
        left = give_claims(D, P, new, s, by)
        if left:
            P["gaps"].append(dict(view="second look", critic="everybody", scenes=left, why="no critic can be used now"))
    save(D, P)


def verdicts(D, P):
    V = {}
    for j in P["jobs2"]:
        f = D / "second" / f"{j['job']}.csv"
        for r in table(f.read_text(encoding="utf-8-sig", errors="replace"), ["claim", "verdict", "grade", "note"]) if f.is_file() else ():
            c, v = r["claim"].strip().upper(), r["verdict"].lower()
            if c in j["scenes"]:
                V[c] = dict(verdict="refuted" if v.startswith(("refut", "not", "false")) else "open" if v.startswith(("open", "doubt")) else "stands", grade=int((re.findall(r"[1-3]", r["grade"]) or ["0"])[0]), note=r["note"], critic=j["critic"])
    return V


# ------------------------------------------------------------------ run and report
def do(D, jobs, by):
    """Starts the open calls that a program can start, each one once. Who says that the quota is empty is not asked again. -> {job: what went wrong}, {critic: until when}"""
    B, bad, empty = D / "pictures", {}, {}
    columns = {"second": ["claim", "verdict", "grade", "note"], "exam": ["picture", "wrong", "fault", "where", "grade"]}

    def one(j):
        c, t = by[j["critic"]], time.time()
        if c["name"] in empty:
            bad[j["job"]] = "not asked, no quota left"
            return
        out = D / "raw" / f"{j['job']}.txt"
        text, why = call(c, D / "pages" / f"{j['job']}.txt", [B / p for p in j["pictures"]], B, out, 60 * c.get("minutes", 10))
        out.write_text(text or why, encoding="utf-8")
        cols = columns.get(j["view"], ["clip", "second" if j["view"] == "clip" else "frame", "person", "fault", "where", "grade"])
        rows = table(text, cols)
        if rows:
            with open(D / j["kind"] / f"{j['job']}.csv", "w", newline="", encoding="utf-8") as h:
                w = csv.DictWriter(h, cols)
                w.writeheader()
                w.writerows(rows)
        else:
            said = f"{why} {text[-3000:]}"
            if REFUSED.search(said):
                until, sure = reset_time(said)
                empty[c["name"]] = f"{until:%Y-%m-%d %H:%M}"
                bad[j["job"]] = f"no quota left until {empty[c['name']]}" + ("" if sure else " (it did not say when; an hour is my guess)")
            else:
                bad[j["job"]] = why or f"no table in its answer: {fc.last(text)[:160]}"
        print(f"  {time.strftime('%H:%M')} {j['job']}: " + (f"{len(rows)} lines" if rows else f"NO ANSWER, {bad[j['job']][:160]}") + f", {time.time() - t:.0f} s", flush=True)
    pools = {n: ThreadPoolExecutor(max(1, by[n].get("at_once", 1))) for n in {j["critic"] for j in jobs}}
    for q in [pools[j["critic"]].submit(one, j) for j in jobs]:
        q.result()
    for p in pools.values():
        p.shutdown()
    return bad, empty


def missing(D, jobs):
    return [j for j in jobs if not (D / j["kind"] / f"{j['job']}.csv").is_file()]


def gap_line(g):
    n = g["scenes"]
    what = {"second look": f"{len(n)} findings had no second look", "exam": f"no exam of {g['critic']}"}.get(g["view"], f"NOBODY LOOKED AT: {g['view']} ({VIEWS.get(g['view'], '')}) of {', '.join(n[:8])}{' ...' if len(n) > 8 else ''}")
    return f"{what}. {g['critic']}: {g['why']}"


def run(argv):
    ap = argparse.ArgumentParser(prog="reading.py critics run")
    ap.add_argument("folder")
    ap.add_argument("--instead", action="append", default=[])
    ap.add_argument("--gaps", action="store_true")
    ap.add_argument("--go-on", action="store_true")
    ap.add_argument("--settings")
    o = ap.parse_args(argv)
    D, P = load(o.folder)
    s, path = settings(o.settings or P["settings"])
    by = {c["name"]: c for c in s["critics"]}
    if o.gaps:                                                 # the quota is back, or somebody new is on
        old, P["gaps"] = P["gaps"], []
        for g in old:
            can = [by[g["critic"]]] if g["critic"] in by and usable(by[g["critic"]]) else order_of(s, by, "second_look" if g["view"] == "second look" else g["view"])
            if g["view"] == "exam":
                P["jobs"] += [exam_job(D, can[0])] if can and can[0]["name"] == g["critic"] else []
            elif g["view"] == "second look":
                left = give_claims(D, P, {c: P["claims"][c] for c in g["scenes"]}, s, by)
                P["gaps"] += [dict(g, scenes=left)] if left else []
            elif can:
                P["jobs"] += view_jobs(D, P, g["view"], can[0], g["scenes"], f"-gap{len(P['jobs'])}")
            else:
                P["gaps"].append(g)
    for x in o.instead:
        a, _, b = x.partition("=")
        if a not in by or b not in by or not usable(by[b]):
            stop(f"--instead {x}: both names must stand in {path.name}, and '{b}' must be on and have quota.")
        for g in [g for g in P["gaps"] if g["critic"] == a and g["view"] in VIEWS]:
            P["gaps"].remove(g)
            P["jobs"] += view_jobs(D, P, g["view"] if g["view"] in by[b]["views"] else "strip", by[b], g["scenes"], f"-gap{len(P['jobs'])}")
        for j in [*missing(D, P["jobs"]), *missing(D, P["jobs2"])]:
            if j["critic"] == a:
                hand_on(D, P, j, s, by, "changed by hand", by[b])
    save(D, P)
    for heap in ("jobs", "jobs2"):
        if heap == "jobs2":
            if not P["second_look"]:
                break
            second_jobs(D, P, s, by)
        told, tried, bad = set(), set(), {}
        while True:                                            # ends: a critic can run out of quota only once, and no call is made twice in one run
            for j in missing(D, P[heap]):                      # who has none is not even asked
                if refused(by[j["critic"]]):
                    hand_on(D, P, j, s, by, f"no quota until {refused(by[j['critic']])}")
            save(D, P)
            todo = missing(D, P[heap])
            yours = [j for j in todo if by[j["critic"]]["how"] == "sub-agent" and j["job"] not in told]
            if yours:
                print("START NOW, side by side, each one a fresh sub-agent that knows nothing:")
                for j in yours:
                    print(f"  model {by[j['critic']].get('model', '?')}: \"Read the page {D / 'pages' / (j['job'] + '.txt')} and do what it says. Read nothing else but its pictures.\"", flush=True)
                told |= {j["job"] for j in yours}
            mine = [j for j in todo if by[j["critic"]]["how"] == "command" and j["job"] not in tried]
            tried |= {j["job"] for j in mine}
            wrong, empty = do(D, mine, by)
            bad.update({j: why for j, why in wrong.items() if by[next(q["critic"] for q in mine if q["job"] == j)]["name"] not in empty})
            for n, until in empty.items():
                by[n]["no_quota_until"] = until
            if not empty:
                break
            note(path, {n: dict(no_quota_until=t) for n, t in empty.items()})
        lost = missing(D, P[heap])
        if lost and not o.go_on:
            subs = sum(by[j["critic"]]["how"] == "sub-agent" for j in lost)
            rows = [f"{j}: {why}" for j, why in bad.items()] + (["Run again asks them once more. To give their work to somebody else: --instead NAME=OTHER"] if bad else [])
            return fc.tell([1], f"{len(lost)} answer(s) are missing" + (f", {subs} of them from sub-agents" if subs else "") + f". When they are there: reading.py critics run {o.folder}", rows + P["moved"] + [gap_line(g) for g in P["gaps"]])
    then = "mark" if any(j["view"] == "exam" for j in P["jobs"]) else "report"
    return fc.tell(P["gaps"], ("all is done" if not P["gaps"] else "done, with gaps") + f". Now: reading.py critics {then} {o.folder}",
                   P["moved"] + [gap_line(g) for g in P["gaps"]] + (["To close the gaps when the quota is back: --gaps. Or now, with the strip of nine for a clip: --instead NAME=OTHER"] if P["gaps"] else []))


def report(argv):
    ap = argparse.ArgumentParser(prog="reading.py critics report")
    ap.add_argument("folder")
    ap.add_argument("--least", type=int, default=2)
    ap.add_argument("--settings")
    o = ap.parse_args(argv)
    D, P = load(o.folder)
    by = {c["name"]: c for c in settings(o.settings or P["settings"])[0]["critics"]}
    F, odd = findings(D, P, by)
    V, name = verdicts(D, P), lambda f: json.dumps(f, sort_keys=True)
    claimed = {name(f) for g in P["claims"].values() for f in g}
    keep, out = [], []
    for cid, g in [*P["claims"].items(), *(("", g) for g in grouped([f for f in F if name(f) not in claimed]))]:
        v, f = V.get(cid), g[0]
        row = dict(claim=cid, scene=f["scene"], frame=f["frame"], grade=(v["grade"] or f["grade"]) if v and v["verdict"] == "stands" else f["grade"], person=f["person"], fault=f["fault"], where=f["where"],
                   said_by=", ".join(dict.fromkeys(x["critic"] for x in g)), in_other_words=" / ".join(dict.fromkeys(x["fault"] for x in g[1:])), second_look=v["verdict"] if v else "", by=v["critic"] if v else "", note=v["note"] if v else "")
        (out if v and v["verdict"] == "refuted" else keep).append(row)
    order = lambda r: (-r["grade"], -len(r["said_by"].split(", ")), r["scene"], r["frame"])
    for file, R in (("artist.csv", keep), ("refuted.csv", out)):
        with open(D / file, "w", newline="", encoding="utf-8") as h:
            w = csv.DictWriter(h, "claim scene frame grade person fault where said_by in_other_words second_look by note".split())
            w.writeheader()
            w.writerows(sorted(R, key=order))
    line = lambda r: f"{r['scene']} {r['frame']} [{r['grade']}] {r['person']} | {r['fault']} | {r['where']} ({r['said_by']}" + (f"; {r['second_look']}: {r['note']}" if r["second_look"] else "") + ")"
    show = [r for r in sorted(keep, key=order) if r["grade"] >= o.least]
    rows = [line(r) for r in show[:40]] + ([f"... and {len(show) - 40} more in artist.csv"] if len(show) > 40 else [])
    if out:
        rows += [f"REFUTED, {len(out)}. Read those of grade 3 yourself, the second look can be wrong too:"] + [line(r) for r in sorted(out, key=order)[:8]]
    lost = [j["job"] for j in missing(D, P["jobs"]) + missing(D, P["jobs2"])]
    look = [gap_line(g) for g in P["gaps"]] + ([f"no answer yet from {', '.join(lost)}"] if lost else []) + P["moved"] + odd
    rows += [q] if (q := put_together([f["fault"] for f in F])) else []
    never = [v for v in VIEWS if v not in {j["view"] for j in P["jobs"]} | {g["view"] for g in P["gaps"]}]
    return fc.tell(look, f"{len(F)} findings of {len({f['critic'] for f in F})} critic(s) are {len(keep) + len(out)} different ones: {len(keep)} for the artist ({D / 'artist.csv'}), {len(out)} refuted ({D / 'refuted.csv'}).", look + rows,
                   (f"Not in this budget: {', '.join(never)}. " if never else "") + MEASURE)


# ------------------------------------------------------------------ one drawing, or put together out of parts?
# In some thousand answers of blind judges 47 of 100 faults named on people drawn by a program said, in ever new words, that they are PUT TOGETHER: the hair sits on the skull like a cap, the face is a mask, the sleeve is hung on. Of finished series 20. No single one of these words helps the artist, their share does
PUT = {"pasted": r"past(?:ed|es)\b|glued|stuck[- ]on|stick(?:er|s? on)|laid (?:on|over)|patch|added on|attached|tacked|stamped|dropped (?:in|on)|sits? (?:on|over) (?:the|his|her|its) (?:head|skull|face)",
       "cut out": r"cut-?\s?outs?|paper|cardboard|\bcard\b|flat plate|\bslabs?\b|\bplates?\b|\bpanels?\b|plank|board\b", "cap": r"\bcaps?\b|helmet|\bwigs?\b|\bshell\b|hairpiece", "mask": r"\bmask",
       "jointed": r"hing(?:e|ed|es)\b|jointed|puppet|\bdolls?\b|mannequin|segment|separate (?:pieces|parts|shapes|blocks|objects)|assembled|modular|bolted|plugged|screwed|stacked",
       "apart": r"detach|disconnect|not connect|do(?:es)? not (?:join|connect|grow|meet|belong|attach)|unconnected|float(?:s|ing)?\b|hover|\bseam|no transition|without (?:any )?(?:transition|root)", "tube": r"\btubes?\b|\bpipes?\b|\bhose|cylinder|sausage|balloon|inflated"}
JOINTS = {"the hair on the head": r"\bhair|fringe|\blocks?\b|curls?|\bbun\b|parting|\bfur\b|\bmane\b", "beard or brow on the skin": r"moustache|mustache|beard|whisker|\bbrows?\b", "the face on the neck and collar": r"\bjaw|cheek|\bneck|\bchin|collar", "the arm at the shoulder": r"\barms?\b|sleeve|elbow|shoulder",
          "the hand on the arm": r"\bhands?\b|finger|wrist|thumb|cuff|\bpaws?\b", "the legs on the trunk": r"torso|waist|\bhips?\b|\blegs?\b|\bboots?\b|\bfeet\b|\bfoot\b|trunk|knee", "the clothes on the body": r"coat|dress|skirt|jacket|uniform|waistcoat|trousers|cloth", "the figure in its surroundings": r"background|\bwall|\bfloor|\broom|ground|figures? (?:sits?|stands?)"}
FINISHED, LEAST_SAID = 20, 8                                   # of 100 faults named on frames of finished series; fewer sentences than this say nothing


def says_put(t):
    """Does this sentence say that something is put together? What a professional would do instead does not count"""
    t = re.split(r"\b(?:a|the) (?:professional|pro|studio|master)s? (?:would|draws?)|\bshould\b", str(t).lower())[0]
    return t if any(re.search(r, t) for r in PUT.values()) else ""


def put_together(ours, real=()):
    """One line for the report of every ranking and every blind round, or "" if too little was said. ours: what judges have written about your pictures, as a list, or {version: list}; real: about finished frames in the same looks"""
    G = {k: [t for t in L if str(t).strip()] for k, L in (ours if isinstance(ours, dict) else {"": ours}).items()}
    G = {k: L for k, L in G.items() if len(L) >= LEAST_SAID}
    if not G:
        return ""
    of = lambda L: round(100 * sum(bool(says_put(t)) for t in L) / len(L))
    R = [t for t in real if str(t).strip()]
    hit = [p for L in G.values() for t in L if (p := says_put(t))]
    at = Counter(k for t in hit for k, r in JOINTS.items() if re.search(r, t)).most_common(3)
    return (f"Put together out of parts instead of drawn as one: so say {', '.join(f'{k} ' * bool(k) + str(of(L)) for k, L in G.items())} of 100 judgements ({sum(map(len, G.values()))} read); frames of finished series {FINISHED}" + (f", the real ones of this round {of(R)}" if len(R) >= LEAST_SAID else "") + "."
            + (" Most often: " + ", ".join(f"{k} {v}" for k, v in at) + "." if at else ""))


# ------------------------------------------------------------------ the judges
class Judges:
    """Strangers who give marks to stills or choose between them. One place for all who ask such a thing: stylekit/blind.py (among real frames) and rank.py (two by two). They are the critics of critics.json that are on and are started by a command,
    in the order of "judge" in its "who". When the allowance of one is used up nobody asks him on, and the next one takes over. Two judges have two scales: whoever compares answers asks one judge for all of them (blind.Round.look)."""

    def __init__(s, given=None, name=None):
        S, s.settings = settings(given)
        first = S.get("who", {}).get("judge", [])
        s.all = sorted((c for c in S["critics"] if c["how"] == "command" and (c["name"] == name if name else c["on"])), key=lambda c: first.index(c["name"]) if c["name"] in first else len(first))
        s.out, s.lock = {}, threading.Lock()                   # {name: why he is asked nothing more}

    def now(s):
        """Whose turn is it? None: nobody is left"""
        with s.lock:
            return next((c for c in s.all if c["name"] not in s.out and not refused(c) and there(c)[0]), None)

    def leave(s, c, why):
        with s.lock:
            s.out.setdefault(c["name"], why)

    def ask(s, c, folder, text, files):
        """One question to one of them -> (his answer as a dictionary or None, what went wrong; "no quota": ask the next one). The page and what he said stay in the folder"""
        folder = Path(folder)
        if c["name"] in s.out:
            return None, "no quota" if "quota" in s.out[c["name"]] else s.out[c["name"]]
        if c.get("sheet") and len(files) > 1:                  # every picture that he opens costs him a step
            sheet(files, folder / "pictures.jpg")
            files, names = [folder / "pictures.jpg"], f"The pictures are the numbered frames of ONE file, {folder / 'pictures.jpg'}: {len(files)} frames, two in a row, the number of each stands above it at the left. Look closely at every frame."
        else:
            names = "The pictures in order: " + ", ".join(Path(f).name for f in files) + "."
        (folder / "page.txt").write_text(f"{names} {c.get('say', '')}\n{text}\n", encoding="utf-8")
        said, why = call(c, folder / "page.txt", files, folder, folder / "answer.txt", 60 * c.get("minutes", 8))
        try:
            return json.loads(said[said.index("{"):said.rindex("}") + 1]), ""
        except ValueError:
            pass
        if REFUSED.search(why + said[-3000:]):                 # an empty quota looks like a bad answer if nobody says it. We once went on asking for an hour
            t, sure = reset_time(why + said[-3000:])
            with s.lock:
                if c["name"] not in s.out:
                    s.out[c["name"]] = f"The quota of {c['name']} is empty until {t:%Y-%m-%d %H:%M}" + ("" if sure else " (it did not say when; an hour is my guess)")
                    note(s.settings, {c["name"]: dict(no_quota_until=f"{t:%Y-%m-%d %H:%M}")})
            return None, "no quota"
        return None, why or "no JSON in the answer"


def sheet(files, to, each=960):
    """All pictures in two columns, each with its number above it"""
    T, h = [], round(each * 9 / 16) + 46
    for n, f in enumerate(files, 1):
        im, t = rd.cv2.imread(str(f)), np.full((h, each, 3), 24, np.uint8)
        k = min(each / im.shape[1], (h - 46) / im.shape[0])
        q = rd.cv2.resize(im, None, fx=k, fy=k, interpolation=rd.cv2.INTER_AREA if k < 1 else rd.cv2.INTER_CUBIC)[:h - 46, :each]
        x = (each - q.shape[1]) // 2
        t[46:46 + q.shape[0], x:x + q.shape[1]] = q
        rd.cv2.putText(t, str(n), (10, 36), 0, 1.15, (255, 255, 255), 2, 16)
        T.append(t)
    T += [np.full_like(T[0], 24)] * (len(T) % 2)
    rd.cv2.imwrite(str(to), np.vstack([np.hstack(T[i:i + 2]) for i in range(0, len(T), 2)]), [rd.cv2.IMWRITE_JPEG_QUALITY, 90])


# ------------------------------------------------------------------ the exam of the skill
def exam_job(D, c):
    pics = sorted((D / "pictures").glob("*.jpg"))
    text = (HOME / "critics-exam" / "page.txt").read_text(encoding="utf-8").replace("[PICTURES]", "\n".join(f"    {p}" for p in pics)).replace("[ANSWERS]", str(D / "answers" / f"exam-{c['name']}.csv"))
    return dict(write_job(D, f"exam-{c['name']}", c, text, [p.stem for p in pics], pics, "answers"), view="exam")


def exam(argv):
    ap = argparse.ArgumentParser(prog="reading.py critics exam")
    ap.add_argument("folder")
    ap.add_argument("names", nargs="*")
    ap.add_argument("--settings")
    o = ap.parse_args(argv)
    s, path = settings(o.settings)
    who = [c for c in s["critics"] if (c["name"] in o.names if o.names else c["on"])]
    D = Path(o.folder).resolve()
    if not who or len(who) < len(o.names):
        stop(f"names in {path.name} are: {', '.join(c['name'] for c in s['critics'])}.")
    if (D / "plan.json").exists():
        stop(f"'{o.folder}' holds an exam already. Take a new folder.")
    for k in ("pictures", "answers", "pages", "raw"):
        (D / k).mkdir(parents=True, exist_ok=True)
    for p in (HOME / "critics-exam" / "pictures").glob("*.jpg"):
        shutil.copy(p, D / "pictures" / p.name)
    P = dict(settings=str(path), budget="exam", second_look=0, own={}, rest="", scenes={}, jobs2=[], claims={}, gaps=[], moved=[], jobs=[exam_job(D, c) for c in who])
    save(D, P)
    return fc.tell([], f"{len(P['jobs'])} critic(s), one call each, {len(P['jobs'][0]['pictures'])} pictures. The key stays in the skill. Now: reading.py critics run {o.folder}")


def mark(argv):
    ap = argparse.ArgumentParser(prog="reading.py critics mark")
    ap.add_argument("folder")
    o = ap.parse_args(argv)
    D, P = load(o.folder)
    with open(HOME / "critics-exam" / "key.csv", newline="", encoding="utf-8") as h:
        K = {r["picture"]: r for r in csv.DictReader(h)}
    rows = []
    for j in P["jobs"]:
        f = D / "answers" / f"{j['job']}.csv"
        if not f.is_file():
            rows.append(f"{j['critic']}: no answer")
            continue
        A = {re.sub(r"\D", "", r["picture"]).zfill(2): r for r in table(f.read_text(encoding="utf-8-sig"), ["picture", "wrong", "fault", "where", "grade"])}
        said = {k: k in A and A[k]["wrong"].lower().startswith("y") for k in K}
        named = {k: said[k] and bool(re.search(r["words"], f"{A[k]['fault']} {A[k]['where']}", re.I)) for k, r in K.items() if r["words"]}
        clean = [k for k, r in K.items() if not r["words"]]
        rows.append(f"{j['critic']}: named {sum(named.values())} of {len(named)} faults; {sum(said[k] for k in clean)} false alarms on {len(clean)} clean pictures" + (f"; without an answer: {', '.join(k for k in K if k not in A)}" if set(K) - set(A) else ""))
        rows += [f"    {k} {'NOT NAMED' if not named[k] else 'named'}: {K[k]['fault']}" + (f"   it said: {A[k]['fault'][:110]}" if said[k] and not named[k] else "") for k in named if not named[k]]
        rows += [f"    {k} FALSE ALARM: {A[k]['fault'][:140]}" for k in clean if said[k]]
    return fc.tell([], f"exam in {o.folder}", rows, "whether an answer means the planted fault. It looks for words. Read the answers beside 'NOT NAMED' yourself.")


COMMANDS = dict(init=init, check=check, plan=plan, run=run, report=report, exam=exam, mark=mark)


def main(argv):
    if not argv or argv[0] not in COMMANDS:
        print(__doc__)
        return 0 if argv and argv[0] in ("-h", "--help") else 2
    return COMMANDS[argv[0]](argv[1:])


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
