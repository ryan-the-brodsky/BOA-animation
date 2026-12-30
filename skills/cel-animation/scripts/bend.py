"""A small movement out of a drawing that is finished: to breathe, nod, lean in, shrug, sink. It takes a second and not minutes, because nothing is drawn anew:
every point of every line goes where a bending body carries it, and the pen stays as wide as it was. The face goes on acting, the line stays the same line.

Written as a chart, FILM/charts/NAME.json, and called like every chart: chart.py new bend NAME WHO FILM, then chart.py make FILM/charts/NAME.json

    {"who": "ben", "kind": "bend", "of": "ben-waits", "because": "she has said it", "leaves": "he leans to her", "hands": "go",
     "drawings": [{"at": 0, "is": "start"},
                  {"at": 5, "is": "windup", "nod": -2, "lean": -0.004},
                  {"at": 15, "is": "over", "nod": 8, "lean": 0.035},
                  {"at": 21, "is": "rest", "nod": 7, "lean": 0.034, "hold": 30}]}

of        the take it starts from; "picture": which of its drawings, otherwise the last. So a held pose begins to live, or a movement goes on after it has come to rest
The drawings in between come by themselves, on twos, slow at both ends; the head follows the trunk two pictures later, long loose hair stays behind the head, passes and settles. "of" and the end of the take before are the same drawing, so nobody sees where one take hands over to the other.
lean      the chest comes nearer to us (part of its size)       down, side   the trunk sinks, shifts (heads)         tip     the trunk tips round the belt, forward (degrees)
nod       the head goes forward round the neck (degrees)        shrug        the shoulders go up (heads)             breath  the chest gets wider (part)
hands     "go" with the body, or "stay" where they lie: on a table, a rail, a knee
"""
import gzip, hashlib, json, math, re, sys
from pathlib import Path
import limited

HERE = Path(__file__).resolve().parent
MOST = dict(lean=.06, down=.15, side=.15, tip=6, nod=12, shrug=.14, breath=.04)     # beyond this the drawing shows that it is only bent. Tried on three people, a guess for others
WORDS = {"at", "is", "name", "hold", *MOST}
CHART = {"who", "kind", "of", "picture", "because", "leaves", "hands", "drawings", "note"}
LATE = 2                                                       # pictures the head comes after the trunk


def form(who):
    return dict(who=who, kind="bend", of="", because="", leaves="", hands="go", drawings=[
        {"at": 0, "is": "start"}, {"at": 5, "is": "windup", "nod": -2, "lean": -.004}, {"at": 15, "is": "over", "nod": 8, "lean": .035}, {"at": 21, "is": "rest", "nod": 7, "lean": .034, "hold": 30}])      # people come back by hardly anything: the chest 2 percent of its way, the head 1, a quarter of them more than 19 and 23 (living.py)


def check(c):
    bad, rows = [], c.get("drawings") or []
    bad += [f"no field is called {k!r}. There are: {', '.join(sorted(CHART))}" for k in sorted(set(c) - CHART)]
    bad += [f"{k!r} is empty" for k in ("of", "because", "leaves") if not c.get(k)]
    if len(rows) < 2: return bad + ["a bend needs at least a start and a rest"]
    if c.get("hands", "go") not in ("go", "stay"): bad.append('"hands" is "go" or "stay"')
    for i, r in enumerate(rows):
        bad += [f"picture {r.get('at')}: no field is called {k!r}. There are: {', '.join(sorted(WORDS))}" for k in sorted(set(r) - WORDS)]
        for k, m in MOST.items():
            if abs(r.get(k, 0)) > m: bad.append(f"picture {r.get('at')}: {k} {r[k]:g} is more than a bent drawing can carry ({m:g}). Make a chart of the kind gesture, it draws the body anew")
        if i and r["at"] - rows[i - 1]["at"] < 3: bad.append(f"picture {r['at']}: only {r['at'] - rows[i - 1]['at']} pictures after the one before. Under three it is a jump")
    if rows[0]["at"] != 0 or any(rows[0].get(k) for k in MOST): bad.append("the first drawing is the one it starts from: \"at\": 0, and nothing bent")
    if rows[-1].get("is") != "rest": bad.append("the last drawing is the rest: \"is\": \"rest\"")
    elif rows[-1].get("hold", 0) < 8: bad.append("hold the end for at least 8 pictures: \"hold\"")
    return bad


def soft(u):
    u = min(1., max(0., u)); return u * u * (3 - 2 * u)


def value(rows, k, t):
    if t <= rows[0]["at"]: return 0.
    for a, z in zip(rows, rows[1:]):
        if t <= z["at"]: return a.get(k, 0) + (z.get(k, 0) - a.get(k, 0)) * soft((t - a["at"]) / (z["at"] - a["at"]))
    return float(rows[-1].get(k, 0))


