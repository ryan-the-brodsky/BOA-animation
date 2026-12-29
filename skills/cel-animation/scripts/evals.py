#!/usr/bin/env python3
"""evals: would the faults that we really had get through today? Every kind of fault is put into the example film once, on purpose, and the line has to stop it; the same thing told as it should be has to pass.

    evals.py try [NAME or CELL ...]   the attempts (scripts/attempts.py), all or these. About a minute, no checker is asked, costs nothing. LOOK if a fault gets through or an idea is forbidden
                                      without=GATE,GATE: as if these did not exist. keep: writes the result beside the attempts, assets/evals.json
    evals.py table                    what can go wrong with what (assets/elements.json), how often it happened in a real film, and who stops it: impossible, measured, asked, nobody

An attempt counts as stopped only if one of the gates that are there for it names it, as a fault or as a hint. A hint has to be answered before a film is finished (line.py hints). What only an eye can judge has no attempt here: the
questions are examined with planted and with real pictures (cards.py exam NAME, pairs=FOLDER), and their numbers stand in assets/forms.
A new fault, found by a client, a viewer or by you: first an attempt for it, then this shows that it gets through, then something is built that stops it. Ends with 0 = OK, 1 = LOOK, 2 = CANNOT RUN."""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import attempts
import line
import wait_turn
from material import Material, Wrong, read, write

ELEMENTS, KEPT = HERE.parent / "assets" / "elements.json", HERE.parent / "assets" / "evals.json"
ALWAYS = ("board", "visible", "world", "itself", "chance", "patches", "limbs")      # these are asked about every attempt, and about every allowed one the gates of its cell too
RANK = "through hint stopped refused".split()


def measure(home, names):
    """{(gate, piece): (weight, words)} of these program gates. Each in a child of its own: some have files of the same name and would get into each other's way."""
    out = {}
    for n in names:
        r, w = os.pipe()
        if not (pid := os.fork()):
            os.close(r)
            sys.stdout = sys.stderr = open(os.devnull, "w")
            try:
                line.one(home, n, ())
                R = read(home / "out" / "line" / "gates" / f"{n}.json") or {}
                said = {k: (q["weight"], q["say"] or str(q.get("open"))) for k, q in R.items() if q["weight"] or q.get("open")}
            except BaseException as e:
                said = {"CANNOT RUN": (9, f"{type(e).__name__}: {e}"[:300])}
            with os.fdopen(w, "w") as h:
                json.dump(said, h)
            os._exit(0)
        os.close(w)
        with os.fdopen(r) as h:
            out.update({(n, k): tuple(v) for k, v in json.load(h).items()})
        os.waitpid(pid, 0)
    return out


def bare(words):
    """What a gate says, without what the example film is asked anyway."""
    return re.sub(r"^\d+ (questions|faults) in the storyboard\. |(; )?scene: by this plan nothing moves.*?far away\)|\. And \d+ more.*$", "", str(words)).strip(" ;.")


def _gates(cells, a, without):
    T = line.table()[1]
    return [n for n in dict.fromkeys([*ALWAYS, *a["by"], *(cells.get(a["cell"], {}).get("measured by", ()) if a["good"] else ())]) if n in T and T[n]["kind"] == "program" and "print" not in T[n].get("needs", ()) and not T[n].get("foreign films only") and n not in without]


def _one(base, home, name, without):
    """One attempt, in a process of its own -> {"how", "gate", "said"}"""
    a, cells = attempts.ALL[name], read(ELEMENTS)["cells"]
    shutil.copytree(base, home)
    b = attempts.read(home)
    a["do"](b, home)
    attempts.write(home, b)
    r = subprocess.run([sys.executable, "-B", str(HERE / "board.py"), "film", str(home)], capture_output=True, text=True)
    if r.returncode == 2:
        said = " ".join((r.stdout + r.stderr).split("CANNOT RUN: ")[-1].split())
        return {"how": "refused", "gate": "the form", "said": said[:300]}
    old = {k: bare(v[1]) for k, v in json.loads((base / "said.json").read_text(encoding="utf-8")).items()}
    got = [(w, n, k, bare(s)) for (n, k), (w, s) in measure(home, _gates(cells, a, without)).items() if bare(s) and bare(s) != old.get(f"{n}|{k}")]
    mine = sorted((q for q in got if a["good"] or q[1] in a["by"] or q[0] == 9), key=lambda q: (q[0] == 9, -q[0]))      # a gate that cannot run counts only if no other one names it
    if not mine:
        return {"how": "through", "gate": "", "said": "; ".join(f"{n}: {s[:120]}" for _, n, _, s in got[:2])}
    w, n, k, s = mine[0]
    return {"how": "broken" if w == 9 else "stopped" if w > 1 else "hint", "gate": n, "said": s[:300]}


