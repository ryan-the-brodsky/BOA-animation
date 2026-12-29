#!/usr/bin/env python3
"""The ranking in blind pairs (rank.py): twelve shots, of which the four that play in one room are painted badly. Are they the weakest, is the room named and not the people, does the round of the line make the ranking by itself, once, and before its orders? The lookers are
played by this program. Some seconds, costs nothing."""
if __name__ == "__main__":
    import right_python; right_python.go()
import contextlib
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cv2
import numpy as np

import cards
import line
import rank
import swarm
import worth
from material import Material, read

bad, work = 0, Path(tempfile.mkdtemp(prefix="rank-")).resolve()
LIGHT = [200, 60, 190, 50, 180, 70, 170, 40, 210, 160, 220, 150]      # how good each shot is: the looker prefers the lighter picture
LIGHT_NAMES = [f"{i:03d}" for i in range(1, 13)]
ROOM = ["street", "kitchen"] * 4 + ["street", "yard", "street", "yard"]


def ok(what, yes, more=""):
    global bad
    bad += not yes
    print(f"{'  good' if yes else '  BAD '}  {what}" + (f"   {str(more)[:900]}" if not yes else ""), flush=True)


def quiet(f, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()) as h:
        code = f(*a, **k)
    return code, h.getvalue()


def movie(home, light, room=ROOM, n=12):
    home.mkdir(parents=True, exist_ok=True)
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "gray", "-s", "320x180", "-r", "24", "-i", "-", "-pix_fmt", "yuv420p", "-g", str(n), "-qp", "4", str(home / "film.mp4")], stdin=subprocess.PIPE)
    x = np.arange(320)[None, :] // 20 % 2 * 24
    for v in light:
        p.stdin.write(np.broadcast_to((v + x - 12).clip(0, 255).astype(np.uint8), (180, 320)).tobytes() * n)
    p.stdin.close()
    p.wait()
    (home / "about.json").write_text(json.dumps({"title": home.name, "movie": "film.mp4"}), encoding="utf-8")
    (home / "shots.csv").write_text("shot,first,stop,scene,who,says,what,place\n" + "".join(f"{i:03d},{(i - 1) * n},{i * n},one,,,,{r}\n" for i, r in enumerate(room[:len(light)], 1)), encoding="utf-8")
    return home


asked, silent = [], [False]


