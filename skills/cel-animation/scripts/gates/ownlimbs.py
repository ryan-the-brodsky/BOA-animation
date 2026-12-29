"""Program gate: the neck and the arms of somebody whom a file of the film draws (people/NAME.py), measured on what is painted. The people of the stage have bones and a body in one piece; a drawing of your own has only what somebody has painted, and
these faults every question about "the arm" had let through at one time or another. Everything is measured in heads (crown to chin), so size, style and camera do not count:

    step     the arm jumps to the side: at the elbow or at the wrist both its edges are suddenly elsewhere. A cuff that is wider than the wrist is wider on both sides, and no step
    hook     a corner or the end of a line sticks out of the outline near the elbow or the wrist
    double   two outlines run beside each other along the arm: the sleeve was drawn twice, or a second one shines through
    order    arm and trunk lie over each other. Which is in front? The drawing says it (c.arm(..., lies="before")), and the paint has to agree. Nobody guesses it
    neck     how long and how wide the skin is that lies under c.neck, as far as nothing covers it, also from behind, where no chin helps. It ends where it has become half as wide again: there the shoulders begin
    between  the arm is there in the drawing before and in the one after, and in the one between them it is gone, or much shorter
    colour   the head turns, or another drawing of the same person comes, and hat, hair or collar have another colour

What one does not see is not asked: c.arm("left") alone, c.neck(seen="covered"), what lies outside the picture. "meant" of the shot excuses one arm or the neck until it is drawn anew (material.excused)."""
import numpy as np

import register
from material import excused, newer

DAY = "2026-12-29"                                             # films begun before are told, and nothing is refused
K = 180                                                        # points for one head: so large a figure is painted to be measured
STEP, ALONG = .09, .05                                         # so far may both edges of the arm go aside together on so short a way (heads). The arms of the kit and of the examples stay at .05 and below
NEAR = .22                                                     # so far from the jump of one edge the other one may jump
HOOK, THIN = .10, .07                                          # what sticks out so far and is thinner than that is the end of a line and no cloth
LINE, LONG = (.035, .20), .35                                  # two outlines so far apart, for so long
OVER = .25                                                     # of a forearm or an upper arm: from here on it matters which lies in front
NECK = {"front": (.45, 1 / 3, .70), "behind": (.45, 1 / 3, .70), "side": (.50, .24, .60)}      # the longest, the narrowest and the widest. From behind the people of the stage have .20 to .36 heads of skin between hair and shoulders, .42 to .54 wide
SHORT = .6                                                     # of its length in the drawings before and after
OTHER, MUCH = 14., .12                                         # so different (Lab) is another colour, and so much of the region has it


# -------------------------------------------------------------------- the paint
class Paper:
    """The figure on a sheet of its own, K points for a head"""

    def __init__(self, d):
        import skia as sk
        self.d, self.k = d, K / d.head
        b = d.box
        self.lo = np.array((b.left(), b.top()), float) - .3 * d.head
        self.size = [min(4000, int(v * self.k)) + 1 for v in (b.width() + .6 * d.head, b.height() + .6 * d.head)]
        self.ops, self.sk = [*d.ops, *d.front], sk
        self.kept = {}

    def at(self, p):
        return (np.asarray(p, float) - self.lo) * self.k

    def paint(self, name, ops):
        """BGRA of these steps alone"""
        from night import drawing
        if name not in self.kept:
            s = self.sk.Surface(*self.size)
            c = s.getCanvas()
            c.clear(0)
            c.scale(self.k, self.k)
            c.translate(*(-self.lo).tolist())
            drawing.play(c, ops)
            self.kept[name] = s.toarray(colorType=self.sk.ColorType.kBGRA_8888_ColorType)
        return self.kept[name]

    def block(self, *names):
        """The numbers of the steps that were drawn under these names. A layer that is only half in it is no layer"""
        B = {self.d.places.get("drawn", {}).get(n) for n in names} - {None}
        return [i for i, o in enumerate(self.ops) if o.block in B and o.kind not in ("layer", "end")]

    def alpha(self, name, I):
        return self.paint(name, [self.ops[i] for i in I])[..., 3] > 127


def _unit(v):
    return np.asarray(v, float) / max(1e-6, float(np.hypot(*v)))


def _way(P, step=1.):
    """The middle line of the arm: [(point, direction, which bone, how far from the last joint)], the direction turns slowly round the elbow"""
    S, E, W = P
    a, b = np.hypot(*(E - S)), np.hypot(*(W - E))
    u, v, soft = _unit(E - S), _unit(W - E), .22 * K
    out = []
    for t in np.arange(0, a + b + .55 * K, step):
        p = S + u * t if t < a else E + v * (t - a)
        g = float(np.clip((t - a + soft) / (2 * soft), 0, 1))
        out.append((p, _unit(u * (1 - g) + v * g), 0 if t < a else 1, t))
    return out, a, a + b


