#!/usr/bin/env python3
"""The hooks of the plugin (hooks/hooks.json, hooks/guard.sh, scripts/guard.py): every way they can answer, with a line that this program plays, and once with the real one. About twenty seconds, costs nothing."""
if __name__ == "__main__":
    import right_python; right_python.go()
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLUGIN, EXAMPLE, bad = HERE.parents[2], HERE.parent / "assets" / "example-film", 0
work = Path(tempfile.mkdtemp(prefix="guard-")).resolve()
if not (PLUGIN / "hooks").is_dir():
    sys.exit(print("the skill alone, without the plugin: there are no hooks here to test") or 0)

# the plugin once more, with a line that says what the test wants: LINE.json beside the film {"next": {...}, "gate": [code, "text"]}
fake = work / "plugin"
(fake / "skills/cel-animation/scripts").mkdir(parents=True)
shutil.copytree(PLUGIN / "hooks", fake / "hooks")
shutil.copy(HERE / "guard.py", fake / "skills/cel-animation/scripts")
shutil.copy(HERE / "books.py", fake / "skills/cel-animation/scripts")
(fake / "skills/cel-animation/scripts/line.py").write_text('''import json, sys
from pathlib import Path
what, home = sys.argv[1], Path(sys.argv[2])
q = json.loads((home / "LINE.json").read_text())
with open(home / "asked.txt", "a") as h: h.write(" ".join(sys.argv[1:]) + "\\n")
if q.get("breaks"): raise SystemError("broken")
if what == "next": print(json.dumps(q["next"]))
if what == "gate":
    print(q["gate"][1])
    if "then" in q: (home / "LINE.json").write_text(json.dumps(q["then"]))
    sys.exit(q["gate"][0])
''', encoding="utf-8")


def ok(what, yes, more=""):
    global bad
    bad += not yes
    print(f"{'  good' if yes else '  BAD '}  {what}" + (f"   {str(more)[:900]}" if not yes else ""), flush=True)


def film(name, **line):
    h = work / name
    for d in ("boards", "charts", "out/line/orders"):
        (h / d).mkdir(parents=True)
    (h / "cel").write_text("#!/bin/sh\n")
    (h / "charts/ann.json").write_text("{}")
    says(h, **line)
    return h


STEP = lambda step, **q: {"step": step, "why": "of a reason", "do": f"cel line {step}", "shots": ["101", "102"], "faults": [], "measure": [], "look": [], "passed": 0, "of": 2, **q}
FAULT = [{"gate": "seam", "key": "102-ann", "say": "the cuff lies on the sleeve like a sticker"}]


def says(h, **line):
    (h / "LINE.json").write_text(json.dumps(line))


def hook(event, plugin=fake, cwd="/", **j):
    r = subprocess.run(["sh", str(plugin / "hooks/guard.sh"), event], input=json.dumps({"cwd": str(cwd), "session_id": f"s-{Path(str(cwd)).name}", "prompt_id": "p1", **j}), capture_output=True, text=True, cwd="/", env={**os.environ, "TMPDIR": str(work / "tmp"), "PYTHONDONTWRITEBYTECODE": "1"})
    try:
        return json.loads(r.stdout) if r.stdout.strip() else {}
    except ValueError:
        return {"not json": r.stdout + r.stderr}


inside = lambda q, k: q.get("hookSpecificOutput", {}).get(k, "")
asked = lambda h: (h / "asked.txt").read_text().splitlines() if (h / "asked.txt").exists() else []


def near():
    """Where is the film?"""
    t = time.time()
    q = [hook("before", cwd=Path.home(), tool_name="Bash", tool_input={"command": "git status && ls /usr/bin"}) for _ in range(3)]
    s = (time.time() - t) / 3
    h = film("a film with a space", next=STEP("repair", faults=FAULT))
    deny = dict(tool_name="Write", tool_input={"file_path": str(h / "out/line/gates/seam.json")})
    c = lambda say: dict(tool_name="Bash", tool_input={"command": say})
    plain = film("near", next=STEP("repair", faults=FAULT))
    ways = {"from the folder of the film": hook("before", cwd=plain, **c("./cel night print . --anyway 'the client is waiting here'")), "from outside, with the whole path": hook("before", **c(f"{plain}/cel night print {plain} --anyway 'the client is waiting here'")),
            "from the folder above": hook("before", cwd=work, **c("near/cel night print near --anyway 'the client is waiting here'")), "by the file that is written": hook("before", **deny),
            "by the folder that the command goes into first": hook("before", **c(f"cd {plain} && ./cel night print . --anyway 'the client is waiting here'")), "also in the second line": hook("before", **c(f"echo start\ncd {plain}; sh cel night print . --anyway 'the client is waiting here'"))}
    return [("no film near: silent", not any(q), q), (f"and over in {s * 1000:.0f} thousandths of a second", s < .4, s)] + [(f"the film is found {k}", bool(inside(q, "permissionDecision")), q) for k, q in ways.items()]


