"""What the 3D stage knows about a movement, for the gates natural, body and movement: measured once for all three, from the chart, without drawing. No gate of its own."""
import fcntl
import gzip
import json
from pathlib import Path

from material import read, sha, write


def of(m, p):
    """-> {"said": {who: [messages]}, "never": [...], "poses": {who: {picture: joints}}}, or a sentence why it cannot be measured."""
    import chart
    f = Path(p.about["chart"])
    if not f.exists():
        return "waits for its chart"
    t = m.take_file(p.key)
    if t.exists() and not chart.stale(m.home, p.key):          # chart.py make has written down what it measured
        kept = json.loads(gzip.decompress(t.read_bytes())).get("notes")
        if kept:
            return kept
    look = [chart.stamp(f), chart.load(f) and {w: m._content(m.home / "cast" / f"{w}.json") for w in [q.get("who") for q in [chart.load(f), *(chart.load(f).get("and") or ())]]}]
    look += [m._content(q) for q in sorted((m.home / "stage").glob("*.json"))]
    d = m.out / "bodies"
    d.mkdir(parents=True, exist_ok=True)
    with open(d / "lock", "w") as h:                           # the three gates run at the same time: one measures, the others wait and read
        fcntl.flock(h, fcntl.LOCK_EX)
        old = read(d / f"{p.key}.json") or {}
        if old.get("print") == sha(look):
            return old["got"]
        try:
            got = chart.measured(f)
        except (chart.Wrong, SystemExit) as e:
            got = f"waits for a chart without faults: {e}"
        write(d / f"{p.key}.json", {"print": sha(look), "got": got})
    return got


def notes(m, P, kinds, title):
    import chart
    out = {}
    for p in P:
        got = of(m, p)
        if isinstance(got, str):
            out[p.key] = {} if not Path(p.about["chart"]).exists() and m.take_file(p.key).exists() else {"open": got}
            continue
        said = [(chart.note_of(t), w, t) for w, L in got["said"].items() for t in L] + [("joint", "", t) for t in got.get("never", ())]
        mine = [(k, f"{w}: {t}" if w else t) for k, w, t in said if k in kinds]
        if mine:
            out[p.key] = {"weight": 2, "say": f"{title} {p.key}: " + "; ".join(t for _, t in mine), "numbers": {"kinds": sorted({k for k, _ in mine})}, "picture": str(q) if (q := m.home / "takes" / f"{p.key}.jpg").exists() else ""}
    return out
