"""Gates that measure the printed film, any film: each says in which shot, or at which cut, and from which picture on. The measuring itself is in measured.py, once for each movie.

Where the limits come from: seven professional films (filmstats.py names them), taken apart into 459 shots of a second or more. A shot is named with weight 1 when fewer than one in twenty of those shots
goes so far, with weight 2 when fewer than one in fifty does. When the whole film lies outside the range of all seven, the shots that push it there are faults, and no more of them than are needed to
bring it back. What says GUESS rests on nothing but our own eyes and has weight 1."""
import re

import numpy as np

import filmcheck
import filmstats
import heat
from material import card, read, sha, sudden, write
from measured import edges, kept, measured, small, source

# A film with a style of its own (about.json, "style") is asked otherwise: what is allowed stands in the profile.json of that style, film.nothing and film.drawings, read off real work with a ruler of its own (stylekit/bodyshare.py)
HOLD = 1.5, 2.3                # seconds in which nothing moves, one shot in 20, one in 50 (scripts/heat.py knows better if the storyboard says how warm the scene is)
STILL = 14.3, 8.7              # % of the time of a whole film: the most of the seven, and the upper end of their middle half
STILL_SHOT = 32., 54.          # % of the time of a shot of three seconds or more, one shot in 20, one in 50
FEW = 5                        # a film of fewer shots has no share of its own: every shot is judged alone
NEW = 11.7, 9.                 # new drawings a second while anything moves: one shot in 50 has fewer, none of 444 has fewer. One person alone on twos has 12
FILM_NEW = 18.3, 19.9          # the same for a whole film: the least of the seven, and the middle one
THREE = 89., 49.8, 44.5        # % of a shot with three or more moving things, one in 20; the most of a whole film; the upper end of the middle half
RESTLESS = 7.2, 11.7           # seconds without 8 quiet pictures, one shot in 20, one in 100. Measured on shots without any rest, so the true value lies a little higher
CAMERA = 5.8, 10.8             # seconds of one camera move, one in 20, one in 100
SHAKE = 2.8, 6.                # seconds of a shaking camera, one in 20, one in 100
WHOLE = 30., 58.               # % of the pictures of a shot in which more than half of the picture is drawn anew, one in 20, one in 100
MOST, LINES = .6, .03           # a pushed thing covers at most this share of the picture (else it is the camera), and at least this share of its place is drawn lines. GUESS, after 24 places looked at
FAINT = 60., 3, 25., .15       # GUESS: strength of a trembling place, times, % of the picture, and share of a wholly trembling one, under which nobody minds: with 10 and 5 it named 51 shots of a film whose client never spoke of it
AROUND = .01                   # share of the surroundings that may change when something pops up by mistake. Without it all of fourteen places named in two minutes of film were things that passed by
NEAR = .15, 2.78               # share of the new picture that stood in the old one, from which on it was right in 26 of 27 cuts looked at by eye (below: 10 of 14); most cuts of this kind in a professional film, %


# -------------------------------------------------------------------- small helpers
class Film:
    def __init__(self, M):
        self.M, self.fps, self.E = M, M.fps, {s: (a, b) for s, a, b in edges(M)}
        self.S = {}
        for s in measured(M, "stats")["shots"]:                # should two pieces fall into one shot of the list, the longer one speaks for it
            if s["shot"] not in self.S or s["n"] > self.S[s["shot"]]["n"]:
                self.S[s["shot"]] = s

    def at(self, s, f):
        """A picture of a shot in the words of an editor: minute, second, picture."""
        t = int(self.E[s][0] + f)
        q = round(self.fps)
        return f"{t // q // 60}:{t // q % 60:02d}+{t % q:02d}"

    def heat(self, s):
        return heat.near(self.M.home, self.M.shot(s)["row"].get("heat")) if self.M.made else None

    def look(self, gate, key, F, boxes=None, across=0):
        """The pictures of the print that show it. F: [(shot, picture)]; boxes: {number in F: [x0, y0, x1, y1] in points of a picture 1920 wide}"""
        import cv2
        files = kept(self.M).measure()["files"]                # the same shots, the same pictures: the card of the last print is still right
        file = self.M.out / "looks" / f"{gate}-{key}-{sha([files[s] for s, _ in F], F, boxes, across)[:8]}.jpg"
        if file.exists():
            return str(file)
        for old in file.parent.glob(f"{gate}-{key}-????????.jpg"):
            old.unlink(missing_ok=True)
        src = source(self.M)
        N = [self.E[s][0] + max(0, min(self.E[s][1] - self.E[s][0] - 1, int(f))) for s, f in F]
        got, P = src.grab(N, 640), []
        for i, n in enumerate(N):
            if n in got:
                im = got[n].copy()
                if boxes and i in boxes:
                    x0, y0, x1, y1 = (round(v / 3) for v in boxes[i])
                    cv2.rectangle(im, (max(1, x0), max(1, y0)), (min(im.shape[1] - 2, x1), min(im.shape[0] - 2, y1)), (40, 40, 255), 2)
                P.append((im, f"{F[i][0]} / {int(F[i][1])}"))
        return str(card(file, [p for p, _ in P], across=across, letters=[t for _, t in P])) if P else ""