def follow(x, np, fps=24, swing=.9, calm=.35, much=.16, ends=8):
    """x: where the head is on every picture, in heads. -> how far loose hair flies. swing: seconds of one swing to and fro; calm: 1 never passes its rest; much: for a speed of one head a second; ends: over so many pictures it comes to rest."""
    v, w, a, b, out = np.diff(np.asarray(x, float), prepend=x[0]) * fps, 2 * np.pi / swing, 0., 0., []
    for goal in v * much:
        for _ in range(8): b += (w * w * (goal - a) - 2 * calm * w * b) / (fps * 8); a += b / (fps * 8)
        out.append(a)
    out = np.clip(out, -1.2, 1.2); u = np.linspace(1, 0, ends); out[-ends:] *= u * u * (3 - 2 * u); return out


class Body:
    """Where the points of one drawing go. All sizes from the drawing itself: head, neck, belt."""

    def __init__(self, d, np):
        f, j = d["face"]["points"], d["joints"]; self.np = np
        self.crown, self.chin, self.neck, self.belt = (np.array(v, float) for v in (f["crown"], f["chin"], j["skull on neck"], j["spine bottom"]))
        self.head = (self.crown + self.chin) / 2; self.T = float(d["head"]); self.long = float(np.linalg.norm(self.belt - self.head)) / self.T; self.down = (self.belt - self.head) / (self.T * self.long)
        if self.long < 1.6: raise ValueError("the trunk is seen too short in this drawing (from above, or it bends far forward)")
        turn = float(d["face"].get("turn") or 0); self.way = -1 if turn < 0 else 1; self.front = abs(turn) < 25
        self.arms = {s[0].upper(): (np.array(j[f"{s} shoulder"], float), np.array(j[f"{s} elbow"], float), np.array(j[f"{s} wrist"], float)) for s in ("left", "right") if f"{s} wrist" in j}

    def go(self, q, m, arm=None, stay=False):
        """q: points. m: what is bent. arm: "L" or "R" if these points belong to an arm: it never follows the head. "body": trunk and clothes; there the head moves only what is close to the neck."""
        np = self.np; q = np.asarray(q, float).reshape(-1, 2); T, H = self.T, self.head
        ease = lambda u: (lambda v: v * v * (3 - 2 * v))(np.clip(u, 0, 1)); turned = lambda p, a, o: (p - o) @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]]) + o
        t = (q - H) @ self.down / T; x = (q - H) @ np.array([self.down[1], -self.down[0]]) / T; size = 1 + m["lean"]
        def chest(p):                                          # twist (degrees), only from night/alive.py: the front of the chest goes to one side, its edges hardly
            out = turned(self.belt + size * (p - self.belt), math.radians(m["tip"]) * self.way, self.belt) + np.array([m["side"], m["down"]]) * T
            if m.get("twist"): out[:, 0] += .42 * T * np.sqrt(np.clip(1 - ((p[:, 0] - H[0]) / (1.15 * T)) ** 2, 0, 1)) * math.sin(math.radians(m["twist"]))
            return out
        c = chest(q); c[:, 0] += (q[:, 0] - H[0]) * m["breath"] * np.exp(-((t - 1.35) / .55) ** 2); c[:, 1] -= m["shrug"] * T * ease((np.abs(x) - .18) / .55) * (1 - ease((t - .9) / 1.5))
        trunk = 1 - ease((t - 1.25) / max(.4, self.long - 1.25)); side = (q - self.neck) @ np.array([self.down[1], -self.down[0]]) / T
        if arm in ("L", "R"):                                                # an arm hangs on its shoulder; its hand goes along, or stays where it lies
            s, e, w = self.arms[arm]; whole = chest(s[None])[0] + np.array([0, -m["shrug"] * T * .8]) - s
            near_s = (1 - ease(np.linalg.norm(q - s, axis=1) / (.9 * T)))[:, None]; way = (c - q) * near_s + whole * (1 - near_s)      # at the shoulder it moves like the coat there, or a gap opens
            if stay:
                l1, l2 = np.linalg.norm(e - s), np.linalg.norm(w - e); near = lambda p, a, b: np.clip(((p - a) @ (b - a)) / max(1e-6, (b - a) @ (b - a)), 0, 1)
                u1, u2 = near(q, s, e), near(q, e, w); d1, d2 = (np.linalg.norm(q - (a + u[:, None] * (b - a)), axis=1) for a, b, u in ((s, e, u1), (e, w, u2)))
                along = np.where(d1 < d2, u1 * l1, l1 + u2 * l2) / max(1e-6, l1 + l2); return q + way * (1 - ease(along))[:, None]
            return q + way * (1 - ease((q - s) @ self.down / T / 3.2) * m.get("hang", .35))[:, None]      # hang: how much of the way a hanging hand stays behind
        out = q + (c - q) * trunk[:, None]
        h = chest(self.neck[None])[0] + size * (turned(q, math.radians(m["nod"] + m["tip"]) * self.way + math.radians(m.get("roll", 0)), self.neck) - self.neck)
        follows = 1 - ease((t - .47) / .39)
        if arm == "hair" and m.get("sway"):                    # the ends stay behind, and swing up a little on their way
            k = np.clip((t - .15) / 1.1, 0, 1.3) ** 1.6 * .55 * T; h = h + np.stack([-k * m["sway"], -.29 * k * abs(m["sway"])], 1); follows = np.where(t > .47, np.maximum(follows, .55), follows)
        if arm == "body": follows = (1 - ease((t - .40) / .28)) * (1 - ease((np.abs(side) - .30) / .3))       # a collar stays on the shoulders
        out = out + (h - out) * follows[:, None]
        if m.get("swallow"):                                   # the larynx goes up under the chin and comes down again
            o = .35 * self.chin + .65 * self.neck + self.down * .22 * T; out = out - np.outer(np.exp(-(np.linalg.norm(q - o, axis=1) / (.13 * T)) ** 2) * m["swallow"] * .035 * T, self.down)
        return out


