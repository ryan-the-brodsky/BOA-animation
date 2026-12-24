#!/usr/bin/env python3
"""movement.py - is this movement drawn, or only pushed? Measures one movement in any film file.

  python3 movement.py FILM FIRST LAST head=PIXELS [box=X,Y,X2,Y2] [strip=OUT.jpg]
          [heat=quiet|talk|tense|wild] [chart=CHART.json from=PICTURE [origin=X,Y]] [export=CHART.json] [camera=no] [json=OUT.json]

FILM         any file that OpenCV opens. FIRST, LAST: numbers of film pictures, the first of the film is 0.
             Take the whole movement and at least 16 pictures after its largest step: the ending decides.
head         height of the person's head in the picture, in pixels of the film. All ways are given in heads.
box          the part of the picture in which the person moves, in pixels of the film. Without it: everything.
strip        writes every NEW drawing side by side, with the picture number and how much of it is new. LOOK AT IT.
chart, from  a timing chart (chart.py) and the film picture on which it starts: does a new drawing come where
             the chart says, does it lie as far on its way, do the contacts stay (needs origin and points)?
heat         how warm the scene is (heat.py): a quiet one may stand still for longer after a movement. Without it: talk.
export       writes what was measured as a chart: when each drawing comes, how long it stays, how far it is.
camera=no    do not try to take out the movement of the camera (few things in the background, flashes).

First word of the answer: OK, LOOK or CANNOT RUN (exit 0, 1, 2). LOOK is no verdict on the drawing: it says
which number lies outside what professional films do. One LOOK is a false alarm in about one of four professional
movements, and OK proves nothing: three in ten of our weak ones pass. The strip decides. Needs numpy and opencv, nothing else.
"""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import sys, json, os
import heat
try:
    import numpy as np, cv2
except ImportError as e:
    print("CANNOT RUN: numpy and opencv are needed:", e); sys.exit(2)

# What professional films do. low, high: outside of it the program says LOOK. mid: the middle value.
# source: how it was measured. chart.py reads the same table for its check BEFORE anybody draws.
LIMITS = {
 "pushed_share": dict(value=.88, what="a step counts as pushed when one shift, turn and size explains this share of the changed lines"),
 "pushed_way": dict(value=.35, what="and is at least this long, in heads"),
 "pushes": dict(low=None, high=1, mid=0, needs="", what="steps in which one drawing is only pushed", source="23 professional and 23 of our movements, chosen by hand"),
 "rest": dict(low=None, high=4, mid=1, needs="16 pictures after the largest step", what="longest time without a new drawing after that step", source="29 movements of people in four drawn films of 1941-42; limit from two films, tested on the two others"),
 "after": dict(low=None, high=None, mid=2.4, needs="16 pictures after the largest step", what="change 4 to 16 pictures after the largest step", source="the same. No limit: a hard pull that settles in tiny drawings has little of it too"),
 "before": dict(low=.4, high=None, mid=1.9, needs="12 pictures before the largest step", what="change 12 to 4 pictures before the largest step", source="33 movements, the same films; WEAK: the difference to our films is not certain"),
 "largest": dict(low=None, high=.25, mid=.13, needs="24 pictures around the largest step", what="share of the largest step in all change", source="the same films"),
 "uneven": dict(low=None, high=.45, mid=0., needs="five drawings near the largest step", what="share of drawings that stay longer or shorter", source="the same films"),
 "share": dict(low=None, high=.2, mid=0., needs="", what="a drawing lies this far beside its place in the chart", source="a guess, not measured"),
 "contact": dict(low=None, high=.1, mid=0., needs="", what="heads a touching part may move", source="a guess: the error of the measurement is about .05"),
}
HEAD = 30          # every person is brought to a head of 30 points before measuring
DIFF = 26          # of 255: from here on a point is different, after one point of play in every direction
NEW = .05          # head areas (head x head): from here on a picture shows a new drawing ...
DUST = .02         # ... and at least this share of the largest change: less is dust, leaves, grain
SHIFTS = [(x, y) for x in (-1, 0, 1) for y in (-1, 0, 1)]