def marked():
    h = film("marked", next=STEP("measure"))
    e = dict(cwd=h, tool_name="Edit", tool_input={"file_path": str(h / "charts/ann.json")})
    first = hook("before", **e)
    (h / "charts/ann.json").write_text('{"a": 1}')
    said = hook("changed", **e)
    (h / "charts/ann.json").write_text('{"a": 22}')
    again = hook("changed", **e)
    (h / "readme.txt").write_text("no drawing")
    return [("a drawing that changed is named, once", not first and "charts/ann.json" in inside(said, "additionalContext") and not again, (first, said, again)), ("no film was asked for that", not asked(h), asked(h))]


def refused():
    h = film("refused", next=STEP("repair", faults=FAULT))
    drawer = dict(cwd=h, agent_type="boa-animation:drawer")
    w = lambda f, **k: hook("before", **{"cwd": h, **k}, tool_name="Edit", tool_input={"file_path": str(h / f)})
    b = lambda say, **k: hook("before", **{"cwd": h, **k}, tool_name="Bash", tool_input={"command": say})
    out = [("nobody writes a result by hand", inside(w("out/line/gates/seam.json"), "permissionDecision") == "deny", ""), ("a helper changes no waiver", inside(w("line.json", **drawer), "permissionDecision") == "deny", ""), ("the conductor may", not w("line.json"), ""),
           ("whoever drew it does not judge it", inside(b("./cel line verdict . seam 102-ann no 'it is fine'", **drawer), "permissionDecision") == "deny", ""), ("a chart may be written", not w("charts/ann.json", **drawer), "")]
    q = b("./cel night print . --anyway 'the client is waiting here'")
    out.append(("printing although a fault stands is the person's word", inside(q, "permissionDecision") == "ask" and "1 faults" in inside(q, "permissionDecisionReason"), q))
    says(h, next=STEP("hand over"))
    out.append(("nothing stands: nobody is asked", not b("./cel night print . --anyway 'the client is waiting here'"), ""))
    own = work / "own machine"
    (own / "shots").mkdir(parents=True)
    (own / "line.json").write_text(json.dumps({"guard": {"watch": ["shots/*.py"], "locked": ["press.py print"], "measure": "test -f good || { echo '102: the arm jumps'; exit 1; }"}}))
    q = hook("before", cwd=own, tool_name="Bash", tool_input={"command": "python3 press.py print all"})
    (own / "good").write_text("")
    return out + [("a film with a machine of its own locks its own print", inside(q, "permissionDecision") == "deny" and "the arm jumps" in inside(q, "permissionDecisionReason"), q), ("and opens it", not hook("before", cwd=own, tool_name="Bash", tool_input={"command": "python3 press.py print all"}), "")]


def outside():
    """A session that stands elsewhere and works in a film: at the end of its turn nothing in the call names that film."""
    own = work / "studio"
    (own / "shots").mkdir(parents=True)
    (own / "shots/a.py").write_text("1")
    (own / "line.json").write_text(json.dumps({"guard": {"watch": ["shots/*.py"], "locked": ["press.py print"], "measure": 'echo "$CEL_EVENT|$CEL_COMMAND|$CEL_CHANGED"; test -f good'}}))
    c, me = dict(tool_name="Bash", tool_input={"command": f"cd {own}; python3 draw.py a"}), dict(session_id="elsewhere")
    hook("before", **me, **c)
    (own / "shots/a.py").write_text("22")
    said, other, a = hook("changed", **me, **c), hook("end", session_id="somebody else"), hook("end", **me)
    lock = hook("before", session_id="x", tool_name="Bash", tool_input={"command": f"cd {own} && python3 press.py print two"})
    (own / "good").write_text("")
    b = hook("end", **me)
    return [("its first change is named", "shots/a.py" in inside(said, "additionalContext"), said), ("the end of its turn is held up, and the check of the film hears what was changed", a.get("decision") == "block" and "end||shots/a.py" in a["reason"], a),
            ("another session is left alone", not other, other), ("a lock tells the check which command waits", inside(lock, "permissionDecision") == "deny" and f"before|cd {own} && python3 press.py print two|" in inside(lock, "permissionDecisionReason"), lock), ("everything has passed: it may stop", not b, b)]