def _edges(A, p, n, far=.75 * K):
    """How far is the paint from here to both sides? Nothing, if there is none"""
    H, W = A.shape
    def on(q):
        x, y = int(round(q[0])), int(round(q[1]))
        return 0 <= x < W and 0 <= y < H and A[y, x]
    if not on(p):                                              # a joint may lie a little beside its sleeve
        near = [s * r for r in range(1, int(.18 * K)) for s in (1, -1) if on(p + n * s * r)]
        if not near:
            return None
        off = near[0]
    else:
        off = 0
    out = []
    for s in (-1, 1):
        r = off
        while abs(r - off) < far and on(p + n * (r + s)):
            r += s
        out.append(r)
    return out


def joints(d, side, paper=None):
    """[(what, where, how much, words)] of one arm that says where it is: step, hook, double"""
    import cv2
    a = (d.places.get("arms") or {}).get(side)
    s = paper or Paper(d)
    arm = s.block(side)
    if not a or not arm:
        return []
    hand = s.block(f"{side} hand")
    P = [s.at(a[j]) for j in ("shoulder", "elbow", "wrist")]
    whole, own = s.alpha(f"{side}+", sorted(arm + hand)), s.alpha(side, arm)
    way, elbow, wrist = _way(P)
    if elbow < .3 * K or wrist - elbow < .3 * K:               # it points at us: nothing to follow
        return []
    out, bend = [], np.degrees(np.arccos(np.clip(_unit(P[1] - P[0]) @ _unit(P[2] - P[1]), -1, 1)))
    where = lambda t: "elbow" if abs(t - elbow) < .4 * K else "wrist" if abs(t - wrist) < .3 * K else "upper arm" if t < elbow else "forearm"
    (ux, uy), (vx, vy) = P[1] - P[0], P[2] - P[1]
    turn, M = ux * vy - uy * vx, []
    for p, u, _, t in way:
        n = np.array([-u[1], u[0]])
        e = _edges(whole, p, n) if .2 * K < t < wrist + .2 * K else None
        inner = bend > 40 and abs(t - elbow) < .5 * K           # in the crook of a bent arm the line across meets the other half of the arm: only its outer edge counts there
        M.append((t, inner, None if not e else (e[0 if turn > 0 else 1],) * 2 if inner else tuple(e) if max(-e[0], e[1]) < .7 * K else None))
    m = int(ALONG * K)
    best, J = {}, np.zeros((len(M), 2))
    for i in range(len(M) - m):
        (_, g, x), (_, h, y) = M[i], M[i + m]
        if g == h and x is not None and y is not None:
            J[i] = y[0] - x[0], y[1] - x[1]
    near = int(NEAR * K)
    for i in np.nonzero(np.abs(J[:, 0]) > STEP * K)[0]:        # both edges go to the same side, one a little after the other if the end is round. A cuff, a sleeve that opens or a hand that spreads goes out on both, and there the signs differ
        o = J[max(0, i - near):i + near + 1, 1] * np.sign(J[i, 0])
        if (v := min(abs(J[i, 0]), float(o.max())) / K) > STEP:
            w = where(M[i][0] + m / 2)
            best[w] = max(best.get(w, 0), v)
    out += [("step", w, round(v, 2), f"at the {w} the arm jumps {v:.2f} heads to the side") for w, v in best.items() if w != "upper arm" or v > 1.5 * STEP]
    size = max(3, int(THIN * K)) | 1
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (size, size))
    rest = (own & ~(cv2.morphologyEx(own.astype(np.uint8), cv2.MORPH_OPEN, kernel) > 0)).astype(np.uint8)
    n, lab, stats, mid = cv2.connectedComponentsWithStats(rest)
    ways = np.array([q[0] for q in way])
    for i in range(1, n):
        if max(stats[i][2:4]) < HOOK * K:
            continue
        ys, xs = np.nonzero(lab == i)
        far = np.hypot(*(ways[:, None] - np.stack([xs, ys], 1)[None]).transpose(2, 0, 1)).min(0)
        t = way[int(np.hypot(*(ways - mid[i]).T).argmin())][3]
        if far.max() - far.min() > HOOK * K * .8 and t < wrist - .1 * K and where(t) in ("elbow", "wrist", "forearm"):
            out.append(("hook", where(t), round(float(far.max() - far.min()) / K, 2), f"near the {where(t)} the end of a line or a corner sticks {(far.max() - far.min()) / K:.2f} heads out of the arm"))
    im = s.paint(side, [s.ops[i] for i in arm])
    grey = im[..., :3].astype(float) @ (.114, .587, .299)
    light = float(np.median(grey[own])) if own.any() else 0.
    run = {0: [], 1: []}
    for p, u, _, t in way[::2]:
        nrm = np.array([-u[1], u[0]])
        e = _edges(own, p, nrm) if .25 * K < t < wrist - .15 * K and abs(t - elbow) > (.25 * K if bend > 25 else 0) else None
        for j, sgn in ((0, 1), (1, -1)):
            gap = None
            if e and e[1] - e[0] > .22 * K:
                v = [grey[int(q[1]), int(q[0])] < light - 45 for r in range(1, int(LINE[1] * K) + 6) if (q := (p + nrm * (e[j] + sgn * r)).round()) is not None and 0 <= q[0] < grey.shape[1] and 0 <= q[1] < grey.shape[0]]
                first = next((i for i, b in enumerate(v) if b), None)
                if first is not None and first < .03 * K:
                    stop = next((i for i in range(first, len(v)) if not v[i]), None)
                    second = next((i for i in range(stop, len(v)) if v[i]), None) if stop is not None else None
                    end = next((i for i in range(second, len(v)) if not v[i]), None) if second is not None else None
                    if end is not None and end - second < .07 * K and LINE[0] * K < second - first < LINE[1] * K:
                        gap = second - first
            run[j].append(gap)
    for G in run.values():
        most = now = 0
        was = None
        for g in G:
            now = now + 1 if g is not None and (was is None or abs(g - was) < .03 * K) else int(g is not None)
            was, most = g, max(most, now)
        if most * 2 > LONG * K:
            out.append(("double", "arm", round(most * 2 / K, 2), f"two outlines run beside each other for {most * 2 / K:.1f} heads"))
            break
    return out