def stop(why):
    print("CANNOT RUN:", why); sys.exit(2)


# ---------------------------------------------------------------- pictures
def read(film, a, b, head):
    """the pictures a to b, made so small that the head is 1.5 times the size we measure with (saves memory), and how much smaller"""
    v = cv2.VideoCapture(film)
    if not v.isOpened(): stop(f"cannot open {film}")
    n = int(v.get(cv2.CAP_PROP_FRAME_COUNT)); fps = v.get(cv2.CAP_PROP_FPS) or 24.
    if a < 0 or b >= n or b - a < 4: stop(f"pictures {a} to {b}: the film has 0 to {n - 1}, and a movement needs five or more")
    v.set(cv2.CAP_PROP_POS_FRAMES, a); out = []; g = min(1., 1.5 * HEAD / head)
    for _ in range(b - a + 1):
        ok, f = v.read()
        if not ok: break
        out.append(cv2.resize(f, None, fx=g, fy=g, interpolation=cv2.INTER_AREA) if g < 1 else f)
    if len(out) < b - a + 1: stop(f"only {len(out)} of {b - a + 1} pictures could be read")
    return out, fps, g


def difference(a, b):
    """largest difference of the colours when a may lie one point off"""
    m = None; b = b.astype(np.int16)
    for x, y in SHIFTS:
        d = np.abs(np.roll(a, (y, x), (0, 1)).astype(np.int16) - b).max(2); m = d if m is None else np.minimum(m, d)
    return m


def lines(f):
    g = f.astype(np.float32); x = cv2.Sobel(g, cv2.CV_32F, 1, 0); y = cv2.Sobel(g, cv2.CV_32F, 0, 1); return np.sqrt(x * x + y * y).max(2)


def follow_camera(fr, box, use):
    """where the background goes from picture to picture, seen outside the box if there is enough of it"""
    M = [np.eye(3)]
    if not use: return M * len(fr)
    g = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) for f in fr]; H, W = g[0].shape; mask = np.full((H, W), 255, np.uint8)
    cv2.rectangle(mask, box[:2], box[2:], 0, -1)
    if (mask > 0).mean() < .18: mask[:] = 255
    for a, b in zip(g, g[1:]):
        p = cv2.goodFeaturesToTrack(a, 400, .01, 8, mask=mask); T = np.eye(3)
        if p is not None and len(p) >= 12:
            q, s, _ = cv2.calcOpticalFlowPyrLK(a, b, p, None, winSize=(21, 21), maxLevel=4); k = s[:, 0] > 0
            if k.sum() >= 12:
                A, i = cv2.estimateAffinePartial2D(p[k], q[k], method=cv2.RANSAC, ransacReprojThreshold=1.)
                if A is not None and i.mean() > .35 and i.sum() >= 10: T[:2] = A
        M.append(T @ M[-1])
    return M


