"""What the 3D stage knows about a movement, for the gates natural, body and movement: measured once for all three, from the chart, without drawing. No gate of its own."""
import fcntl
import gzip
import json
import sys
from pathlib import Path

from material import read, sha, write

if (STAGE := str(Path(__file__).resolve().parents[1] / "stage")) not in sys.path:
    sys.path.append(STAGE)


def of(m, p):
    """-> {"said": {who: [messages]}, "never": [...], "poses": {who: {picture: joints}}}, or a sentence why it cannot be measured."""
    import chart
    f = Path(p.about["chart"])
    if not f.exists():
        return "waits for its chart"
    t, take, kept = m.take_file(p.key), None, None
    if t.exists() and not chart.stale(m.home, p.key):          # chart.py make has written down what it measured
        take = json.loads(gzip.decompress(t.read_bytes()))
        if (kept := take.get("notes")) and not kept.get("seen"):
            kept = painted(winged(kept, chart.load(f)), take, chart.load(f))
        if kept and kept.get("seen", 0) > 1:
            return kept
    look = ["behind", chart.stamp(f), chart.load(f) and {w: m._content(m.home / "cast" / f"{w}.json") for w in [q.get("who") for q in [chart.load(f), *(chart.load(f).get("and") or ())]]}]
    look += [m._content(q) for q in sorted((m.home / "stage").glob("*.json"))]
    d = m.out / "bodies"
    d.mkdir(parents=True, exist_ok=True)
    with open(d / "lock", "w") as h:                           # the three gates run at the same time: one measures, the others wait and read
        fcntl.flock(h, fcntl.LOCK_EX)
        old = read(d / f"{p.key}.json") or {}
        got = old.get("got") if old.get("print") == sha(look) else None
        if got is None:
            try:
                got = chart.measured(f)
            except (chart.Wrong, SystemExit) as e:
                got = f"waits for a chart without faults: {e}"
            write(d / f"{p.key}.json", {"print": sha(look), "got": got})
    if take is None or isinstance(got, str):
        return kept or got
    return beside(kept or painted(got, take, chart.load(f)), got, take, p.key)


def beside(kept, got, take, name):
    """A take from before 26 December 2026: where an arm followed late, its flesh stayed behind, up to 5 cm beside the bone, and the wrist looked broken. The stage does not do that any more. The old drawings still show it."""
    said = {w: list(L) for w, L in kept["said"].items()}
    for w, sides in ({} if take.get("rough") else got.get("behind") or {}).items():
        p = take["people"].get(w) or {"rows": [], "drawings": []}
        drawn = dict(zip(p["rows"], p["drawings"]))
        for side, L in sides.items():
            if L := [(t, x) for t, x in L if t in drawn and ((drawn[t].get("hands") or {}).get(side) or [1])[0] >= .5]:
                said.setdefault(w, []).append(f"the flesh of the {side} forearm lies up to {100 * max(x for _, x in L):.0f} cm beside its bone on {len(L)} drawing{'s' if len(L) > 1 else ''} ({', '.join(str(t) for t, _ in L[:8])}{' ...' if len(L) > 8 else ''}), "
                                              f"the wrist looks broken. An old fault of the stage, it is repaired: chart.py make charts/{name}.json draws these again")
    return {**kept, "said": said}


def winged(kept, c):
    """A take that was drawn before anybody asked where its elbows point: the elbows of its poses. It need not be drawn again for that."""
    import chart
    import carried
    lim, said = chart.limits_(), {w: list(L) for w, L in kept["said"].items()}
    for q in [c, *(c.get("and") or ())]:
        if not str((q.get("without") or {}).get("elbow", "")).strip():
            P = (kept.get("poses") or {}).get(q.get("who"), {})
            said.setdefault(q.get("who"), []).extend(chart.winged([(int(t), side, a["off"], a["most"], a["here"], a["people"]) for t, b in P.items() for side in ("left", "right")
                                                                   for a in [carried.ask(b["joints in the room"], side)] if a and a["off"] > max(a["most"] + lim["elbow"], lim["elbow_least"])]))
    return {**kept, "said": said}


def painted(got, take, c):
    """What only the finished drawing shows: a hand that hooks back over its forearm (hooked.py)."""
    import chart
    import hooked
    said, most = {w: list(L) for w, L in got["said"].items()}, chart.limits_()["hook"]
    for q in [c, *(c.get("and") or ())]:
        if (p := take["people"].get(q.get("who"))) and not take.get("rough") and not str((q.get("without") or {}).get("hook", "")).strip():
            said.setdefault(q["who"], []).extend(hooked.say(p["rows"], p["drawings"], p["look"], most))
    return {**got, "said": said}


def notes(m, P, kinds, title, rest=False):
    """rest: also what no gate has claimed. Remarks that only a body can cause were printed and nobody was held to them: in the example film a woman hopped 17 cm while she got up."""
    import chart
    import limited_plan
    out = {}
    for p in P:
        got = of(m, p)
        if isinstance(got, str):
            out[p.key] = {} if not Path(p.about["chart"]).exists() and m.take_file(p.key).exists() else {"open": got}
            continue
        said = [(chart.note_of(t), w, t) for w, L in got["said"].items() for t in L] + [("joint", "", t) for t in got.get("never", ())]
        known = set()
        if rest and any(k == "chart" for k, _, _ in said):     # the gate timing says what the chart alone can tell
            c = chart.load(p.about["chart"])
            known = {t for q in [c, *(c.get("and") or ())] for t in chart.check(q, style=limited_plan.of_take(m.home, p.key))}
        mine = [(k, f"{w}: {t}" if w else t) for k, w, t in said if k in kinds or rest and k == "chart" and t not in known]
        if mine:
            out[p.key] = {"weight": 2, "say": f"{title} {p.key}: " + "; ".join(t for _, t in mine), "numbers": {"kinds": sorted({k for k, _ in mine})}, "picture": str(q) if (q := m.home / "takes" / f"{p.key}.jpg").exists() else ""}
    return out