def order(d, side, paper=None):
    """[(weight, words)]: which lies in front, arm or trunk? What the drawing says against what is painted; where it says nothing and they lie over each other, that is asked"""
    a = (d.places.get("arms") or {}).get(side)
    s = paper or Paper(d)
    arm = s.block(side)
    if not a or not arm or d.places.get("pictures"):
        return []
    limbs = {b for n, b in (d.places.get("drawn") or {}).items()}
    trunk = [i for i, o in enumerate(s.ops) if o.part == "body" and o.block not in limbs and o.kind not in ("layer", "end")]
    A = s.alpha(side, arm)
    before, behind = s.alpha(f"{side} before", [i for i in trunk if i < arm[0]]), s.alpha(f"{side} behind", [i for i in trunk if i > arm[-1]])
    S, E, W = (s.at(a[j]) for j in ("shoulder", "elbow", "wrist"))
    ys, xs = np.nonzero(A)
    X = np.stack([xs, ys], 1).astype(float)
    if not len(X):
        return []

    def off(p, q):
        t = np.clip(((X - p) @ (q - p)) / max(1e-6, float((q - p) @ (q - p))), 0, 1)
        return np.hypot(*(X - (p + t[:, None] * (q - p))).T)
    fore, out = off(E, W) < off(S, E), []
    near = np.hypot(*(X - S).T) < .55 * K                      # the shoulder itself always lies on the trunk
    for n, (part, mine) in enumerate((("upper arm", ~fore & ~near), ("forearm", fore & ~near))):
        if mine.sum() < 50:
            continue
        on, under = (float(q[ys[mine], xs[mine]].mean()) for q in (before, behind))
        told = "before" if s.ops[arm[0]].part == "front" else (d.places.get("lies") or {}).get(side, (None, None))[n]      # the part "front" is laid over everything
        what = f"the {side} {part}"
        if told is None:
            if max(on, under) > OVER:
                out.append((1, f"{what} and the trunk lie over each other ({100 * max(on, under):.0f} % of it), and the drawing does not say which is in front: c.arm(\"{side}\", ..., lies=\"before\") or \"behind\""))
        elif told == "before" and under > .15:
            out.append((2, f"{what} is said to lie before the trunk, and {100 * under:.0f} % of it is covered by the trunk: paint the arm after the trunk"))
        elif told == "behind" and on > .15 and on > under:
            out.append((2, f"{what} is said to lie behind the trunk, and it is painted over it ({100 * on:.0f} % of it): paint the arm before the trunk"))
    return out


