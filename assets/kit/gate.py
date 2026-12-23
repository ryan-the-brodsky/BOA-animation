"""The gate. Run it before you call a shot finished.

    python gate.py sprout            one shot
    python gate.py demo.py           all shots of one file
    python gate.py all               every shot of the film        [hands=2] processes

FAULT stops the shot (exit code 1). LOOK is a place to look at.
  drawing     a frame that does not draw, corners that are not painted, a drawing that comes out differently the second time (random numbers)
  held        frames that the shot promises to hold (hold=[(first, last)]) but that are not one and the same picture
  shimmer     lines that wobble on the spot: a seed made from the frame number. Say alive="snow" in @shot(…) if something really moves all the time.
              Not checked: people while they have a foot in the air, and all frames in which the camera moves
  jump        a large part of the picture changes in one frame. Name the frame in hits=[…] if it is meant
  arm         a hand in the picture whose elbow is outside it, or whose arm is covered; a hand without an arm; two arms on one shoulder; a shoulder
              without an arm; a hand that cannot reach its goal; a wrist or an elbow that is bent out of shape; an elbow that flips from one side to the other;
              in side view, a far arm in front of the body
  elbows      an arm that nobody could hold like that (FAULT) or only with an effort (LOOK), and a wrist bent by more than 70 degrees: elbows.py. The last line
              of each shot says how many arms were read. What is covered by something else is left out
  stiff       somebody who travels as one stiff piece, without bending and without a step: marks.py. Say carried="the lift" in @shot(…) if something carries them
  foot        a foot that slides while it is on the ground, or that stands above or below it. The camera is taken out: pan with camera(…), not by moving people
  leg         a knee that bends backwards, a leg that changes its length"""
import math
import multiprocessing
import sys
import time
import cv2
import numpy as np
import elbows
import film
import legs
import marks
import pen
import style

SMALL = 480


def _patches(surface, row):
    """Remember what the arm looks like just after it is painted, at points along it, so that we can tell later whether something was painted over it."""
    a = surface.makeImageSnapshot().toarray(colorType=film.sk.ColorType.kRGBA_8888_ColorType)[:, :, :3].astype("i2")
    S, E, W, H = (np.array(row[k]) for k in "SEWH")
    row["points"] = [tuple(p) for p in (*(S + (E - S) * t for t in (.3, .5, .7, .9)), *(E + (W - E) * t for t in (.1, .35, .6, .85)), H)]
    row["was"] = [_patch(a, p) for p in row["points"]]


def _patch(a, p):
    x, y = int(round(p[0])), int(round(p[1]))
    if not (1 <= x < a.shape[1] - 1 and 1 <= y < a.shape[0] - 1):
        return None
    return a[y - 1:y + 2, x - 1:x + 2].mean((0, 1))


def _shown(r, a):
    """For the points along an arm: are they still to be seen in the finished picture a?"""
    out = []
    for p, was in zip(r["points"], r["was"]):
        now = _patch(a, p)
        out.append(was is not None and now is not None and float(np.abs(now - was).max()) < 60)
    return out


def elbow_readings(s, f, rows, picture):
    """What elbows.py says about the arms of one frame, as far as they are to be seen."""
    a, out = picture.astype("i2"), []
    for who, side, r in elbows.named([r for r in rows if r["kind"] == "arm"]):
        shown = _shown(r, a)
        elbow, hand = sum(shown[2:6]) > 1, shown[7] and shown[8]
        if elbow or hand:
            out.append(dict(shot=s.name, frame=f, owner=who, side=side, S=r["S"], E=r["E"], W=r["W"], seen=True, v=elbows.look(r, elbow, hand)))
    return out