def handed():
    h = film("handed", gate=[1, "FAULT seam 102-ann: the cuff lies on the sleeve like a sticker\nLOOK: 9 pieces"])
    (h / "out/line/orders/given.json").write_text(json.dumps({"drawing-102": {"shots": ["102"], "station": "drawing", "who": "drawer"}}))
    page, t = h / "out/line/orders/drawing-102.md", h / "transcript.jsonl"
    t.write_text(json.dumps({"message": {"content": f"Read {page} and do exactly what it says."}}) + "\n")
    e = dict(cwd=h, agent_type="boa-animation:drawer", agent_transcript_path=str(t))
    one, two, three = (hook("handin", **e) for _ in range(3))
    before = asked(h)
    hook("before", cwd=h, agent_type="boa-animation:drawer", agent_id="a7", tool_name="Read", tool_input={"file_path": str(page)})
    opened = hook("handin", cwd=h, agent_type="boa-animation:drawer", agent_id="a7", agent_transcript_path="/nowhere")
    says(h, gate=[0, "OK, passed"])
    t.write_text(json.dumps({"message": {"content": "What colour has the sea?"}}) + "\n")
    other = hook("handin", **e)
    r = subprocess.run([sys.executable, "-B", str(HERE / "guard.py"), "log", str(h)], capture_output=True, text=True).stdout
    return [("a fault goes back to the helper", one.get("decision") == "block" and "like a sticker" in one["reason"], one), ("twice, and the second time they hear that it is the last", two.get("decision") == "block" and "last time" in two["reason"], two), ("then the page goes to somebody else", not three, three),
            ("the page is known from the moment the helper opens it", opened.get("decision") == "block", opened),
            ("only their shots are measured, up to their station", before == [f"gate {h} 102 until=drawing"] * 3, before), ("a helper without a page is left alone", not other, other), ("it counts what became of it", "1 pages went back" in r and "0 of them passed" in r, r)]


def ended():
    h = film("ended", next=STEP("measure", measure=[["movement", "ann", ["101"]]]), gate=[1, "FAULT"], then={"next": STEP("repair", faults=FAULT), "gate": [1, "FAULT"]})
    e, out = dict(cwd=h), []
    out.append(("nothing was drawn: it may stop", not hook("end", **e) and not asked(h), asked(h)))
    touch = lambda x, **k: ((h / "charts/ann.json").write_text(x), hook("changed", **{**e, **k}, tool_name="Edit", tool_input={"file_path": str(h / "charts/ann.json")}))
    touch("{}"), touch('{"a": 1}')
    out.append(("helpers are at work: it may stop and wait for them", not hook("end", **e, background_tasks=[{"id": 1}]), ""))
    a = hook("end", **e)
    out.append(("what changed is measured at the end of the turn, and the fault keeps it at work", a.get("decision") == "block" and "like a sticker" in a["reason"] and any(x.startswith("gate") for x in asked(h)), (a, asked(h))))
    says(h, next=STEP("look", look=[["seam", "102-ann", ["102"]]]))
    does = lambda: hook("before", **e, tool_name="Bash", tool_input={"command": "./cel line gate ."})
    does()
    b = hook("end", **e, stop_hook_active=True)
    out.append(("no fault, but nobody has looked: that keeps it too, with the command", b.get("decision") == "block" and "looked at by anybody who did not draw" in b["reason"] and "cel line look" in b["reason"], b))
    does()
    c = hook("end", **e)
    does()
    d = hook("end", **e)
    out.append(("three times in one turn, then it may stop, and the person reads what is open", c.get("decision") == "block" and "decision" not in d and "is not finished" in d.get("systemMessage", ""), (c, d)))
    out.append(("after that it is quiet", not hook("end", **e), ""))
    touch('{"a": 22}', prompt_id="p1b")
    f, g = (hook("end", **{**e, "prompt_id": "p1b"}) for _ in range(2))
    out.append(("it was told, did nothing and stops again: it has its reason, and is not told twice", f.get("decision") == "block" and "decision" not in g and "is not finished" in g.get("systemMessage", ""), (f, g)))
    out.append(("only what was changed is asked about", asked(h)[-1] == f"next {h} json charts/ann.json", asked(h)[-1]))
    touch('{"a": 333}', prompt_id="p2")
    says(h, next=STEP("print"))
    out.append(("everything has been looked at: it may stop", not hook("end", **{**e, "prompt_id": "p2"}), ""))
    return out