# -------------------------------------------------------------------- the neck
def neck(d, paper=None):
    """{"long", "narrow", "seen"} in heads, of a neck that is named (c.neck) and to be seen; {} = it is covered, None = nobody has named it"""
    if "neck" not in d.places:
        return None
    q = d.places["neck"]
    if q is None:
        return {}
    s = paper or Paper(d)
    I = s.block("neck")
    if not I:
        return {"undrawn": True, "seen": q["seen"]}
    N = s.alpha("neck", I)
    late = [i for i, o in enumerate(s.ops) if i > I[-1] and o.kind not in ("layer", "end")]
    free = N & ~s.alpha("over the neck", late) if late else N
    a, b = s.at(q["skull"]), s.at(q["pit"])
    u = _unit(b - a)
    n, W = np.array([-u[1], u[0]]), []
    for t in np.arange(-.5 * K, np.hypot(*(b - a)) + .8 * K):
        p = a + u * t
        x, y = p.round().astype(int)
        e = _edges(free, p, n, 1.6 * K) if 0 <= x < N.shape[1] and 0 <= y < N.shape[0] and free[y, x] else None
        W.append((e[1] - e[0] + 1) / K if e else 0.)
    W = np.array(W)
    if not (W > 0).any():
        return {}
    first = int(np.nonzero(W > 0)[0][0])
    run = W[first:]
    stop = next((i for i in range(len(run)) if run[i] <= 0), len(run))
    run = run[:stop]
    if len(run) < .05 * K:                                     # a strip of skin between hair and collar
        return {}
    core = run[int(.1 * len(run)):] if len(run) > 10 else run  # under the hair its upper end may run out in a corner
    narrow = float(np.percentile(core, 15))
    wide = next((i for i in range(int(.05 * K), len(run)) if run[i] > 1.5 * narrow and i > int(np.argmin(core))), len(run))
    return {"long": round(wide / K, 2), "narrow": round(narrow, 2), "seen": q["seen"]}


def neck_wrong(m):
    """In words what is wrong with these numbers"""
    if not m or m.get("undrawn"):
        return ["the drawing names a neck and paints nothing under that name: its skin stands indented under `with c.neck(...)`"] if m else []
    long, thin, thick = NECK[m["seen"]]
    out = []
    if m["long"] > long:
        out.append(f"the neck is too long: {m['long']:.2f} heads of skin from the {'hair' if m['seen'] == 'behind' else 'chin'} to where the shoulders or the cloth begin, at most {long:.2f}")
    if m["narrow"] < thin:
        out.append(f"the neck is too thin: {m['narrow']:.2f} heads, at least {thin:.2f}")
    if m["narrow"] > thick:
        out.append(f"the neck is too thick: {m['narrow']:.2f} heads, at most {thick:.2f}")
    return out


# -------------------------------------------------------------------- one drawing beside the other
def colours(d, paper=None):
    """{region: [(share, Lab)]} of what covers the head (hair, hat) and of the cloth round the neck, by the colours of the drawing and not of the light"""
    import cv2
    s = paper or Paper(d)
    h = d.places["head"]
    chin, down = s.at(h["chin"]), h["down"]
    side = np.array([-down[1], down[0]])
    im = s.paint("all", s.ops)
    ys, xs = np.nonzero(im[..., 3] > 200)
    X = np.stack([xs, ys], 1) - chin
    y, x = X @ down / K, np.abs(X @ side) / K
    out = {}
    hair = s.alpha("hair", [i for i, o in enumerate(s.ops) if o.part == "hair" and o.kind not in ("layer", "end")])
    skin = [i for i in s.block("neck", "left hand", "right hand")]
    bare = s.alpha("skin", skin) if skin else np.zeros(hair.shape, bool)
    for name, here in (("hair or hat", hair[ys, xs]), ("cloth at the neck", (y > .12) & (y < .9) & (x < .9) & ~hair[ys, xs] & ~bare[ys, xs])):
        if here.sum() < .02 * K * K:
            continue
        L = cv2.cvtColor(np.float32(im[ys[here], xs[here], :3][None]) / 255, cv2.COLOR_BGR2Lab)[0]
        L = L[L[:, 0] > 22] if (L[:, 0] > 22).mean() > .3 else L      # the ink of the lines
        found = []
        rest = L
        while len(rest) > MUCH * len(L) and len(found) < 4:
            q = np.round(rest / 6).astype(int)
            v, n = np.unique(q, axis=0, return_counts=True)
            c = np.median(rest[(q == v[n.argmax()]).all(1)], 0)
            near = np.linalg.norm(rest - c, axis=1) < OTHER * .7
            if near.mean() * len(rest) < MUCH * len(L):
                break
            found.append((round(float(near.sum() / len(L)), 2), [round(float(z), 1) for z in c]))
            rest = rest[~near]
        out[name] = found
    return out