def attempt(W):
    without = next((w[8:].split(",") for w in W if w.startswith("without=")), [])
    want = [w for w in W if "=" not in w and w != "keep"]
    names = [n for n, a in attempts.ALL.items() if not want or n in want or a["cell"] in want]
    if not names:
        raise Wrong(f"no attempt is called {' '.join(want)}. There are: {', '.join(attempts.ALL)}")
    t, d = time.time(), Path(tempfile.mkdtemp(prefix="evals-"))
    try:
        base = d / "base"
        attempts.film(base, HERE.parent / "assets" / "example-film")
        r = subprocess.run([sys.executable, "-B", str(HERE / "board.py"), "film", str(base)], capture_output=True, text=True)
        if r.returncode == 2:
            raise Wrong(f"the film of the attempts cannot be made: {r.stdout[-400:]}")
        cells = read(ELEMENTS)["cells"]
        every = list(dict.fromkeys(n for k in names for n in _gates(cells, attempts.ALL[k], without)))
        many = wait_turn.crew(7)                               # each of them takes a place of its own in the line of this computer, behind everybody for whom somebody waits
        with ThreadPoolExecutor(many) as ex:                   # what the sound film is asked anyway. Its register is made once, all attempts begin with it
            first = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), "_said", str(base), *every[:1]], capture_output=True, text=True)
            P = list(ex.map(lambda n: subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), "_said", str(base), n], capture_output=True, text=True), every))
        said = {}
        for p in [first, *P]:
            if "@@" not in p.stdout:
                raise Wrong(f"the sound film cannot be measured: {p.stderr[-400:]}")
            said.update(json.loads(p.stdout.split("@@")[-1]))
        (base / "said.json").write_text(json.dumps(said), encoding="utf-8")

        def go(n):
            p = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), "_one", str(base), str(d / n), n, ",".join(without)], capture_output=True, text=True)
            shutil.rmtree(d / n, ignore_errors=True)
            return n, json.loads(p.stdout.split("@@")[-1]) if "@@" in p.stdout else {"how": "broken", "gate": "", "said": (p.stderr or p.stdout)[-300:]}
        with ThreadPoolExecutor(many) as ex:
            R = dict(ex.map(go, names))
    finally:
        shutil.rmtree(d, ignore_errors=True)
    bad, n = 0, defaultdict(int)
    for name in names:
        a, q = attempts.ALL[name], R[name]
        wrong = q["how"] == "broken" or (q["how"] in ("stopped", "refused") if a["good"] else q["how"] == "through")      # a hint about something that is allowed is a question, and the author has the answer
        bad += wrong
        n["good" if a["good"] else q["how"]] += 1
        word = {"broken": "BROKEN", "through": "passes" if a["good"] else "GETS THROUGH", "stopped": "FORBIDDEN" if a["good"] else "stopped", "refused": "FORBIDDEN" if a["good"] else "refused", "hint": "asked" if a["good"] else "hint"}[q["how"]]
        print(f"{'! ' if wrong else '  '}{word:12} {name:24} {a['cell']:16} {a['say']}" + (f"\n       {q['gate']}: {q['said'][:230]}" if wrong or q["how"] == "hint" else f"   ({q['gate']})" if q["gate"] else ""))
    F = [k for k in names if not attempts.ALL[k]["good"]]
    print(f"\n{'LOOK' if bad else 'OK'} {len(F)} faults tried: {n['refused']} the form refuses, {n['stopped']} are stopped, {n['hint']} come as a hint that wants an answer, {n['through']} get through" + (f", {n['broken']} BROKEN" if n["broken"] else "")
          + f". {n['good']} ideas tried: {sum(R[k]['how'] in ('through', 'hint') for k in names if attempts.ALL[k]['good'])} pass. {time.time() - t:.0f} seconds")
    if "keep" in W:
        write(KEPT, {"on": time.strftime("%Y-%m-%d"), "attempts": {**((read(KEPT) or {}).get("attempts", {}) if want else {}), **{k: {"cell": attempts.ALL[k]["cell"], "how": R[k]["how"], "gate": R[k]["gate"], **({"allowed": True} if attempts.ALL[k]["good"] else {})} for k in names}}}, indent=1)
        print(f"kept: {KEPT}")
    return int(bool(bad))


def table():
    E, A = read(ELEMENTS), (read(KEPT) or {}).get("attempts", {})
    forms, by, n = {f.stem: read(f) for f in sorted((HERE.parent / "assets" / "forms").glob("*.json"))}, defaultdict(list), defaultdict(int)
    for k, q in A.items():
        if not q.get("allowed"):
            by[q["cell"]].append((RANK.index(q["how"]) if q["how"] in RANK else 0, k, q))
    print(f"{'what, and what is wrong with it':28} {'real':>5}  who stops it")
    for cell, c in E["cells"].items():
        tried = sorted(by.get(cell, ()))
        asked = [f"{f} (finds {forms[f]['measured']['found'].split(':')[0]})" if forms.get(f, {}).get("measured", {}).get("found") else f for f in c["asked in"]]
        level = "nobody" if tried and not tried[0][0] and not asked else {3: "impossible", 2: "measured", 1: "hint"}.get(tried[0][0], "asked") if tried else "asked" if asked else "measured, not tried" if c["measured by"] else "impossible, not tried" if c.get("impossible") else "nobody"
        n[level] += c["real"]
        print(f"{cell:28} {c['real']:5}  {level}" + (f": {', '.join(sorted({q['gate'] for _, _, q in tried}))}" if tried else f": {', '.join(c['measured by'][:4])}" if level == "measured, not tried" else "") + (f". Asked: {'; '.join(asked[:3])}" if asked else ""))
    all_ = sum(n.values())
    print(f"\n{all_} faults of a real film: " + ", ".join(f"{100 * v / all_:.0f} % {k}" for k, v in sorted(n.items(), key=lambda q: -q[1])))
    return 0


def main(W):
    if W[:1] in (["_one"], ["_said"]):
        wait_turn.here("an attempt", last=True)
    if W[:1] == ["_one"]:
        print("@@" + json.dumps(_one(Path(W[1]), Path(W[2]), W[3], [x for x in W[4].split(",") if x])))
        return 0
    if W[:1] == ["_said"]:
        print("@@" + json.dumps({f"{n}|{k}": v for (n, k), v in measure(Path(W[1]), W[2:]).items()}))
        return 0
    if W[:1] == ["try"]:
        return attempt(W[1:])
    if W[:1] == ["table"]:
        return table()
    print(__doc__)
    return 2


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Wrong as e:
        sys.exit(print(f"CANNOT RUN: {e}") or 2)
