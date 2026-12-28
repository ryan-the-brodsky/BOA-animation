#!/usr/bin/env python3
"""Lets critics that are small programs, and no models, read a small film, and looks whether critics.py asks, combines, refutes and hands on as its page says. Half a minute, costs nothing.

  selftest_critics.py [KEEPDIR]
"""
import csv
import io
import json
import os
import re
import sys
import tempfile
from contextlib import redirect_stdout
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import critics as cr
import selftest as st
import selftest_reading as sr                                  # its film: somebody goes up like a lift, a lamp flashes, a cut

bad = []
FAKE = '''import os, re, sys
name, page, out, *pics = sys.argv[1:]
open(os.environ["LOG"], "a").write(name + "\\n")
t = open(page).read()
if name == "empty":
    sys.stderr.write("Error 429: quota exceeded. Resets in 3h21m\\n"); sys.exit(1)
if name == "blind":
    print("I cannot open pictures here."); sys.exit(0)
if "number.jpg" in t:
    import cv2; print(open(os.environ["NUMBER"]).read() if os.path.exists(os.environ["NUMBER"]) else "none"); sys.exit(0)
if "TASK: try to refute" in t:
    rows = ["claim,verdict,grade,note"]
    for c, rest in re.findall(r"^(C\\d+) \\| (.*)$", t, re.M):
        rows.append(f'{c},refuted,,"the lamp only flashes"' if "flash" in rest else f'{c},stands,3,"nothing pushes him, really"')
else:
    rows = ["clip,frame,person,fault,where,grade"]
    for s in re.findall(r"^(lift(?:-\\d+)?)\\b", t, re.M):
        if s == "lift-01":
            rows.append(f'{s},50,bald man in the blue shirt,the whole body rises like a lift, nothing pushes it,whole body,3')     # commas without quotes
            if name == "one":
                rows.append(f'{s},24,wall,"the wall is suddenly brighter, a flash","wall, lamp",2')
        else:
            rows.append(f'{s},100,,"nothing",,0')
text = "Here is my answer.\\nBEGIN\\n" + "\\n".join(rows) + "\\nEND\\n"
open(out, "w").write(text) if name == "one" else print(text)
'''


def check(name, ok, said=""):
    print(("ok    " if ok else "FAULT ") + name + ("" if ok else f"   {str(said)[:1500]}"))
    if not ok:
        bad.append(name)


def ask(*args):
    said = io.StringIO()
    with redirect_stdout(said):
        try:
            code = cr.main([str(a) for a in args])
        except SystemExit as e:
            code = e.code
    return code, said.getvalue()


def critic(name, maker, views, tool, **more):
    return dict(dict(name=name, maker=maker, on=True, how="command", command=[sys.executable, str(tool), name, "{page}", "{output}", "{pictures}"], views=views, scenes=8, at_once=2, minutes=1, seconds_per_scene=1,
                     if_refuses="next", no_quota_until=""), **more)