NUMBER = re.compile(r"-?\d*\.?\d+(?:e-?\d+)?")


def path(text, move):
    """The same path with other points: M, L, C, Q and Z have only pairs of numbers."""
    n = [float(x) for x in NUMBER.findall(text)]
    if len(n) % 2 or re.search(r"[HVASTmlhvcsqta]", text): raise ValueError("a path with a sign that cannot be bent")
    v = iter(move(n).reshape(-1).tolist()) if n else iter(())
    return NUMBER.sub(lambda _: " " + f"{next(v):.1f}", text)


def by_parts(d):
    """Which path goes with which part of the body? One shadow may lie on the chest and on both sleeves: then each gets its own copy, or it would go with the arm and leave a strip of light on the chest. (paths, ops, {path: part})"""
    paths, ops, part, at = [], [], {}, {}
    def one(i, who):
        if (i, who) not in at: at[i, who] = len(paths); part[len(paths)] = who; paths.append(d["paths"][i])
        return at[i, who]
    for o in d["ops"]:
        who = o[0][-1] if str(o[0]).startswith("arm") else o[0] if o[0] in ("body", "hair") else None
        ops.append([*o[:2], *(one(v, who) if isinstance(v, int) else v for v in o[2:4]), *o[4:]])
    return paths, ops, part


def drawing(d, m, stay, np):
    if "rig" in d:                                             # a file of the film draws this person ("by" in the cast file)
        from night import by; return by.bent(sys.modules[__name__], d, m, stay)
    b, out = Body(d, np), dict(d); paths, out["ops"], arm = by_parts(d)
    go = lambda p, who=None: b.go(p, m, who, stay); one = lambda p, who=None: [round(float(v), 1) for v in go(p, who)[0]]
    out["paths"] = [path(p, lambda n, w=arm.get(i): go(n, w)) for i, p in enumerate(paths)]
    out["face"] = {**d["face"], "points": {k: one(p) for k, p in d["face"]["points"].items()}}
    limb = lambda k: k.split()[0][0].upper() if k.split()[-1] in ("elbow", "wrist") else None
    out["joints"] = {k: one(p, limb(k)) for k, p in d["joints"].items()}
    out["grip"] = {k: one(p, k[0].upper()) for k, p in d["grip"].items()}
    if "held" in d: out["held"] = {k: {**h, "line": [one(p, k[0].upper()) for p in h["line"]]} for k, h in d["held"].items()}
    if "fronts" in d: out["fronts"] = {k: path(p, lambda n, w=k[0].upper(): go(n, w)) if p else p for k, p in d["fronts"].items()}
    P = np.array([[float(x) for x in NUMBER.findall(p)] for p in [" ".join(out["paths"])]]).reshape(-1, 2)
    out["box"] = [math.floor(P[:, 0].min()) - 3., math.floor(P[:, 1].min()) - 3., math.ceil(P[:, 0].max()) + 3., math.ceil(P[:, 1].max()) + 3.]
    return out