def broken():
    h = film("broken", breaks=1)
    (h / "charts/ann.json").write_text("{}")
    e = dict(cwd=h, tool_name="Edit", tool_input={"file_path": str(h / "charts/ann.json")})
    hook("changed", **e), (h / "charts/ann.json").write_text('{"a": 1}'), hook("changed", **e)
    q = hook("end", cwd=h)
    off = film("off", next=STEP("repair", faults=FAULT))
    (off / "line.json").write_text('{"guard": false}')
    return [("a guard that breaks holds up nobody and says why in its log", not q and "SystemError" in (h / "out/line/guard.log").read_text(), q), ("switched off it is silent", not hook("before", cwd=off, tool_name="Edit", tool_input={"file_path": str(off / "out/line/gates/seam.json")}), "")]


def real():
    """The line itself, on the example film."""
    h = work / "example"
    shutil.copytree(EXAMPLE, h)
    q = json.loads(subprocess.run([sys.executable, "-B", str(HERE / "line.py"), "next", str(h), "json"], capture_output=True, text=True).stdout.splitlines()[-1])
    out = [("the real line names one step, a reason and a command", q["step"] == "measure" and " gate " in q["do"] and q["of"] == 4 and q["first"] > 0, q)]
    import line
    import material
    M = material.Material(h)
    for file, want in (("charts/ann-turns.json", None), ("cast/ben.json", None), ("boards/1-stop.json", {"101", "102", "103", "104"}), ("sounds/x.wav", {"101", "102", "103", "104"})):
        got = line.touched(M, [file])
        out.append((f"{file} belongs to {', '.join(sorted(got))}", got == (want or {s["shot"] for s in M.shots() if Path(file).stem in [*s["people"], *(t for _, t in s["every"])]}) and got, got))
    return out


def antigravity():
    """What Antigravity (Gemini) sends and reads: root hooks.json, camelCase payloads."""
    def agy_hook(event, cwd="/", **j):
        r = subprocess.run(["sh", str(fake / "hooks/guard.sh"), event], input=json.dumps({"cwd": str(cwd), "conversationId": f"c-{Path(str(cwd)).name}", **j}), capture_output=True, text=True, cwd="/", env={**os.environ, "TMPDIR": str(work / "tmp"), "PYTHONDONTWRITEBYTECODE": "1"})
        try:
            return json.loads(r.stdout) if r.stdout.strip() else {}
        except ValueError:
            return {"not json": r.stdout + r.stderr}

    H = json.loads((PLUGIN / "hooks.json").read_text())["boa-guard"]
    cmds = [h["command"] for k in ("SessionStart", "Stop") for h in H[k]] + [h["command"] for k in ("PreToolUse", "PostToolUse") for g in H[k] for h in g["hooks"]]
    h = film("agy", next=STEP("repair", faults=FAULT))
    (h / "out/line/rounds.csv").write_text("round\n")
    st = agy_hook("start", cwd=h)
    deny = agy_hook("before", cwd=h, toolCall={"name": "write_file", "args": {"Path": str(h / "out/line/gates/seam.json")}})
    ask = agy_hook("before", cwd=h, toolCall={"name": "run_command", "args": {"CommandLine": "./cel night print . --anyway 'wait'"}})
    (h / "charts/ann.json").write_text('{"a": 1}')
    ch = agy_hook("changed", cwd=h, toolCall={"name": "edit_file", "args": {"Path": str(h / "charts/ann.json")}})
    busy = agy_hook("end", cwd=h, fullyIdle=False, continuationActive=False, terminationReason="NO_TOOL_CALL")
    canceled = agy_hook("end", cwd=h, fullyIdle=True, continuationActive=False, terminationReason="USER_CANCELED")
    cont = agy_hook("end", cwd=h, fullyIdle=True, continuationActive=False, terminationReason="NO_TOOL_CALL")
    done_after = agy_hook("end", cwd=h, fullyIdle=True, continuationActive=True, terminationReason="NO_TOOL_CALL")
    return [
        ("root hooks.json calls guard.sh for all four Antigravity events", all(re.fullmatch(r"sh \./hooks/guard\.sh (start|before|changed|end)", c) for c in cmds) and len(cmds) == 4, cmds),
        ("SessionStart injects a systemMessage step", "1 faults stand" in (st.get("injectSteps", [{}])[0].get("systemMessage", {}).get("systemMessage", "")), st),
        ("PreToolUse denies manual gate edits", deny.get("decision") == "deny" and "measured" in deny.get("reason", ""), deny),
        ("PreToolUse asks on --anyway when faults stand", ask.get("decision") == "ask" and "1 faults" in ask.get("reason", ""), ask),
        ("PostToolUse records changes and returns empty object", ch == {}, ch),
        ("Stop stays silent while background tasks run or user cancels", not busy and not canceled, (busy, canceled)),
        ("Stop continues when faults stand, then lets go if nothing was done", cont.get("decision") == "continue" and "like a sticker" in cont.get("reason", "") and not done_after, (cont, done_after)),
    ]