def main(d):
    d.mkdir(parents=True, exist_ok=True)
    os.environ.update(LOG=str(d / "log.txt"), NUMBER=str(d / "nobody"), PYTHONDONTWRITEBYTECODE="1")
    asked = lambda n: (d / "log.txt").read_text().split().count(n) if (d / "log.txt").exists() else 0
    for text, far in (("Error 429. Resets in 3h21m.", 201), ("please try again in 2 hours 5 minutes", 125), ("retry after 30 seconds", .5)):
        t, sure = cr.reset_time(text)
        check(f"the time of the reset is read from '{text}'", sure and abs((t - datetime.now()).total_seconds() / 60 - far - 1) < .2, t)
    t, sure = cr.reset_time("You can use it again at 5:10 PM", datetime(2026, 1, 1, 18, 0))
    check("a time of day that is over means tomorrow", sure and (t.day, t.hour, t.minute) == (2, 17, 10), t)
    said = ["Hair sits on the skull like a cap. A professional would draw strands.", "The sleeve is hinged at the shoulder", "a mask-like face, pasted on the neck", "the hand floats beside the cuff", "weak composition", "the line is uneven; a professional would never paste", "too little contrast", "eyes too large"]
    line, real = cr.put_together(said), cr.put_together({"old": said, "new": said[4:] * 2, "few": said[:3]}, ["a flat sky"] * 9 + ["a cut-out tree"])
    check("four of eight say it in four different words; what a professional would do instead does not count", "so say 50 of 100 judgements (8 read); frames of finished series 20." in line and "the hair on the head 1" in line and "the arm at the shoulder 1" in line, line)
    check("two versions beside each other and beside the real frames of the round; too few sentences say nothing", "so say old 50, new 0 of 100 judgements (16 read)" in real and "the real ones of this round 10" in real and "few" not in real and not cr.put_together(said[:7]), real)
    check("nothing said means an hour, and says that it is a guess", not cr.reset_time("quota exceeded")[1])

    film, tool, tale = d / "lift.mp4", d / "fake.py", d / "story.txt"
    st.movie(film, [sr.picture(f) for f in range(sr.END)])
    tool.write_text(FAKE)
    tale.write_text("lift-01: the bald one in the blue shirt waves.\n", encoding="utf-8")

    code, said = ask("init", d / "critics.json")
    s = json.loads((d / "critics.json").read_text())
    check("init writes the settings and says who gets the pictures", code == 0 and "Ask the client" in said and len(s["critics"]) >= 5, said)
    check("init never writes over them", ask("init", d / "critics.json")[0] == 2)
    keys = dict(s, critics=[dict(s["critics"][0], command=["x", "sk-abcdefghijklmnopqrstuvwx"])])
    (d / "key.json").write_text(json.dumps(keys))
    code, said = ask("check", "--settings", d / "key.json")
    check("a key in the settings is refused", code == 2 and "looks like a key" in said and "abcdefgh" not in said, said)

    def write(file, critics, budget):
        (d / file).write_text(json.dumps(dict(s, critics=critics, budgets=dict(s["budgets"], own=budget), who={"second_look": [c["name"] for c in critics]})))
        return d / file
    drawn = ["strip", "large", "cuts", "extremes"]

    # two makers: both name the lift, one names the flash, the other one refutes it
    two = write("two.json", [critic("one", "A", drawn, tool), critic("two", "B", drawn, tool)], dict(views=["large", "strip"], second_look=2))
    code, said = ask("plan", film, "--out", d / "two", "--budget", "own", "--story", tale, "--settings", two)
    check("plan sends nothing, and names calls, tokens, minutes and makers", asked("one") == 0 and "TOGETHER about" in said and "The pictures go to: A, B" in said and (d / "two" / "plan.json").is_file(), said)
    check("two kinds of pictures go to two makers", "large     one (A)" in said and "strip     two (B)" in said, said)
    page = (d / "two" / "pages" / "large-one-1.txt").read_text()
    check("a program is told to answer in words and gets names without folders", "BEGIN" in page and str(d) not in page and "Answer file" not in page and not re.search(r"\[(STORY|PICTURES|ANSWERS)\]", page), page)
    code, said = ask("run", d / "two")
    # "one" is the first who named both faults, so "two", the other maker, looks at both of them again, in one call
    check("run does both rounds", code == 0 and "all is done" in said and asked("one") == 1 and asked("two") == 2, said)
    code, said = ask("run", d / "two")
    check("run again asks nobody twice", code == 0 and asked("one") + asked("two") == 3, said)
    code, said = ask("report", d / "two")
    art, ref = ([*csv.DictReader(open(d / "two" / n))] for n in ("artist.csv", "refuted.csv"))
    check("the fault that both named stands once, with both names, and commas did not cost the grade", len(art) == 1 and art[0]["said_by"] == "one, two" and art[0]["grade"] == "3" and art[0]["second_look"] == "stands", art)
    check("the refuted one is on the list of the director, with the reason", len(ref) == 1 and ref[0]["by"] == "two" and "flashes" in ref[0]["note"] and "REFUTED, 1" in said, ref)

    # the quota is empty in the middle of the work
    def again(name, critics, views):
        (d / "log.txt").write_text("")
        f = write(name + ".json", critics, dict(views=views, second_look=0))
        ask("plan", film, "--out", d / name, "--budget", "own", "--story", tale, "--settings", f)
        return f, *ask("run", d / name)
    f, code, said = again("next", [critic("empty", "C", ["large"], tool, scenes=1, at_once=1), critic("two", "B", drawn, tool)], ["large"])
    until = json.loads(f.read_text())["critics"][0]["no_quota_until"]
    check("who has no quota is asked once, the next one does the same kind of picture", code == 0 and asked("empty") == 1 and asked("two") == 2 and "two instead of empty" in said, said)      # two scenes, and "empty" had one scene in a call: two calls
    check("the time of the reset is in the settings and in the report", abs((datetime.fromisoformat(until) - datetime.now() - timedelta(minutes=202)).total_seconds()) < 90 and until in ask("report", d / "next")[1], until)
    code, said = ask("plan", film, "--out", d / "later", "--budget", "own", "--settings", f)
    check("a new plan leaves out who has no quota, and says so", "empty has no quota until" in said and "two (B)" in said, said)
    code, said = ask("check", "--settings", f)
    check("check does not ask them either", asked("empty") == 1 and "Not asked" in said, said)
    f, code, said = again("gap", [critic("empty", "C", ["large", "clip"], tool), critic("two", "B", drawn, tool)], ["clip"])
    code2, rep = ask("report", d / "gap")
    check("nobody else can watch: the gap is named, for its scenes, and it is not called done", code == code2 == 1 and "NOBODY LOOKED AT: clip" in said and "NOBODY LOOKED AT: clip" in rep and "lift-01" in rep and asked("two") == 0, said + rep)
    code, said = ask("run", d / "gap", "--instead", "empty=two")
    check("by hand the strip of nine takes the place of the clip", code == 0 and asked("two") == 1 and "NOBODY LOOKED" not in ask("report", d / "gap")[1], said)
    (d / "log.txt").write_text("")
    f, code, said = again("dumb", [critic("blind", "D", drawn, tool)], ["large"])
    check("an answer without a table is missing, shown, and not asked again in the same run", code == 1 and asked("blind") == 1 and "cannot open pictures" in said, said)
    code, said = ask("check", "--settings", f)
    check("a critic who does not see pictures is switched off", code == 1 and json.loads(f.read_text())["critics"][0]["on"] is False, said)

    # sub-agents: the page names the file for the answer, and run waits for it
    sub = dict(name="helper", maker="E", on=True, how="sub-agent", model="large", views=drawn, scenes=5, at_once=1, minutes=9, seconds_per_scene=100)
    f, code, said = again("sub", [sub], ["large", "cuts"])
    page = d / "sub" / "pages" / "large-helper-1.txt"
    check("sub-agents: run says what to start, and waits", code == 1 and str(page.resolve()) in said and "from sub-agents" in said and "one single message" in page.read_text() and "large-helper-1.csv" in page.read_text(), said)
    for v, n in (("large", "lift-01"), ("cuts", "lift")):
        (d / "sub" / "answers" / f"{v}-helper-1.csv").write_text(f'clip,frame,person,fault,where,grade\n{n},78,"bald man","in the drawing: the thumb is on the wrong side","right hand",2\n')
    code, said = ask("run", d / "sub")
    check("then it goes on", code == 0, said)
    code, said = ask("report", d / "sub")
    check("a scene without a line is named", "no line about lift-02" in said, said)
    print("ALL GOOD" if not bad else f"{len(bad)} FAULTS: {'; '.join(bad)}")
    return 1 if bad else 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        raise SystemExit(main(Path(sys.argv[1]).resolve()))
    with tempfile.TemporaryDirectory() as tmp:
        raise SystemExit(main(Path(tmp).resolve()))