def mark(old, c):
    """A fingerprint of the drawing that is bent. When that take is drawn anew, everything bent out of it is old: its shade, its hands, its line come from there."""
    from night import takes
    p = (old.get("people") or {}).get(c["who"])
    d = p and p["drawings"][takes.number(p["rows"], c["picture"]) if "picture" in c else len(p["rows"]) - 1]
    return hashlib.sha1(json.dumps([d.get("paths"), d.get("ops")]).encode()).hexdigest()[:12] if d else ""


def make(file, quick=False):
    import numpy as np
    import chart
    c, file = chart.load(file), Path(file).resolve(); home, name = file.parent.parent, file.stem
    bad = check(c)
    if not bad and not (home / "takes" / f"{c['of']}.json.gz").exists(): bad = [f"there is no take {c['of']}. First chart.py make {home / 'charts' / c['of']}.json"]
    if bad:
        print(f"LOOK {file.name}: not drawn yet"); [print("  -", b) for b in bad]; return 1
    old = json.loads(gzip.decompress((home / "takes" / f"{c['of']}.json.gz").read_bytes())); p = old["people"].get(c["who"])
    if p is None: raise chart.Wrong(f"{c['who']} is not in the take {c['of']}. There: {', '.join(old['people'])}")
    from night import by, takes
    by.film(home)
    i = takes.number(p["rows"], c["picture"]) if "picture" in c else len(p["rows"]) - 1
    d, rows, end = p["drawings"][i], c["drawings"], c["drawings"][-1]["at"] + LATE; made = []; bent = lambda t: {k: value(rows, k, t - (LATE if k == "nod" else 0)) for k in MOST}
    try:
        b = (by.body_of(sys.modules[__name__]) if "rig" in d else Body)(d, np); hair = [np.array([float(x) for x in NUMBER.findall(d["paths"][k])]).reshape(-1, 2) for o in d.get("ops", ()) if o[0] == "hair" for k in [o[3]]]
        loose = bool(hair) and max(((q - b.head) @ b.down).max() for q in hair if len(q)) > .7 * b.T
        if loose: end += 8                                     # long hair comes to rest later than the head
        way = [(b.go(b.head, bent(t))[0, 0] - b.head[0]) / b.T for t in range(end + 1)]; fly = follow(way, np) if loose else [0.] * (end + 1); at = []; last = None
        for t in [*range(0, end, 3 if limited.style(home) else 2), end]:
            m = {**bent(t), "sway": float(fly[t])}
            if last and t < end and all(abs(m[q] - last[q]) <= .004 * MOST.get(q, 1) for q in m): continue      # nothing has moved: the drawing before is held
            last = m; at.append(t); made.append(drawing(d, m, c.get("hands") == "stay", np) if any(m.values()) else d)
        front = b.front
    except (ValueError, KeyError) as e: raise chart.Wrong(f"this drawing cannot be bent: {e}. Make a chart of the kind gesture")
    origin = np.array(old["origin"], float); k = float(p["head"]); key = str(p["rows"][i])
    put = lambda who, t: {n: [round(float(v), 3) for v in (b.go(origin + np.array(q) * k, bent(t), n[0].upper() if n.endswith("hand") else None, c.get("hands") == "stay")[0] - origin) / k] for n, q in old["points"][who][key].items()}
    others = {w: q for w, q in old["people"].items() if w != c["who"]}; j = {w: takes.number(q["rows"], p["rows"][i]) for w, q in others.items()}
    new = {**old, "people": {c["who"]: {**p, "rows": at, "drawings": made}, **{w: {**q, "rows": [0], "drawings": [q["drawings"][j[w]]]} for w, q in others.items()}}, "air": None, "notes": None, "chart": chart.stamp(file), "bent": mark(old, c), "rest": end, "length": end + int(rows[-1]["hold"]),
           "points": {c["who"]: {str(t): put(c["who"], t) for t in at}, **{w: {"0": old["points"][w][str(q["rows"][j[w]])]} for w, q in others.items()}},
           **{name: {c["who"]: {str(t): old[name][c["who"]][key] for t in at}, **{w: {"0": old[name][w][str(q["rows"][j[w]])]} for w, q in others.items()}} for name in ("posture", "room") if name in old}}
    folder = home / "takes"
    chart.whole(folder / f"{name}.json.gz", new)
    chart.picture(new, folder / f"{name}.jpg"); chart.clip(new, folder / f"{name}.mp4")
    print(f"OK {name}: {len(at)} drawings bent out of {c['of']}{' (ROUGH, like the take it comes from)' if old.get('rough') else ''}. Look at {folder / name}.jpg and .mp4")
    if front and any(r.get("nod") for r in rows): print("  (seen from the front a nod becomes a tilt of the head to one side. Meant? If not, make a chart of the kind gesture)")
    return 0