def pushing(rows, allowed, usual):
    """The fewest shots that have to change until the whole film is allowed again. rows: {shot: (pictures, amount)}; allowed, usual: amount for each picture, for the film and for a shot that was repaired."""
    total, now = sum(n for n, _ in rows.values()), sum(a for _, a in rows.values())
    share, out = now / max(1, total), []
    if len(rows) < FEW:
        return out, share
    for s, (n, a) in sorted(rows.items(), key=lambda q: q[1][0] * usual - q[1][1]):
        if now <= allowed * total or a <= n * usual:
            break
        out.append(s)
        now -= a - n * usual
    return out, share


def _one_of(named):
    return f"this shot and {len(named) - 1} other{'s' * (len(named) > 2)}" if len(named) > 1 else "the length of this shot alone is enough to"


def runs(text, what):
    """[(first, how many)] of the longest stretches of these letters, longest first"""
    return sorted(((m.start(), len(m[0])) for m in re.finditer(f"[{re.escape(what)}]+", text)), key=lambda q: -q[1])


def result(weight, say, picture="", back=None, **numbers):
    return {"weight": weight, "say": say, "picture": picture, "numbers": numbers, **({"back": back} if back else {})}


def among(P, X):
    return {p.key: X[p.key] for p in P if p.key in X}


# -------------------------------------------------------------------- the style of the film
def style(M, what):
    """What real work in the style of this film does with its time: {"name", "least", "middle", "most", "weight"}, or None: no style, or it has not measured this. Then the film is asked like one that moves fully. The profile says how hard it is
    meant: "refuse" is a fault, "look" a question, "aim" is for whoever draws and asked by nobody."""
    f = M.style_file("profile.json")
    J = read(f) if f else None
    m = next((m for m in J.get("measures", ()) if m.get("id") == what), {}) if isinstance(J, dict) else {}
    if m.get("mid") is None or m.get("rule") not in ("refuse", "look"):
        return None
    a, b = m.get("limit") or (m.get("low"), m.get("high"))
    e = m.get("error") or 0
    return {"name": J.get("name", f.parent.name), "least": None if a is None else a - e, "middle": m["mid"], "most": None if b is None else b + e, "weight": 2 if m["rule"] == "refuse" else 1}


def not_at_24(M, P, T):
    """The ruler of the styles counts pictures, and they mean twenty-fourths of a second."""
    return None if 23 <= M.fps <= 25.5 else {p.key: {"open": f"the numbers of the style {T['name']} mean 24 pictures a second, and this film has {M.fps:g}"} for p in P}