def recoloured(a, b):
    """[(region, how different)]: the largest colour of a region in one drawing that the other one has nowhere there"""
    out = []
    for r in set(a) & set(b):
        for A, B in ((a[r], b[r]), (b[r], a[r])):
            if A and B:
                far = min(float(np.linalg.norm(np.subtract(A[0][1], q[1]))) for q in B)
                if far > OTHER:
                    out.append((r, round(far)))
                    break
    return out


def long(d, side):
    a = (d.places.get("arms") or {}).get(side)
    return None if not a else sum(float(np.hypot(*np.subtract(a[p], a[q]))) for p, q in (("elbow", "shoulder"), ("wrist", "elbow"))) / d.head


def between(D):
    """D: the drawings of one person in the order in which one sees them -> [(number of the drawing, weight, words)]"""
    out = []
    for i in range(1, len(D) - 1):
        for side in ("left", "right"):
            a, x, b = (long(D[j], side) for j in (i - 1, i, i + 1))
            if a and b and (D[i].places.get("arms") or {}):
                if x is None:
                    out.append((i, 1, f"the {side} arm is there in the drawing before and in the one after, and not in this one between them. Draw it on its way, or say what covers it: \"meant\": {{\"arm NAME\": \"it is behind the door\"}}"))
                elif x < SHORT * min(a, b):
                    out.append((i, 1, f"the {side} arm is {x:.1f} heads long, before and after it {a:.1f} and {b:.1f}: between two poses an arm goes in a bow and keeps its length"))
    return out


# -------------------------------------------------------------------- the gate
def drawings(M, name, who):
    """[(row, Drawing)] of this person in this shot, in the order in which one sees them; only what a file of the film draws"""
    from night import film
    s = M.machine.shot(name)
    s.arrange(1.)
    P = [p for p in s.persons if p.who == who and not isinstance(p, film.Taken) and not p.row.get("wanted") and not p.row.get("only_things") and getattr(p.first[0].file, "suffix", "") == ".py"]
    return [(p.row, p.first[0]) for p in sorted(P, key=lambda p: p.row.get("enters", 0))]


def look(M, P):
    out = {}
    if not M.made:
        return out
    for p in P:
        who, bad, known, was, first = p.about["who"], [], {}, None, 2 if newer(M, DAY) else 1
        for name in p.shots:
            r = next((r for r in register.rows(M, name) if r["kind"] == "person" and r["id"] == who), None)
            if r is None or not str(r["by"]).startswith("people/") or r.get("take"):
                continue
            s, D = M.shot(name), drawings(M, name, who)
            free = excused(M, s, who, "arms") or excused(M, s, who, "arm")
            for row, d in D:
                k = id(d)
                if k not in known:                             # the same drawing stands in many shots
                    q, L = Paper(d), []
                    for side in [n for n, a in (d.places.get("arms") or {}).items() if a]:
                        L += [("arm", 2 if w == "step" else 1, f"{who}: {say} ({side} arm)") for w, _, _, say in joints(d, side, q)]
                        L += [("arm", w, f"{who}: {say}") for w, say in order(d, side, q)]
                    L += [("neck", 2, f"{who}: {say}") for say in neck_wrong(neck(d, q))]
                    known[k] = L, colours(d, q)
                L, c = known[k]
                bad += [(min(w, first), name, say) for part, w, say in L if not (free if part == "arm" else excused(M, s, who, "neck"))]
                wears = str(s["row"].get("wears") or row.get("state", {}).get("wears") or "")
                if was and was[1] == wears and was[2] is not d and not excused(M, s, who, "colour"):
                    bad += [(1, name, f"{who}: {region} has another colour than in shot {was[3]} (difference {far}). A head that turns takes its hat, its hair and its collar with it") for region, far in recoloured(was[0], c)]
                was = c, wears, d, name
            if not free:
                bad += [(w, name, f"{who}: {say.replace('NAME', who)}") for _, w, say in between([d for _, d in D])]
        if bad:
            bad = sorted(dict.fromkeys(bad), key=lambda q: -q[0])
            seen = list(dict((b[2], b) for b in reversed(bad)).values())[::-1]
            seen.sort(key=lambda q: -q[0])
            out[p.key] = {"weight": seen[0][0], "say": " ".join(f"Shot {n}: {say}." for _, n, say in seen[:4]) + (f" And {len(seen) - 4} more." if len(seen) > 4 else "") + " Look at it large.", "shots": sorted({q[1] for q in bad}), "numbers": {"places": len(seen)}}
    return out