def arm_faults(rows, picture):
    """What is wrong with the arms of one frame. picture is the finished drawing, small, without paper grain."""
    W, H = style.FIELD
    a, out, seen, bends, trunks = picture.astype("i2"), [], {}, {}, set()
    for r in rows:
        if r["kind"] == "trunk":
            trunks.add(r["id"])
            continue
        if r["kind"] == "arm" and r["side"] == "far" and r["id"] in trunks:
            out.append(f"{r['owner']}, far arm: it lies in front of the body")
        if r["kind"] == "loose":
            if 0 < r["H"][0] < W and 0 < r["H"][1] < H:
                out.append("a hand is drawn without an arm")
            continue
        if r["kind"] == "body":
            seen.setdefault(r["id"], [r["owner"], {}])[1].update({s: 0 for s in r["waits"]})
            continue
        n = seen.setdefault(r["id"], [r["owner"], {}])[1]
        n[r["side"]] = n.get(r["side"], 0) + 1
        who = f"{r['owner']}, {r['side'] + ' arm' if len(r['side']) > 1 else 'arm on the viewer' + chr(39) + 's ' + ('right' if r['side'] == 'R' else 'left')} ({r['hand']})"
        inside = lambda p, m=0.: -m <= p[0] <= W + m and -m <= p[1] <= H + m
        shown = _shown(r, a)
        if not inside(r["H"], -10) or not shown[-1]:
            continue                                          # the hand is not to be seen, so nobody asks whose it is
        (sx, sy), (ex, ey), (wx, wy) = r["S"], r["E"], r["W"]
        bends[who.split(" (")[0]] = ((wx - sx) * (ey - sy) - (wy - sy) * (ex - sx)) / (math.hypot(wx - sx, wy - sy) + 1) / r["r"]      # how far the elbow stands to one side
        if r["note"]:
            out.append(f"{who}: {r['note']}")
        if not inside(r["E"], r["r"] * .6):
            out.append(f"{who}: the hand is in the picture, its elbow is not")
        elif sum(shown[:8]) < 3 and r["side"] != "far":          # in side view the body may hide the far arm
            out.append(f"{who}: the hand is to be seen, but hardly anything of its arm")
    for who, n in seen.values():
        for s, k in n.items():
            if k != 1:
                out.append(f"{who}: " + (f"{k} arms on the shoulder on the viewer's {s}" if k else f"no arm on the shoulder on the viewer's {s}; call p.arms(c)"))
    return out, bends