def startup():
    """An empty film or a studio with a custom check still needs a sign of life."""
    h = film("new film", next=STEP("repair", faults=FAULT))
    plain = work / "ordinary folder"
    plain.mkdir()
    studio = work / "custom studio"
    studio.mkdir()
    (studio / "line.json").write_text('{"guard": {"watch": ["shots/*.py"]}}')
    def message(path):
        return inside(hook("start", cwd=path, source="startup"), "additionalContext")
    notice = "boa-animation guard is active."
    new, custom, other = message(h), message(studio), message(plain)
    (h / "out/line/gates").mkdir()
    known = message(h)
    (studio / "line.json").write_text('{"guard": false}')
    off = message(studio)
    return [
        ("the guard names itself in new films and custom studios", new == custom == notice, (new, custom)),
        ("an existing film also gets its next step", known.startswith(notice) and "cel line repair" in known and len(asked(h)) == 1, known),
        ("outside a film or switched off, no startup notice", not other and not off and not (plain / "out").exists(), (other, off)),
    ]


def table():
    """The same five hooks must be discoverable by name in Codex and Claude Code."""
    H, me = json.loads((PLUGIN / "hooks/hooks.json").read_text()), json.loads((PLUGIN / ".claude-plugin/plugin.json").read_text())["name"]
    cmd = [h["command"] for E in H["hooks"].values() for m in E for h in m["hooks"]]
    m = H["hooks"]["SubagentStop"][0]["matcher"]
    there = {f.stem for f in (PLUGIN / "agents").glob("*.md")}
    package = json.loads((PLUGIN / "plugin.json").read_text())
    market = json.loads((PLUGIN / ".agents/plugins/marketplace.json").read_text())
    root = [p["name"] for p in market["plugins"] if p["source"].get("path") == "./"]
    path = package.get("extensions", {}).get("com.openai", {}).get("hooks")
    labels = [h.get("statusMessage", "") for groups in H["hooks"].values() for g in groups for h in g["hooks"]]
    return [("Codex finds the guard under boa-animation@boa-animation", package["name"] == me == market["name"] == "boa-animation" and root == [me] and path == "./hooks/hooks.json", (root, path)),
            ("each event identifies the plugin", set(H["hooks"]) == {"SessionStart", "PreToolUse", "PostToolUse", "SubagentStop", "Stop"} and len(labels) == 5 and all(t.startswith(me + " ") for t in labels), labels),
            ("every hook calls the guard, and with a word it knows", all(re.fullmatch(r'sh "\$\{CLAUDE_PLUGIN_ROOT\}/hooks/guard\.sh" (start|before|changed|handin|end)', c) for c in cmd) and len(cmd) == 5, cmd),
            ("the helpers of the plugin are meant, by the name Claude Code gives them", all(re.search(m, f"{me}:{w}") for w in ("drawer", "planner", "sound-maker")) and not re.search(m, f"{me}:drawing-checker") and {"drawer", "planner", "sound-maker"} <= there, (m, there))]


with ThreadPoolExecutor(4) as pool:
    for title, rows in zip(("Where is the film?", "What changed", "What is refused", "Handing in", "From outside", "The end of a turn", "When it breaks", "The real line", "Antigravity", "Session start", "The table"), pool.map(lambda f: f(), (near, marked, refused, handed, outside, ended, broken, real, antigravity, startup, table))):
        print(title)
        for r in rows:
            ok(*r)
shutil.rmtree(work, ignore_errors=True)
print("ALL GOOD" if not bad else f"{bad} BAD")
sys.exit(bool(bad))