# -------------------------------------------------------------------- too little
def stands(M, P):
    """Nothing moves: for too long at once, or too often in the film as a whole."""
    T, talk = style(M, "film.nothing"), heat.of("talk")
    T = T if T and T["most"] is not None else None
    if T and (wrong := not_at_24(M, P, T)):
        return wrong
    F, out = Film(M), {}
    warm, still = {s: F.heat(s) for s in F.S}, {s: q["still"] for s, q in F.S.items()}
    if T:                                                      # its share was measured in ordinary talk: a scene that is warmer or colder than that gets less or more, and so does its longest stop
        warm = {s: {"film": min(1., (w or talk)["film"] / talk["film"] * T["most"]), "stop": (w or talk)["stop"] / talk["stop"] * heat.stop(T["most"])} for s, w in warm.items()}
        still = {s: q["nothing"] * F.S[s]["n"] for s, q in measured(M, "share").items() if s in F.S}
    allowed = STILL[0] / 100 if not M.made and not T else sum(warm[s]["film"] * q["n"] for s, q in F.S.items()) / max(1, sum(q["n"] for q in F.S.values()))
    named, share = pushing({s: (q["n"], still[s]) for s, q in F.S.items()}, allowed, min(T["middle"] if T else STILL[1] / 100, allowed))
    want = {p.key for p in P}
    for s, q in F.S.items():
        if s not in want or not (R := runs(q["line"], ".")):
            continue
        (a, n), most = R[0], warm[s]["stop"] if warm[s] else HOLD[1]
        a, long = max(0, a - 3), (n + 3) / F.fps               # "nothing moves" is said from the fourth equal picture on
        part, warmer = 100 * still[s] / q["n"], warm[s]["film"] / .15 if warm[s] else 1.
        dead = not T and q["n"] >= 3 * F.fps and (2 if part > STILL_SHOT[1] * warmer else 1 if part > STILL_SHOT[0] * warmer else 0)      # no style has measured this for a single shot
        w = 2 if long > most or dead == 2 else 1 if dead or long > HOLD[0] and not T and (not warm[s] or warm[s] is talk) or s in named and n >= 8 else 0
        if not w:
            continue
        film = f" The whole film stands still for {100 * share:.0f} % of its time, at most {100 * allowed:.0f} is usual{' in the style ' + T['name'] if T else ''}; {_one_of(named)} push it there ({part:.0f} % of this one)." if s in named else f" In all it stands still for {part:.0f} % of its time; only one professional shot in {50 if dead == 2 else 20} does." if dead else ""
        goes = any(m["first"] < a + n and m["first"] + m["len"] * F.fps > a and m["kind"] != "shake" for m in q["moves"])
        say = f"Nothing {'but the camera ' if goes else ''}moves for {long:.1f} s, from picture {a} of the shot on ({F.at(s, a)}).{film} Something with a cause has to happen: a look, a breath, an answer of the body, wind or light. Or the shot ends earlier"
        w = 1 if goes else T["weight"] if T else max(w, 2 if s in named and part > STILL_SHOT[0] * warmer else w)
        out[s] = result(w, say, F.look("stands", s, [(s, a), (s, a + n // 2), (s, a + n + 2)]), seconds=round(long, 2), first=a, still_pct=round(part, 1), film_pct=round(100 * share, 1))
    return out


def drawings(M, P):
    """Something moves, but on too few drawings: the look of a cut-out."""
    if T := style(M, "film.drawings"):
        return not_at_24(M, P, T) or as_many_as(M, P, T)
    F, out, want = Film(M), {}, {p.key for p in P}
    warm = {s: min(1., F.heat(s)["drawings"] / 16.4) if M.made else 1. for s in F.S}
    lives = {s: q["n"] - q["still"] for s, q in F.S.items()}
    allowed = FILM_NEW[0] * sum(warm[s] * n for s, n in lives.items()) / max(1, sum(lives.values()))
    named, share = pushing({s: (n, -min(F.S[s]["new_drawn"], n) * F.fps) for s, n in lives.items()}, -allowed, -FILM_NEW[1])      # a lack is a negative amount
    for s, q in F.S.items():
        n = lives[s]
        if s not in want or n < F.fps:
            continue
        new = min(q["new_drawn"], n) / n * F.fps
        w = 2 if new < NEW[1] * warm[s] or s in named and new < NEW[0] * warm[s] else 1 if new < NEW[0] * warm[s] or s in named else 0
        if w:
            film = f" In the whole film it is {-share:.1f}, and {allowed:.1f} is the least; {_one_of(named)} hold it down." if s in named else ""
            a = max(0, max(range(max(1, q["n"] - 24)), key=lambda f: sum(c not in ".-" for c in q["line"][f:f + 24])))
            out[s] = result(w, f"While something moves there are only {new:.1f} new drawings a second; 17 to 24 are usual, {'none of 444 professional shots has fewer than 9' if new < NEW[1] else 'one professional shot in fifty has fewer than 12'}.{film} More drawings between the poses, and somebody else who answers", F.look("drawings", s, [(s, a + k) for k in range(0, 24, 4)], across=3),
                            new_drawings_s=round(new, 1), film=round(-share, 1))
    return out


def as_many_as(M, P, T):
    """The same for a film whose style has counted its drawings: does the film as a whole have as many as works of that style? Too many are as wrong as too few: a film that holds its poses and then moves like a cartoon of the forties looks wrong
    in every shot, although every drawing is right. One shot alone is not asked, they differ too much."""
    F, X, out, talk = Film(M), measured(M, "share"), {}, heat.of("talk")["drawings"]
    N, D = {s: q["n"] for s, q in F.S.items()}, {s: X[s]["drawings"] for s in F.S}
    k = sum((F.heat(s)["drawings"] / talk if M.made else 1.) * n for s, n in N.items()) / max(1, sum(N.values())) / F.fps      # drawings a second in talk -> for each picture of this film, as warm as its scenes are
    now = sum(D.values()) / max(1, sum(N.values()))
    side, edge = next(((g, e * k) for g, e in ((-1, T["least"]), (1, T["most"])) if e is not None and g * now > g * e * k), (0, 0))
    if not side:
        return {}
    named = pushing({s: (N[s], side * D[s]) for s in N}, side * edge, side * T["middle"] * k)[0] or [s for s in N if side * D[s] > side * edge * N[s]]      # a film of a few shots: every one that lies outside
    between = " to ".join(f"{e * k * F.fps:.1f}" for e in (T["least"], T["most"]) if e is not None)
    for s in {p.key for p in P} & set(named):
        a = max(0, max(range(max(1, F.S[s]["n"] - 24)), key=lambda f: sum(c not in ".-" for c in F.S[s]["line"][f:f + 24])))
        out[s] = result(T["weight"], f"The film has {now * F.fps:.1f} new drawings of a body a second, works of the style {T['name']} {between}; {_one_of(named)} {'hold it down' if side < 0 else 'push it up'} ({D[s] / N[s] * F.fps:.1f} here). "
                        + ("More drawings between the poses, and somebody else who answers" if side < 0 else "It moves like another style: fewer drawings between the poses, longer rests, and meanwhile only a face, hair or the camera"),
                        F.look("drawings", s, [(s, a + i) for i in range(0, 24, 4)], across=3), new_drawings_s=round(D[s] / N[s] * F.fps, 1), film=round(now * F.fps, 1))
    return out


# -------------------------------------------------------------------- too much
def toomuch(M, P):
    """Three things move all the time, nobody rests, the camera never stops."""
    F, out, want = Film(M), {}, {p.key for p in P}
    three = {s: sum(c.isdigit() and int(c) >= 3 for c in q["line"]) for s, q in F.S.items()}
    named, share = pushing({s: (q["n"], three[s]) for s, q in F.S.items()}, THREE[1] / 100, THREE[2] / 100)
    for s, q in F.S.items():
        if s not in want:
            continue
        said, sec, at = [], q["n"] / F.fps, 0
        much = 100 * three[s] / q["n"]
        if sec >= 3 and (much >= THREE[0] or s in named):
            said.append((2 if s in named and much >= THREE[0] else 1, f"three or more things move for {much:.0f} % of the shot, nobody knows where to look" + (f"; {_one_of(named)} push the film to {100 * share:.0f} % (at most {THREE[1]:.0f})" if s in named else "")))
        busy = re.sub(r"[.\-]{8,}", lambda m: " " * len(m[0]), q["line"])
        a, n = max(((m.start(), len(m[0])) for m in re.finditer(r"[^ ]+", busy)), key=lambda r: r[1], default=(0, 0))
        if n / F.fps > RESTLESS[0]:
            said.append((2 if n / F.fps > RESTLESS[1] else 1, f"for {n / F.fps:.1f} s (from picture {a} on) there is no rest, not even a third of a second"))
            at = a
        real = [m for m in q["moves"] if m["kind"] != "shake"]
        if real and (m := max(real, key=lambda m: m["len"]))["len"] > CAMERA[0]:
            said.append((2 if m["len"] > CAMERA[1] else 1, f"one move of the camera takes {m['len']:.1f} s (from picture {m['first']} on)"))
        if (k := sum(m["len"] for m in q["moves"] if m["kind"] == "shake")) > SHAKE[0]:
            said.append((2 if k > SHAKE[1] else 1, f"the camera shakes for {k:.1f} s"))
        if sec >= 2 and (k := 100 * q["wide"] / q["n"]) > WHOLE[0]:
            said.append((2 if k > WHOLE[1] else 1, f"in {k:.0f} % of the pictures more than half of everything is drawn anew"))
        if said:
            out[s] = result(max(w for w, _ in said), "Too much: " + "; ".join(t for _, t in sorted(said, reverse=True)) + ". One thing acts, the others wait for their turn; after every movement a rest", F.look("toomuch", s, [(s, at + (q["n"] - 1 - at) * k // 5) for k in range(6)], across=3),
                            three_pct=round(much, 1), without_rest_s=round(n / F.fps, 1))
    return out


# -------------------------------------------------------------------- cuts
def samecut(M, P):
    """A cut to nearly the same picture: it reads as a jump."""
    F, C = Film(M), [c for c in measured(M, "stats")["cuts"] if c["how"] == "cut"]
    near = [c for c in C if c["what"].startswith("nearly") and min(float(c["before_s"]), float(c["after_s"])) > 1 / 3]
    borders = {a for a, _ in F.E.values()}
    near = [c for c in near if sudden(small(M), F.E[c["to"]][0], borders)]      # a flash or a movement that goes on over the border is no cut
    share, out, want = 100 * len(near) / max(1, len(C)), {}, {p.key for p in P}
    many = len(near) > max(1, NEAR[1] / 100 * len(C))
    for c in near:
        k = f"{c['from']}-{c['to']}"
        if k in want:
            same, size, shift = float(c["same"]), float(c["size"]), float(c["shift"])
            how = [f"{'larger' if size > 1 else 'smaller'} by {100 * abs(size - 1):.0f} %"] * (abs(size - 1) > .04) + [f"moved by {100 * shift:.0f} % of the width"] * (shift > .04)
            end = F.E[c["from"]][1] - F.E[c["from"]][0] - 1
            out[k] = result(2 if many and same >= NEAR[0] else 1, f"The cut at {F.at(c['to'], 0)} leads to nearly the same picture" + (f", only {' and '.join(how)}" if how else ", at the same size and place") + ": it reads as a jump, not as a cut. "
                            f"Take it out and let the shot go on, or go to half or double the size, or to another side of the scene" + (f". {len(near)} of {len(C)} cuts are like this, professional films have at most 3 in 100" if many else ""),
                            F.look("samecut", k, [(c["from"], end), (c["to"], 0)]), same_pct=round(100 * same), size=size, shift_pct=round(100 * shift), film_pct=round(share, 1))
    return out


# -------------------------------------------------------------------- faults of single pictures and of light
def by_shot(M, first, last):
    """[(shot, first picture, last picture)] of the shots that this stretch of the film touches"""
    return [(s, max(first, a) - a, min(last, b - 1) - a) for s, a, b in edges(M) if first < b and last >= a]


def gather(M, P, found, tail=""):
    """found: [(shot, weight, first, last, words, box or None)] -> one result for each shot, worst first, at most four sentences"""
    F, out, want, by = Film(M), {}, {p.key for p in P}, {}
    for q in found:
        by.setdefault(q[0], []).append(q)
    for s, Q in by.items():
        if s in want:
            Q.sort(key=lambda q: -q[1])
            T, see, boxes = [], [], {}
            for _, w, a, b, words, box in Q[:4]:
                T.append(f"Pictures {a} to {b} ({F.at(s, a)}): {words}" if b > a else f"Picture {a} ({F.at(s, a)}): {words}")
                for f in ((a, (a + b) // 2, b) if b - a > 1 else (a - 1, a, b + 1)):
                    if box:
                        boxes[len(see)] = box
                    see.append((s, f))
            out[s] = Q[0][1], ". ".join(T) + (f". And {len(Q) - 4} more" if len(Q) > 4 else "") + tail, see, boxes
    return F, out


def finish(gate, got):
    F, out = got
    return {s: result(w, say, F.look(gate, s, see, boxes, across=3)) for s, (w, say, see, boxes) in out.items()}


def lights(M, P):
    """Flashes that harm people with photosensitive epilepsy, light that pumps, lines and paper that tremble."""
    found = []
    for a, b, many, share, name in measured(M, "flash"):
        p = max(0, a - 2)                                      # at the same moment, or something that passes by? Clouds and speed lines turn each spot at its own time
        sure = max(filmcheck.flashes(list(small(M)[p:b + 1]), round(M.fps))) > 6
        found += [(s, 3 if sure else 1, x, y, f"{many} flashes ({name}) in one second over {100 * share:.0f} % of the picture; more than three can harm people with photosensitive epilepsy. Make the area smaller or the change slower", None) for s, x, y in by_shot(M, a, b)]
    for q in measured(M, "flicker"):
        a, b, v = int(q["first"]), int(q["last"]), float(q["strength"])
        if q["kind"] == "trembles" and v < FAINT[0] or q["kind"] == "all trembles" and v < FAINT[3]:
            continue
        words = {"strobing": (2, f"the light of the whole picture turns up and down {v:.0f} times in a second"), "all trembles": (1, "the whole picture trembles: grain, lines or paper"), "trembles": (1, "a small place trembles though nothing moves there")}.get(q["kind"])
        box = _box(M, q) if q["x"] else None
        found += [(s, *words[:1], x, y, words[1], box) for s, x, y in by_shot(M, a, b) if words]
    for q in measured(M, "strobe"):
        if q["n"] < FAINT[1] or q["most"] < FAINT[2]:
            continue
        words = f"light pumps {q['n']:.0f} times over {q['most']:.0f} % of the picture, where nothing moves" if q["name"] == "light" else f"the paper inside a shape that stands still is another one from drawing to drawing ({q['n']:.0f} times, {q['most']:.0f} % of the picture)"
        found += [(s, 1, x, y, words, q["box"]) for s, x, y in by_shot(M, q["first"], q["last"])]
    return finish("lights", gather(M, P, found))


def _box(M, q):
    k = 1920 / source(M).w
    x, y, w, h = (float(q[v]) * k for v in ("x", "y", "width", "height"))
    return [x, y, x + w, y + h]


def _who(M, s, f, box):
    """Whose body lies there, and how much of it? Only a film of this skill knows."""
    x0, y0, x1, y1 = box
    for who, q in M.people(s, f).items() if M.made else ():
        a, b, c, d = max(0, q["box"][0]), max(0, q["box"][1]), min(1920, q["box"][2]), min(1080, q["box"][3])
        lap = max(0, min(x1, c) - max(x0, a)) * max(0, min(y1, d) - max(y0, b))
        if lap > .5 * (x1 - x0) * (y1 - y0):
            return who, lap / max(1., (c - a) * (d - b))
    return None, 0.


def _tall(M):
    src = source(M)
    return 1920 * src.h / src.w


def _flat(F, s, f, box):
    """Is there no line in the place where the thing should lie now?"""
    import cv2
    known, k = F.M.__dict__.setdefault("_lines", read(F.M.out / "measured" / "lines.json") or {}), sha(kept(F.M).measure()["files"][s], f, box)
    if k not in known:
        n = F.E[s][0] + f
        got = source(F.M).grab([n], 640)
        x0, y0, x1, y1 = (max(0, round(v / 3)) for v in box)
        known[k] = float((np.abs(cv2.Laplacian(cv2.cvtColor(got[n][y0:y1, x0:x1], cv2.COLOR_BGR2GRAY), cv2.CV_32F)) > 24).mean()) if n in got and y1 > y0 and x1 > x0 else 1.
        write(F.M.out / "measured" / "lines.json", known)
    return known[k] < LINES


def unbent(M, want):
    """[(shot, weight, first, last, words, box)]: one unchanged drawing that is pushed across the picture, or a large piece that goes along without bending. gates/cutout.py asks an eye what it is."""
    F, found = Film(M), []
    for kind in "slides", "stiff":
        for q in measured(M, kind):
            for s, a, b in by_shot(M, int(q["first"]), int(q["last"]))[:1]:
                if s in want:
                    box = _box(M, q)
                    if (box[2] - box[0]) * (box[3] - box[1]) > MOST * 1920 * _tall(M) or kind == "slides" and _flat(F, s, b, box):
                        continue                               # the camera, or an even wall that something has uncovered
                    who, part = _who(M, s, b, box)
                    if who and part < .12:                     # the hem of a coat, a strip of a sleeve: no body goes there
                        continue
                    what = f"{who}, or a part of {who}," if who else "something"
                    way = f"travels {float(np.hypot(float(q['right']), float(q['down']))):.0f} points as one unchanged drawing" if kind == "slides" else f"({float(q['percent_of_picture']):.0f} % of the picture) goes {q['path']} points {q['direction']} without bending"
                    found.append((s, 2 if part > .25 else 1, a, b, f"{what} {way}", box))
    return found


def slide(M, P):
    """What goes along without bending. In a film of which there is only the file nobody knows whether it is a person or a door."""
    return finish("slide", gather(M, P, unbent(M, {p.key for p in P}), ". A car may do that; a person, an animal or a hand steps, bends and swings, so every drawing is another one"))


def pops(M, P):
    """Something is there for a moment only, or suddenly there and stays, while everything around it keeps still. What passes by also comes and goes: then the surroundings change, and it is not named."""
    F, found = Film(M), []
    src, want, known, now = source(M), {p.key for p in P}, read(M.out / "measured" / "around.json") or {}, {}
    files = kept(M).measure()["files"]
    w, k = 480, 480 / src.w
    Q = [(q, int(q["frame"]), int(q["frame"]) + int(q["lasts_frames"]), 1) for q in measured(M, "pops") if q["what"] in ("comes and goes",) or q["what"].startswith("jumps")] \
        + [(q, int(q["frame"]), int(q["frame"]), 0) for q in measured(M, "steps") if q["what"] in ("is gone", "is suddenly there")]
    Q = [(q, s, x, f, after, pop) for q, f, after, pop in Q for s, x, _ in by_shot(M, f, f)[:1] if s in want and x > 0 and after < F.E[s][1]]
    name = lambda q, s, x, f, after: sha(files[s], x, after - f, [q[v] for v in ("x", "y", "width", "height")])
    got = src.grab([n for q, s, x, f, after, _ in Q for n in (f - 1, after) if name(q, s, x, f, after) not in known], w)
    for q, s, x, f, after, pop in Q:
        k_ = name(q, s, x, f, after)
        if k_ not in known and f - 1 in got and after in got:
            d = np.abs(got[f - 1].astype(np.int16) - got[after]).max(2) > 24
            x0, y0, bw, bh = (round(float(q[v]) * k) for v in ("x", "y", "width", "height"))
            m = max(12, bw // 2, bh // 2)
            box = np.zeros(d.shape, bool)
            box[max(0, y0 - 3):y0 + bh + 3, max(0, x0 - 3):x0 + bw + 3] = True
            ring = np.zeros(d.shape, bool)
            ring[max(0, y0 - m):y0 + bh + m, max(0, x0 - m):x0 + bw + m] = True
            known[k_] = float(d[ring & ~box].mean()) if box.mean() < .5 else 1.
        if k_ in known:
            now[k_] = known[k_]
            if known[k_] < AROUND:
                n = after - f
                found.append((s, 1, x, x + max(0, n - 1), f"something is there for {n} picture{'s' * (n > 1)} only" if pop else f"something {q['what']} from one picture to the next, with nothing between", _box(M, q)))
    write(M.out / "measured" / "around.json", {**known, **now} if len(P) < len(F.E) else now)
    return finish("glimpse", gather(M, P, found))


def stray(M, P):
    """A picture that belongs to another shot, a black one, a shot of a few pictures, the same shot twice, a picture printed twice while everything moves."""
    J, T, E, found = measured(M, "frames"), small(M), edges(M), []
    far = lambda i, j: float(np.abs(T[i].astype(np.int16) - T[j]).max(2).mean())
    ends = {s: (a, (a + b) // 2, b - 1) for s, a, b in E if b - a > 4}
    owner = lambda f, own: next((s for s, X in ends.items() if s != own for g in X if far(f, g) < 4), None)
    for i, (s, a, b) in enumerate(E):
        n = b - a
        if n <= 3:
            found.append((s, 2, 0, n - 1, f"a shot of {n} picture{'s' * (n > 1)}: something was left over from another shot, or a cut lies in the wrong place", None))
            continue
        for x, k in runs(J["dark"][a:b], "1"):
            if k <= 12 and k < n and not (i == 0 and x == 0 or i == len(E) - 1 and x + k == n):
                inside = 0 < x and x + k < n                   # at the end of a shot it is a fade or a blow that goes to black
                near = [T[q].mean() for q in (a + x - 1, a + x + k) if a <= q < b]
                if min(near) > 20 if inside else max(near) > 60:
                    found.append((s, 2 if inside else 1, x, x + k - 1, f"{k} black picture{'s' * (k > 1)} {'in the middle' if inside else 'at the beginning' if not x else 'at the end'} of the shot", None))
        f, odd = a + 1, []
        while f < b - 1:                                       # goes away and comes back within three pictures
            jump = far(f - 1, f)
            k = next((k for k in (1, 2, 3) if f + k < b and jump > 12 and far(f - 1, f + k) < .3 * jump), 0) if jump > 12 and J["dark"][f] == "0" else 0
            if k and min(far(f, g) for g in (a, (a + b) // 2, b - 1)) > .5 * jump:      # it is the odd one, not the picture between two flashes
                odd.append((f, k))
            f += max(1, k)
        light = lambda f: float(T[f].mean())
        odd = [(f, k) for f, k in odd if abs(light(f) - light(f - 1)) < 30 or owner(f, s)]      # much lighter or darker than its neighbours: a blow or lightning is meant so. GUESS
        for f, k in odd[:1] if len(odd) > 2 else odd:          # again and again: a lamp, a shake
            other = owner(f, s) if len(odd) <= 2 else None
            found.append((s, 2 if other else 1, f - a, f - a + k - 1, f"{'a picture of shot ' + other + ' stands' if other else 'something else stands'} between two equal ones" + (f", and {len(odd) - 1} times more" if len(odd) > 2 else "") + ("" if other else ": a flash that is meant, or a picture of something else?"), None))
        if M.made:                                             # here the table knows where the cut must lie
            for edge, near, step in ((a, a - 1, 1), (b - 1, b, -1)):
                if 0 <= near < J["n"]:
                    for k in (1, 2):
                        inside = far(edge + step * (k - 1), edge + step * k)
                        if inside > 12 and far(edge + step * (k - 1), near) < .25 * inside:
                            x = sorted((edge - a, edge + step * (k - 1) - a))
                            found.append((s, 2, *x, f"{'the first' if step > 0 else 'the last'} {k} picture{'s' * (k > 1)} still belong{'s' * (k == 1)} to the shot {'before' if step > 0 else 'after'}", None))
                            break
        if i and E[i - 1][2] - E[i - 1][1] == n and n > 8 and J["dark"][a:b].count("1") < n // 2:
            p = E[i - 1][1]
            if max(far(p + n * k // 8, a + n * k // 8) for k in range(8)) < 1.5:
                found.append((s, 2, 0, n - 1, f"this is shot {E[i - 1][0]} once more, picture by picture", None))
        twice = [m.start() + 12 for m in re.finditer(r"(?=1{12}01{12})", J["new"][a:b])]
        if twice:                                              # GUESS: everything goes on every picture, and one picture stands
            found.append((s, 1, twice[0], twice[0], f"one picture is there twice while everything around it moves on every picture{f', and {len(twice) - 1} times more' if len(twice) > 1 else ''}: the movement stutters", None))
    return finish("stray", gather(M, P, found))


# -------------------------------------------------------------------- the film as a whole
def ranges(M, P):
    """Which numbers of the whole film lie outside those of professional films, and which shots push them there."""
    F, G = Film(M), measured(M, "stats")
    V, S, C, told = G["values"], F.S, [c for c in G["cuts"] if c["how"] == "cut"], []
    if len(S) < 12:                                            # percent of a handful of shots say nothing
        return {"film": result(0, "", shots=len(S))}
    names = lambda Q, n=8: ", ".join(Q[:n]) + (f" and {len(Q) - n} more" if len(Q) > n else "")
    longest = [s for s, _ in sorted(S.items(), key=lambda q: -q[1]["n"])]
    camera = lambda k: [s for s, q in S.items() if any(m["kind"] == k for m in q["moves"])]
    who = {"cut_back_pct": lambda: [f"{c['from']}-{c['to']} (back to {c['goes back to']})" for c in C if c["goes back to"]], "cut_same_painting_pct": lambda: [f"{c['from']}-{c['to']}" for c in C if not c["what"].startswith("another")],
           "in_shots_pct": lambda: camera("in"), "out_shots_pct": lambda: camera("out"), "pan_shots_pct": lambda: camera("pan"), "camera_time_pct": lambda: [s for s, q in sorted(S.items(), key=lambda q: -q[1]["cam_n"]) if q["cam_n"]],
           "rest_time_pct": lambda: [s for s, q in sorted(S.items(), key=lambda q: -sum(q[1]["rests"])) if q["rests"]], "small_pct": lambda: [s for s, q in sorted(S.items(), key=lambda q: -q[1]["small"]) if q["small"] > 24]}
    for k in ("longest_shot_s", "shot_mean_s", "shot_middle_s", "time_in_shots_over_6s_pct"):
        who[k] = lambda: longest
    for k, (what, unit) in filmstats.WORDS.items():
        if k not in filmstats.RANGES or V.get(k) is None or k in ("cut_nearly_same_pct", "still_pct", "new_drawings_s", "three_pct"):      # these have gates of their own
            continue
        a, _, _, d = filmstats.RANGES[k]
        if not a <= V[k] <= d:
            high = V[k] > d
            told.append((V[k] / d if high else a / max(V[k], .01), f"{what}: {V[k]:.3g} {unit}, professional films {a:g} to {d:g}" + (f". Look at {names(who[k]())}" if high and k in who and who[k]() else "")))
    told.sort(reverse=True)
    return {"film": {"shots": [], **result(1, "The film as a whole lies outside what professional films do. " + ". ".join(t for _, t in told) + ". There may be a reason; somebody has to know it", outside=len(told))}} if told else {}