def _draw(job):
    name, f = job
    s = film.find(name)
    try:
        a, holes, rows = film.frame(s, f, SMALL, paper=False, watch=_patches)
        where = pen.CAMERA[1:]
        same = f not in (0, s.n // 2) or bool((film.frame(s, f, SMALL, paper=False)[0] == a).all())
        feet = [r for r in rows if r["kind"] == "leg"]
        return name, f, a, holes, *arm_faults([r for r in rows if r["kind"] != "leg"], a), same, None, feet, leg_faults(feet), where, elbow_readings(s, f, rows, a), [marks.of(r, f, r["id"] in marks.steps(feet)) for r in rows if r["kind"] == "body"]
    except Exception as e:
        t = e.__traceback__
        while t.tb_next and "skia" not in t.tb_next.tb_frame.f_code.co_filename:
            t = t.tb_next
        return name, f, None, 0, [], {}, True, f"{type(e).__name__}: {e}  ({t.tb_frame.f_code.co_filename.rsplit('/', 1)[-1]}, line {t.tb_lineno})", [], [], [], [], []


def leg_faults(rows):
    """What is wrong with the legs of one frame. Rows are in the coordinates of the world."""
    out = []
    for r in rows:
        who, u = f"{r['owner']}, {r['own']} leg", r["unit"]
        foot = f"{r['owner']}, {r['own']} foot"
        H, K, A = (np.array(r[j]) for j in "HKA")
        a, b = math.hypot(*(K - H)) / u / legs.THIGH, math.hypot(*(A - K)) / u / legs.SHIN
        if max(a, b) > 1.02 or r["way"] and min(a, b) < .98:
            out.append(("leg", f"{who}: it changes its length"))
        if r["way"] and np.cross(np.append(K - H, 0), np.append(A - K, 0))[2] * r["way"] < -.02 * math.hypot(*(K - H)) * math.hypot(*(A - K)):
            out.append(("leg", f"{who}: the knee bends backwards"))
        low = {"heel": [r["heel"][1]], "ball": [r["ball"][1]], "flat": [r["heel"][1], r["ball"][1]], None: []}[r["on"]]
        if any(y < r["ground"] - 1.5 for y in low):
            out.append(("foot", f"{foot}: it should stand on the ground, but it is above it" + ("" if r["reach"] else ". The leg is too short: bring the person down, or use stand()")))
        if max(low or [r["heel"][1], r["toe"][1]]) > r["ground"] + 1.5:
            out.append(("foot", f"{foot}: it goes below the ground"))
    return out


def slides(ok, got, allowed=1.):
    """Feet that move while they are on the ground: compared with the place where they came down."""
    out, down = {}, {}
    for f in ok:
        now, nth = {}, {}
        for r in got[f][8]:
            n = nth.setdefault(r["owner"], [])                # several people with one name: the first one drawn, the second …
            if r["id"] not in n:
                n.append(r["id"])
            if r["on"]:
                s = r["way"] * r["unit"]
                x, y = {"heel": (r["heel"][0] - legs.HEEL * s, r["heel"][1]), "ball": (r["ball"][0] - legs.BALL * s, r["ball"][1])}.get(r["on"], (r["A"][0], r["heel"][1]))
                key = r["owner"], r["own"], n.index(r["id"])
                x0, y0 = now[key] = down.get(key, (x, y)) if f - 1 in got else (x, y)
                if math.hypot(x - x0, y - y0) > allowed:
                    out.setdefault(key, []).append((f, math.hypot(x - x0, y - y0)))
        down = now
    return out


def _runs(frames):
    """[3, 4, 5, 9] as '3-5, 9'."""
    out = []
    for f in sorted(frames):
        if out and f == out[-1][1] + 1:
            out[-1][1] = f
        else:
            out.append([f, f])
    return ", ".join(f"{a}-{b}" if b > a else str(a) for a, b in out)


def _walkers(rows, shape):
    """Where somebody has a foot in the air: there things may move all the time, even on the spot when the camera goes along."""
    out = np.zeros((shape[0] // 15, shape[1] // 16), bool)
    for x, y, u in (r["at"] for r in rows if not r["on"]):
        out[max(0, int((y - 850 * u) // 15)):max(0, int((y + 700 * u) // 15 + 1)), max(0, int((x - 420 * u) // 16)):max(0, int((x + 420 * u) // 16 + 1))] = True
    return out


def shimmer(g, busy=None, camera=None):
    """Frames where parts of the picture change all the time and get nowhere. g: the frames in grey, as numbers. busy: for each frame, the parts to leave out. camera: for each frame, where the cameras are."""
    bad = {}
    for step in (1, 2):                                       # wobble on every frame, and wobble on twos
        k, n = 6, len(g)
        tile = lambda x: x[:x.shape[0] // 15 * 15, :x.shape[1] // 16 * 16].reshape(x.shape[0] // 15, 15, -1, 16).mean((1, 3))
        d = {t: tile(np.abs(g[t + step] - g[t])) for t in range(0, n - step, step)}
        for t in range(0, n - k * step, step):
            if camera and all(camera[t + i * step] != camera[t + (i + 1) * step] for i in range(k)):
                continue                                      # while the camera moves, nothing is on the spot
            one = np.stack([d[t + i * step] for i in range(k)])
            still = tile(np.abs(g[t + k * step] - g[t]))
            boil = (one.min(0) > .25) & (one.max(0) < 14) & (still < 1.4 * one.mean(0))
            if busy is not None:
                boil &= ~np.any(busy[t:t + k * step + 1], 0)
            for y, x in np.argwhere(boil) if boil.sum() >= 8 else ():      # a line that travels is not a line that wobbles: has this part moved on?
                w = np.s_[max(0, y * 15 - 20):y * 15 + 35, max(0, x * 16 - 20):x * 16 + 36]
                a, b = g[t][w], g[t + k * step][w]
                if math.hypot(*cv2.phaseCorrelate(a, b, cv2.createHanningWindow(a.shape[::-1], cv2.CV_32F))[0]) > .45:
                    boil[y, x] = False
            if boil.sum() >= 8:
                bad[t] = int(boil.sum())
    return bad


def judge(s, got):
    """All faults of one shot, as (weight, kind, text), and at the end one line without a weight: how many arms were read. got: {frame: result of _draw}."""
    out = []
    errors = {}
    for f, r in sorted(got.items()):
        if r[7]:
            errors.setdefault(r[7], []).append(f)
    out += [("FAULT", "drawing", f"frames {_runs(v)} do not draw: {k}") for k, v in errors.items()]
    ok = [f for f in sorted(got) if not got[f][7]]
    v = [f for f in ok if got[f][3]]
    if v:
        out.append(("FAULT", "drawing", f"not painted everywhere in frames {_runs(v)}, up to {max(got[f][3] for f in v)} pixels at {SMALL} wide"))
    v = [f for f in ok if not got[f][6]]
    if v:
        out.append(("FAULT", "drawing", f"frames {_runs(v)} come out differently when they are drawn again: use pen.rnd(), not random()"))
    arms = {}
    for a, b in zip(ok, ok[1:]):
        for who, x in got[a][5].items():
            y = got[b][5].get(who, 0)
            if b == a + 1 and x * y < 0 and min(abs(x), abs(y)) > 1.3:
                out.append(("FAULT", "arm", f"frame {b}: {who}: the elbow flips to the other side. Let the hand travel in an arc (timing.arc), further from the shoulder"))
    for f in ok:
        for t in got[f][4]:
            arms.setdefault(t, []).append(f)
    out += [("FAULT", "arm", f"frames {_runs(v)}: {t}") for t, v in arms.items()]
    feet = {}
    for f in ok:
        for q in got[f][9]:
            feet.setdefault(q, []).append(f)
    out += [("FAULT", kind, f"frames {_runs(v)}: {t}") for (kind, t), v in feet.items()]
    out += [("FAULT", "foot", f"frames {_runs([q[0] for q in v])}: {who}, {own} foot: it slides while it is on the ground, up to {max(q[1] for q in v):.0f} units") for (who, own, _), v in slides(ok, got).items()]
    for (who, i), seen in marks.people([q for f in ok for q in got[f][12]]).items():
        out += [("LOOK" if s.carried else "FAULT", "stiff", marks.text(who + (f" {i + 1}" if i else ""), r) + (f" (carried: {s.carried})" if s.carried else "")) for r in marks.cards(seen)]
    for a, b in s.hold:
        v = [f for f in range(a + 1, b + 1) if f in ok and a in ok and not (got[f][2] == got[a][2]).all()]
        if v:
            out.append(("FAULT", "held", f"frames {a} to {b} should be one drawing, but {_runs(v)} differ from {a}"))
    if len(ok) == s.n:
        g = [got[f][2].astype("f4").mean(2) for f in ok]
        v = shimmer(g, np.array([_walkers(got[f][8], g[0].shape) for f in ok]), [got[f][10] for f in ok])
        if v:
            out.append(("LOOK" if s.alive else "FAULT", "shimmer", f"from frame {min(v)} on, lines wobble on the spot in {max(v.values())} places" + (f" (alive: {s.alive})" if s.alive else "")))
        d = [np.abs(got[b][2].astype("i2") - got[a][2]).max(2) for a, b in zip(ok, ok[1:])]
        d = [(q.mean(), (q > 14).mean()) for q in d]
        for i, (m, part) in enumerate(d):
            near = [q[0] for q in d[max(0, i - 8):i] + d[i + 1:i + 9] if q[0] > .02]
            if part > .10 and m > 4 * (np.median(near) if near else 0) + 1.5 and i + 1 not in s.hits:
                out.append(("FAULT", "jump", f"frame {i + 1}: {part:.0%} of the picture changes at once"))
    arms = [q for f in ok for q in got[f][11]]
    for q in elbows.rows(arms):
        frames = f"frames {q['first']}-{q['last']}, worst {q['frame']}" if q["n"] > 1 else f"frame {q['frame']}"
        out.append(("FAULT" if q["v"].word == "impossible" else "LOOK", "elbows", f"{frames}: {q['owner']}, {elbows.NAMES[q['side']]}: {q['v'].word}, {q['v'].why}"))
    n = [sum(q["v"].word == w for q in arms) for w in ("impossible", "strange")]
    out.append(("", "elbows", f"{len(arms)} arms read, " + (f"{n[0]} impossible, {n[1]} strange" if any(n) else "all natural") if arms else "no arms to read"))
    return out


def check(shots, hands=2):
    """Draw every frame of the shots and return {name: faults}."""
    jobs = [(s.name, f) for s in shots for f in range(s.n)]
    with multiprocessing.get_context("fork").Pool(hands) as pool:
        rows = pool.map(_draw, jobs, chunksize=max(1, min(24, len(jobs) // (hands * 2) or 1)))
    got = {}
    for r in rows:
        got.setdefault(r[0], {})[r[1]] = r
    return {s.name: judge(s, got[s.name]) for s in shots}


def main(what, hands=2):
    """Check, print the report, return the exit code."""
    t = time.time()
    film.load()
    shots = film.order() if what == "all" else [s for s in film.SHOTS.values() if s.file == what] if what.endswith(".py") else [film.find(what)]
    bad = 0
    for name, v in check(shots, hands).items():
        s = film.find(name)
        n = sum(q[0] == "FAULT" for q in v)
        bad += n
        print(f"{name}: {s.n} frames, " + (f"{n} fault{'s' if n > 1 else ''}" if n else "no faults"))
        for w, kind, text in v:
            print(f"   {w:5s} {kind:8s} {text}" if w else f"   {kind}: {text}")
    print(f"{'NOT READY' if bad else 'ready'}, {time.time() - t:.0f} s. The gate sees faults, not beauty: look at the pictures too.")
    return int(bad > 0)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    opt = dict(v.split("=") for v in sys.argv[2:] if "=" in v)
    raise SystemExit(main(sys.argv[1], int(opt.get("hands", 2))))