def looker(d, s):
    """Prefers the lighter half of a card, and says what is wrong with the other one."""
    for f in sorted((d / "tasks").glob("rank-*.md")):
        t = f.read_text(encoding="utf-8")
        out = {}
        for i, file in re.findall(r"^- (\d+): (\S+\.jpg)$", t, re.M):
            a = cv2.imread(file, 0)
            l, r = (float(np.median(a[60:-20, x])) for x in (slice(60, a.shape[1] // 2 - 60), slice(a.shape[1] // 2 + 60, -60)))
            asked.append((f.stem, file, t))
            out[i] = ["A" if l > r else "B", 3, "place", "the wall is a grey card without a window"]
        if not silent[0]:
            (d / "answers" / f"{f.stem}.json").write_text(json.dumps(out), encoding="utf-8")
    (d / "spent.json").write_text(json.dumps({"rank-1": {"tokens": 9000, "model": "opus"}}))
    return 0


swarm.run = looker
try:
    film = movie(work / "films" / "second", LIGHT)
    M = Material(film)
    ok("a printed film that nobody has ranked: it is time", rank.due(M))
    ok("one with six shots needs no ranking", not rank.due(Material(movie(work / "small", LIGHT[:6]))))
    code, said = quiet(rank.make, M, 3000)
    ok("the tokens do not reach: it waits, and says so", code == 0 and "waits" in said and "3,000 are left" in said and not list((film / "out/line/rank/tasks").glob("*")), said)
    code, said = quiet(rank.make, M, 14000)
    part = read(film / "out/line/rank/book.json")["asked"]["prints"]
    ok("they reach for a part of the film: twice each, and those that stand longest first", code == 1 and 8 <= len(part) < 12 and f"OK {len(part)} of 12 shots" in said and "is seen 2 times" in said, said)
    quiet(rank.run, M)
    ok("  the weakest of so few looks come with the word that a fifth of it is chance", "a fifth of such an order is chance" in " ".join(r["say"] for r in read(film / "out/line/gates/weakest.json").values()))
    code, said = quiet(rank.make, Material(film), 14000)
    ok("  the next time the others are among them", set(LIGHT_NAMES) <= set(part) | set(read(film / "out/line/rank/book.json")["asked"]["prints"]), said)
    shutil.rmtree(film / "out")
    M = Material(film)
    code, said = quiet(rank.main, ["make", str(film)])
    Q = read(film / "out/line/rank/book.json")["asked"]
    P = [tuple(p) for L in Q["pages"].values() for p in L]
    ok("everybody meets four others, and nobody the same one twice", code == 0 and set(Counter(x for p in P for x in p).values()) == {4} and len({frozenset(p) for p in P}) == len(P) == 24 and "24 pairs on 2 pages" in said, (said, P))
    page = (film / "out/line/rank/tasks/rank-1.md").read_text(encoding="utf-8")
    ok("nobody tells the looker which shots these are, or what is ours", not re.search(r"\b0\d\d\b|second|kitchen|measure", page.partition("## The cards")[2].replace(str(film), "")) and "Nobody tells you who drew them" in page, page[-600:])
    silent[0] = True
    code, said = quiet(rank.main, ["run", str(film)])
    ok("no answers: no ranking, and nothing is made up", code == 1 and "only 0 of 24 pairs" in said and not (film / "out/line/gates/weakest.json").exists(), said)
    silent[0] = False
    code, said = quiet(rank.main, ["run", str(film)])
    B = read(film / "out/line/rank/book.json")
    order = [q[0] for q in B["order"]]
    held = [c for L in Q["controls"].values() for c in L]
    q = read(film / "out/line/rank/sharp.json")
    ok("one picture lay beside itself on these pages, and no page says so", [c[0] for c in held] == ["same"] and Path(held[0][2]).name in page and not re.search("twice|twin|same picture|control", page.partition("## The cards")[2]), held)
    ok("  this looker was sure that one of the two is better: that is counted, and it is in no order", q == dict(planted=0, found=0, twins=1, same=0) and "0 of 1 identical pictures judged alike" in said and all(q_[0] in LIGHT_NAMES for q_ in B["order"]), (q, said))
    ok("the four dark ones lie at the bottom, the lightest ones at the top", {"002", "004", "006", "008"} <= set(order[:5]) and set(order[-3:]) & {"011", "009", "001"}, B["order"])
    R = read(film / "out/line/gates/weakest.json")
    ok("three are named, as hints, with the reason and the station that repairs it", [k for k, r in R.items() if r["weight"] and not k.startswith("place")] == order[:3] and all(r["weight"] == 1 and "grey card without a window" in r["say"] and r["back"] == "place" for k, r in R.items() if k in order[:3]), R)
    ok("the room is named: all its shots are down there, so nobody looks for faults in people", "place-kitchen" in R and "of the 4 shots that play in kitchen" in R["place-kitchen"]["say"] and not any(k.startswith("place-") and k != "place-kitchen" for k in R), [k for k in R if k.startswith("place")])
    ok("a sheet, and the best five for the next film", (film / "out/line/rank/sheet.jpg").exists() and len(list((film / "out/line/rank/best").glob("*.jpg"))) == 5 and "No earlier film lay among them" in said, said)
    ok("and one line says how often the lookers called it put together out of parts, beside the share of finished series, and at which joint", "so say 100 of 100 judgements (24 read); frames of finished series 20. Most often: the figure in its surroundings 24." in said and rank.state(Material(film))[-1].startswith("Put together"), said[-900:])
    ok("now it is not time any more", not rank.due(Material(film)) and "there is a ranking" in quiet(rank.make, Material(film))[1])

    third = movie(work / "films" / "third", [v - 30 for v in LIGHT])
    code, said = quiet(rank.make, Material(third))
    ok("the next film finds the best of the last one by itself, and nobody tells the looker", "and the 5 best of second" in said and read(third / "out/line/rank/book.json")["asked"]["measure"] == "second", said)
    quiet(rank.run, Material(third))
    B = read(third / "out/line/rank/book.json")
    ok("  and it says how the film does against them", B["against"][1] >= 5 and B["against"][0] < .4 * B["against"][1] and "Against the best of second they won" in rank.state(Material(third))[0] and not any(q[0].startswith("measure") for q in B["order"]), B["against"])
    (third / "about.json").write_text(json.dumps({"title": "third", "movie": "film.mp4", "measure": "no, they are drawn in another style"}))
    ok("  unless the film says no", rank.measure(Material(third)) == ([], ""))

    print("By the judges of critics.json, whatever maker")
    (work / "judge.py").write_text('''import json, sys
from pathlib import Path
import cv2, numpy as np
page, output, name, *files = sys.argv[1:]; log = Path(output).parents[2] / name; log.write_text((log.read_text() if log.exists() else "") + "1")
if name == "short" and len(log.read_text()) > 1: sys.exit(sys.stderr.write("You have hit your usage limit. Try again in 3 hours.") and 1)
assert "Write tool" not in Path(page).read_text() and "Which of the two is the better picture?" in Path(page).read_text()
A = [cv2.imread(f, 0) for f in files]; L = [["B", "A"][float(np.median(a[60:-20, 60:a.shape[1] // 2 - 60])) > float(np.median(a[60:-20, a.shape[1] // 2 + 60:-60]))] for a in A]
Path(output).write_text(json.dumps({str(i): [q, 3, "place", "a grey card"] for i, q in enumerate(L, 1)}))
''', encoding="utf-8")
    J = [dict(name=n, maker="nobody", on=True, how="command", command=[sys.executable, str(work / "judge.py"), "{page}", "{output}", n, "{pictures}"], views=[], at_once=1, minutes=1, no_quota_until="") for n in ("short", "long")]
    (work / "films" / "critics.json").write_text(json.dumps({"critics": J, "who": {"judge": ["short", "long"]}}), encoding="utf-8")
    fourth = movie(work / "films" / "fourth", LIGHT)
    n = len(asked)
    quiet(rank.make, Material(fourth))
    code, said = quiet(rank.main, ["run", str(fourth), "rank_by=judges"])
    B, logs = read(fourth / "out/line/rank/book.json"), [len((fourth / "out/line/rank/asked" / q).read_text()) for q in ("short", "long")]
    ok("they rank the same pages; when the allowance of the first one ends the next one takes over, and the swarm is not asked", len(asked) == n and {"002", "004", "006", "008"} <= {q[0] for q in B["order"][:5]} and logs[0] == 2 and logs[1] >= 1 and "quota of short is empty" in said, (said, logs, B.get("order")))
    (work / "films" / "critics.json").unlink()

    print("In the round of the line")
    programs, line.programs = line.programs, lambda *a, **k: []
    line.checkers = line.questions = lambda *a, **k: None
    asked.clear()
    shutil.rmtree(third / "out")
    code, said = quiet(line.main, ["round", str(third)])
    ok("the first round after the print makes the ranking, and shows it", len(asked) == 25 and "weakest 00" in said and "place-kitchen" in said, (len(asked), said[-900:]))
    n = len(asked)
    quiet(line.main, ["round", str(third)])
    ok("the second one asks nobody again", len(asked) == n, len(asked) - n)
    quiet(line.main, ["round", str(work / "small")])
    ok("a small film is not ranked", len(asked) == n)
    M = Material(third)
    H = [q for q in line.glance(third)["hints"] if q["gate"] == "weakest"]
    ok("the hints want an answer before the film is finished", len(H) == 4, H)
    code, said = quiet(line.main, ["verdict", str(third), "weakest", "place-kitchen", "yes", "the wall is bare"])
    quiet(line.main, ["orders", str(third)])
    O = {f.stem: f.read_text(encoding="utf-8") for f in (third / "out/line/orders").glob("*.md")}
    ok("a yes becomes one order for the place, not four for its shots", list(O) == ["place-kitchen"] and "look at the place first" in O["place-kitchen"], (code, said, list(O)))
    code, said = quiet(line.main, ["done", str(third)])
    ok("the report says when it was, and which are the weakest", "The shots were ranked in blind pairs on" in (third / "out/line/report.md").read_text(encoding="utf-8"))
    ok("what it has cost stands in the accounts, and counts against the tokens of the round", rank.sums(M)["tokens"] == 9000 and line.Purse(M, []).paid() == 9000 and "weakest" in quiet(line.worth_, [third])[1])
    movie(third, [v - 30 if i % 3 else 250 - v for i, v in enumerate(LIGHT)])
    ok("a third of the film was drawn anew: it is time again", rank.due(Material(third)))
    (third / "about.json").write_text(json.dumps({"title": "third", "movie": "film.mp4", "checkers": {"level": "off"}}))
    n = len(asked)
    quiet(line.main, ["round", str(third)])
    ok("a film that wants no checkers gets none", len(asked) == n)
finally:
    shutil.rmtree(work, ignore_errors=True)
print("ALL GOOD" if not bad else f"{bad} BAD")
sys.exit(bool(bad))