class Movement:
    """the pictures of one movement; view(i, j) shows picture i through the camera of picture j, cut to the box"""
    def __init__(self, film, a, b, head, box=None, camera=True):
        fr, self.fps, g = read(film, a, b, head); H, W = fr[0].shape[:2]; box = [int(v * g) for v in box] if box else [0, 0, W, H]; head *= g
        s = HEAD / head
        if s < .9: fr = [cv2.GaussianBlur(f, (0, 0), .45 / s) for f in fr]
        self.fr, self.s, self.n, self.box, self.g, self.head = fr, s, len(fr), box, g, head
        k = min(1., 854 / W); small = [cv2.resize(f, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) for f in fr]
        K = np.diag([k, k, 1.]); M = follow_camera(small, [int(v * k) for v in box], camera)
        self.M = [np.linalg.inv(K) @ m @ K for m in M]
        self.Z = np.array([[s, 0, -box[0] * s], [0, s, -box[1] * s], [0, 0, 1.]]); self.size = (max(8, int((box[2] - box[0]) * s)), max(8, int((box[3] - box[1]) * s)))

    def view(self, i, j):
        T = (self.Z @ self.M[j] @ np.linalg.inv(self.M[i]))[:2]
        ok = cv2.warpAffine(np.full(self.fr[i].shape[:2], 255, np.uint8), T, self.size) > 250
        f = cv2.warpAffine(self.fr[i], T, self.size, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); return cv2.GaussianBlur(f, (3, 3), 0), ok

    def changed(self, i, j):
        A, ok = self.view(i, j); B, _ = self.view(j, j); return (difference(A, B) > DIFF) & ok, A, B

    def amounts(self):
        return np.array([0.] + [self.changed(i - 1, i)[0].sum() / HEAD ** 2 for i in range(1, self.n)])

    def person(self, i, j, among):
        """lines of picture i and j that changed and are not background (what most other pictures show is background)"""
        D, A, B = self.changed(i, j); va = np.zeros(D.shape, np.int16); vb = va.copy(); c = 0
        for k in among:
            if abs(k - j) < 2: continue
            o, ok = self.view(k, j); c += 1; o = o.astype(np.int16)
            vb += (np.abs(o - B).max(2) <= DIFF) & ok; va += (np.abs(o - A).max(2) <= DIFF) & ok
        need = max(3, int(np.ceil(.5 * c))); ch = cv2.dilate(D.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
        return A, B, (lines(A) > 90) & ch & ~(va >= need + 1), (lines(B) > 90) & ch & ~(vb >= need)


# ---------------------------------------------------------------- one drawing, pushed?
def similar(r, s, cx, cy, x, y):
    M = cv2.getRotationMatrix2D((cx, cy), r, s); M[0, 2] += x; M[1, 2] += y; return M


def pushed(A, B, eA, eB):
    """the best single shift, turn and size that makes A into B: share of B's changed lines it explains, and the way in heads"""
    yb, xb = np.where(eB); ya, xa = np.where(eA)
    if len(xb) < 50 or len(xa) < 30: return None
    k = np.random.default_rng(1).permutation(len(xb))[:1200]; pts = np.stack([xb[k], yb[k]], 1).astype(np.float32); want = B[yb[k], xb[k]].astype(np.int16)
    cx, cy = float(xa.mean()), float(ya.mean())

    def score(v):
        I = cv2.invertAffineTransform(similar(v[0], v[1], cx, cy, v[2], v[3])); q = (pts @ I[:, :2].T + I[:, 2]).astype(np.float32); m = None
        for x, y in SHIFTS:
            d = np.abs(cv2.remap(A, q[:, :1] + x, q[:, 1:] + y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(255, 0, 255))[:, 0].astype(np.int16) - want).max(1)
            m = d if m is None else np.minimum(m, d)
        return float((m <= DIFF).mean())
    ea = cv2.GaussianBlur(eA.astype(np.float32), (0, 0), 2.)[::2, ::2]; eb = cv2.GaussianBlur(eB.astype(np.float32), (0, 0), 2.)[::2, ::2]
    h, w = ea.shape; ph, pw = cv2.getOptimalDFTSize(2 * h), cv2.getOptimalDFTSize(2 * w); FB = np.fft.rfft2(eb, (ph, pw)); cand = []
    for r in range(-50, 51, 5):
        for s in (.93, 1, 1.07):
            wa = cv2.warpAffine(ea, cv2.getRotationMatrix2D((cx / 2, cy / 2), r, s), (w, h))
            c = np.fft.irfft2(FB * np.conj(np.fft.rfft2(wa, (ph, pw))), (ph, pw)) / (np.sqrt((wa ** 2).sum()) + 1e-6)
            i = int(c.argmax()); y, x = divmod(i, pw); y = y - ph if y > ph // 2 else y; x = x - pw if x > pw // 2 else x; cand.append((float(c.max()), r, s, 2 * x, 2 * y))
    best, seen = None, []
    for c in [(0, 0, 1, 0, 0)] + sorted(cand, reverse=True):
        c = c[1:]
        if any(abs(c[0] - q[0]) <= 5 and abs(c[2] - q[2]) <= 4 and abs(c[3] - q[3]) <= 4 for q in seen): continue
        seen.append(c); v = [score(c)] + list(c)
        if len(seen) > 6: break
        for st in ((3, .03, 2, 2), (1.2, .012, 1, 1), (.5, .006, .5, .5)):
            go = True
            while go:
                go = False
                for i, d in enumerate(st):
                    for g in (d, -d):
                        q = list(v); q[i + 1] += g
                        if not .8 <= q[2] <= 1.25: continue
                        q[0] = score(q[1:])
                        if q[0] > v[0] + 1e-4: v = q; go = True
        if best is None or v[0] > best[0]: best = v
    I = cv2.invertAffineTransform(similar(best[1], best[2], cx, cy, best[3], best[4])); p = pts.astype(float); d = p - (p @ I[:, :2].T + I[:, 2])
    return dict(share=round(best[0], 3), way=round(float(np.median(np.hypot(d[:, 0], d[:, 1]))) / HEAD, 3), shift=np.round(np.median(d, 0) / HEAD, 3).tolist(), turn=round(best[1], 1), size=round(best[2], 3))


# ---------------------------------------------------------------- the numbers
def measure(m):
    a = m.amounts(); new = [0] + [i for i in range(1, m.n) if a[i] > max(NEW, DUST * a.max())]; r = dict(pictures=m.n, new=new, amount=np.round(a, 3).tolist())
    if len(new) < 2: return dict(r, still=True)
    top = int(a.argmax()); b = a / a[top]; r["peak"] = top
    r["holds"] = np.diff(new + [m.n]).tolist()
    if m.n - 1 - top >= 16:
        r["after"] = float(b[top + 4:top + 17].sum()); t = [top] + [i for i in new if top < i <= top + 16] + [top + 17]; r["rest"] = int(np.diff(t).max()) - 1
    if top >= 12: r["before"] = float(b[top - 12:top - 3].sum())
    w = b[max(0, top - 14):top + 19]
    if len(w) >= 24: r["largest"] = float(1 / w.sum())
    t = [i for i in new[1:] if top - 12 <= i <= top + 14]; d = np.diff(t)
    if len(d) > 3: r["uneven"] = float(np.mean(d != np.median(d)))
    among = new if len(new) <= 24 else new[::2]; steps = []
    for p, q in zip(new, new[1:]):
        if a[q] < .1 * a[top]: continue
        s = pushed(*m.person(p, q, among))
        if s: steps.append(dict(at=q, **s))
    r["steps"] = steps; r["pushes"] = [s["at"] for s in steps if s["share"] >= LIMITS["pushed_share"]["value"] and s["way"] >= LIMITS["pushed_way"]["value"]]
    r["longest"] = max([s["way"] for s in steps if s["share"] >= .3] or [0.])
    return r


def verdict(r, warm=None):
    """rows: what, value, professional range, words; and the list of things to look at"""
    rows, look = [], []
    def row(k, v, say):
        L = {**LIMITS[k], "high": heat.of(warm)["rest"]} if k == "rest" and warm else LIMITS[k]
        want = ("no limit" if L["low"] is None and L["high"] is None else f'up to {L["high"]}' if L["low"] is None else f'{L["low"]} or more') + f', middle {L["mid"]}'
        if v is None: rows.append((L["what"], "-", want, "not measured, needs " + L["needs"])); return
        bad = (L["low"] is not None and v < L["low"]) or (L["high"] is not None and v > L["high"])
        if bad: look.append(say)
        rows.append((L["what"], f"{v:.2f}" if isinstance(v, float) else str(v), want, "LOOK" if bad else "ok"))
    row("pushes", len(r["pushes"]), f"one drawing is pushed on pictures {r['pushes']}: draw these anew")
    row("rest", r.get("rest"), "the movement stops dead: parts, hair and cloth must come to rest one after the other, in smaller and smaller drawings")
    row("after", r.get("after"), "")
    row("before", r.get("before"), "the largest change comes out of nothing: is a preparation missing, or is it an accident?")
    row("largest", r.get("largest"), f"too much of the change comes in one jump (picture {r['peak']}): a drawing between is missing there")
    row("uneven", r.get("uneven"), "drawings lie unevenly long (ones and threes mixed): choose twos, or ones for a fast part, and stay with it")
    return rows, look


# ---------------------------------------------------------------- the timing chart
KEYS = ("start", "windup", "extreme", "contact", "over", "rest", "key")


def far(m, i, j):
    """how different two pictures are, in head areas"""
    return m.changed(i, j)[0].sum() / HEAD ** 2


def against_chart(m, r, chart, start, first, origin):
    """does the film do what the chart says? start: film picture of the chart's 0; first: film picture of our 0"""
    D = chart["drawings"]; o = start - first; at = [d["at"] + o for d in D]; new = r["new"]; say, look = [], []
    inside = [i for i in at if 0 < i < m.n]; miss = [i for i in inside if i not in new]; extra = [i for i in new[1:] if at[0] < i <= at[-1] and i not in at]
    say.append(f"drawings of the chart inside the range: {len(inside)}, of these new on the right picture: {len(inside) - len(miss)}")
    if miss: look.append(f"no new drawing on chart pictures {[i - o for i in miss]}")
    if extra: look.append(f"new drawings that the chart does not know on {[i - o for i in extra]}")
    keys = [k for k, d in enumerate(D) if d["is"] in KEYS]
    for ka, kb in zip(keys, keys[1:]):
        if not (0 <= at[ka] and at[kb] < m.n): continue
        for k in range(ka + 1, kb):
            if "share" not in D[k]: continue
            x, y = far(m, at[ka], at[k]), far(m, at[k], at[kb])
            if x + y < .1: continue
            got = x / (x + y)
            if abs(got - D[k]["share"]) > LIMITS["share"]["high"]: look.append(f'chart picture {D[k]["at"]}: planned {D[k]["share"]:.2f} of the way, looks like {got:.2f}')
    pts = [(at[k], d["points"]) for k, d in enumerate(D) if d.get("points") and 0 <= at[k] < m.n]
    for c in chart.get("contacts", []):
        a, b = c["at"] + o, min(c.get("until", c["at"]) + o, m.n - 1); P = [p[c["part"]] for i, p in pts if i == a and c["part"] in p]
        if not (P and origin and 0 <= a < b): say.append(f'contact of the {c["part"]}: not tested (needs points on that picture, origin=X,Y and the pictures)'); continue
        x, y = [(origin[k] * m.g + P[0][k] * m.head - m.box[k]) * m.s for k in (0, 1)]; w = int(HEAD * .35); x, y = int(round(x)), int(round(y)); A, _ = m.view(a, a); worst = 0
        if not (w < x < m.size[0] - w and w < y < m.size[1] - w): say.append(f'contact of the {c["part"]}: lies at the edge, not tested'); continue
        for i in [i for i in new if a < i <= b]:
            B, _ = m.view(i, a); R = HEAD; x0, y0 = max(0, x - w - R), max(0, y - w - R); res = cv2.matchTemplate(B[y0:y + w + R, x0:x + w + R], A[y - w:y + w, x - w:x + w], cv2.TM_CCOEFF_NORMED); _, v, _, q = cv2.minMaxLoc(res)
            if v > .8: worst = max(worst, float(np.hypot(x0 + q[0] + w - x, y0 + q[1] + w - y)) / HEAD)
        say.append(f'contact of the {c["part"]}: moves {worst:.2f} heads while it should stay')
        if worst > LIMITS["contact"]["high"]: look.append(f'the {c["part"]} slides {worst:.2f} heads while it touches the {c.get("on", "ground")}')
    say.append("order of the parts (follows, stops): not judged from the film; see the strip")
    return say, look


def as_chart(m, r, who="?", kind="?"):
    """what was measured, in the form of a timing chart. Keys, names and reasons are for a person to fill in."""
    new = r["new"]; end = new[-1]; out = []
    for k, i in enumerate(new):
        d = {"at": i, "is": "start" if k == 0 else "rest" if k == len(new) - 1 else "between", "hold": r["holds"][k]}
        if 0 < k < len(new) - 1:
            x, y = far(m, 0, i), far(m, i, end); d["share"] = round(float(x / max(x + y, 1e-6)), 2)
        s = [s for s in r.get("steps", []) if s["at"] == i]
        if s: d["measured"] = {"new": r["amount"][i], "explained by one push": s[0]["share"], "way": s[0]["way"]}
        out.append(d)
    return {"who": who, "kind": kind, "because": "", "leaves": "", "leads": "", "follows": {}, "contacts": [], "drawings": out}


def strip(m, r, path):
    """every new drawing, camera taken out, at most 1800 points wide"""
    T = []; h = 170
    for i in r["new"]:
        f = m.view(i, i)[0]; f = cv2.resize(f, None, fx=h / f.shape[0], fy=h / f.shape[0], interpolation=cv2.INTER_AREA if f.shape[0] > h else cv2.INTER_CUBIC); f = np.vstack([np.zeros((18, f.shape[1], 3), np.uint8), f])
        s = [s for s in r.get("steps", []) if s["at"] == i]; red = i in r.get("pushes", [])
        cv2.putText(f, f"{i}  new {r['amount'][i]:.1f}" + (f"  {'PUSHED' if red else 'one piece'} {s[0]['share']:.2f}" if s else ""), (3, 13), 0, .38, (80, 80, 255) if red else (255, 255, 255), 1, cv2.LINE_AA); T.append(f)
    c = max(1, 1800 // (T[0].shape[1] + 4)); T = [np.hstack([t, np.zeros((t.shape[0], 4, 3), np.uint8)]) for t in T]
    while len(T) % c: T.append(np.zeros_like(T[0]))
    cv2.imwrite(path, np.vstack([np.hstack(T[k:k + c]) for k in range(0, len(T), c)]), [cv2.IMWRITE_JPEG_QUALITY, 85])


def main(argv):
    pos = [a for a in argv if "=" not in a or os.path.exists(a)]; opt = dict(a.split("=", 1) for a in argv if a not in pos)
    if len(pos) != 3: print(__doc__); stop("give FILM FIRST LAST")
    unknown = set(opt) - {"head", "box", "strip", "chart", "from", "origin", "export", "camera", "json", "heat"}
    if unknown: stop(f"unknown: {', '.join(sorted(unknown))}")
    try:
        film, a, b = pos[0], int(pos[1]), int(pos[2]); box = [int(v) for v in opt["box"].split(",")] if "box" in opt else None; head = float(opt["head"]) if "head" in opt else None; origin = [float(v) for v in opt["origin"].split(",")] if "origin" in opt else None
        chart = json.load(open(opt["chart"])) if "chart" in opt else None; start = int(opt.get("from", a))
        heat.of(opt.get("heat"))
    except (ValueError, OSError) as e: stop(e)
    if head is None:
        v = cv2.VideoCapture(film); head = (v.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0) / 5; v.release()
        if not head: stop(f"cannot open {film}")
        print(f"(head= is missing: taken as a fifth of the picture, {head:.0f} pixels. Ways in heads are only as good as this.)")
    m = Movement(film, a, b, head, box, opt.get("camera") != "no"); r = measure(m)
    if r.get("still"): print("LOOK: nothing moves here; every picture is the same drawing"); return 1
    rows, look = verdict(r, opt.get("heat")); say = []
    if chart: say, more = against_chart(m, r, chart, start, a, origin); look += more
    print("LOOK" if look else "OK", f"- {len(r['new'])} drawings in {m.n} pictures ({len(r['new']) / m.n * m.fps:.0f} a second); largest change on picture {r['peak']} (film {a + r['peak']})")
    for w in look: print("  *", w)
    for x in rows: print("   {:52s} {:>6s}   professional {:26s} {}".format(*x))
    print("   new drawings on:", " ".join(str(i) for i in r["new"])); print("   they stay:      ", " ".join(str(i) for i in r["holds"])); print(f"   longest step of the body: {r['longest']:.2f} heads")
    for s in say: print("   chart:", s)
    if "strip" in opt: strip(m, r, opt["strip"]); print("   strip:", opt["strip"], "- look at it, the numbers do not see a wrong knee")
    if "export" in opt: json.dump(as_chart(m, r), open(opt["export"], "w"), indent=1); print("   chart written:", opt["export"])
    if "json" in opt: json.dump(r, open(opt["json"], "w"), default=float)
    return 1 if look else 0


if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
