#!/usr/bin/env python3
"""The heavy measurements of a printed film. The film is decoded one time for all of them; every shot is measured by itself and kept in FILM/out/line/measured/shots under the fingerprint of its own
packed pictures. So the next print costs only the shots that are new. No gate by itself; printed.py asks it.

    measured(M, "stats")     filmstats.py: life, camera and cuts of every shot          "frames"   where a drawing is new, what is black; small(M): every picture, 64 x 36
    measured(M, "pops")      also steps, slides, stiff, flicker of filmcheck.py         "strobe"   strobe.py: light that pumps, paper that jumps
    measured(M, "flash")     flashtest.py: every second with too many flashes
    measured(M, "share")     stylekit/bodyshare.py: how much of each shot a body, a face, the camera, nothing moves, and the drawings of a body. Only for a film whose style has numbers for it

    measured.py FILM         measures and says how long it took. Up to half of the processors work.
Two gates that need the same measurement at the same time: one measures, the other waits."""
if __name__ == "__main__":
    import sys
    from pathlib import Path
    sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
    import right_python; right_python.go()
import contextlib
import csv
import fcntl
import io
import json
import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

import filmcheck
import filmstats
import flashtest
import strobe
from material import Wrong, read, sha, write

SHOTWISE = "pops", "steps", "slides", "stiff", "flicker", "strobe"
HEAD = {"pops": "strength,frame,lasts_frames,shot,x,y,width,height,what,also_at", "steps": "strength,frame,shot,x,y,width,height,what,places,also_at", "slides": "first,last,shot,x,y,width,height,right,down,drawings,unchanged",
        "stiff": "first,last,shot,drawings,path,percent_of_picture,stiff,x,y,width,height,direction", "flicker": "kind,first,last,strength,x,y,width,height"}


def edges(M):
    """[(shot, first picture in the film, the one after the last)]"""
    return [(s["shot"], s["first"], s["first"] + s["n"]) for s in M.shots()]


# -------------------------------------------------------------------- one shot, in a process of its own
def pictures(movie, F, a, b, only=False):
    """Pictures a to b - 1, each in the four sizes the programs want, out of one decoding: (number, W x 360 colour, 480 wide colour, 480 x 270 grey, tiny colour)"""
    src, W, hw = filmcheck.Source(movie), F["W"], int(round(F["W"] / 4)) * 2
    w, h = src.size(480)
    wide = max(W, 480, hw)
    crop = "" if F["vf"] == "null" else F["vf"] + ","
    parts = [f"{crop}scale={W}:360:flags=area,format=bgr24,pad={wide}:360:0:0", f"scale={w}:{h}:flags=area,setsar=1,format=bgr24,pad={wide}:{h}:0:0", f"scale=480:270:flags=area,format=gray,format=bgr24,pad={wide}:270:0:0",
             f"{crop}scale={hw}:180:flags=area,format=bgr24,pad={wide}:180:0:0"]
    tall = 360 + h + 270 + 180
    graph = "[0:v:0]split=4" + "".join(f"[i{k}]" for k in range(4)) + ";" + ";".join(f"[i{k}]{p}[o{k}]" for k, p in enumerate(parts)) + ";" + "".join(f"[o{k}]" for k in range(4)) + "vstack=inputs=4,format=bgr24[o]"
    seek = ["-ss", f"{(a - .5) / float(src.fps) + src.late:.6f}"] if a else []
    p = subprocess.Popen([filmcheck.FF, "-nostdin", "-v", "error", "-threads", "2", *seek, "-i", str(movie), "-filter_complex", graph, "-map", "[o]", "-fps_mode", "passthrough", "-frames:v", str(b - a), "-f", "rawvideo", "-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=1 << 22)
    try:
        for n in range(a, b):
            q = p.stdout.read(wide * tall * 3)
            if len(q) < wide * tall * 3:
                return
            q = np.frombuffer(q, np.uint8).reshape(tall, wide, 3)
            yield n, q[:360, :W], q[360:360 + h, :w].copy(), q[360 + h:630 + h, :480, 0].copy(), q[630 + h:, :hw]
    finally:
        p.stdout.close()
        p.kill()
        p.wait()


class Life:
    """filmstats.Shot, fed with every picture; it waits six pictures, because a jump in place shows only by what comes after it."""

    def __init__(self, F):
        self.F, self.seam, self.wait, self.shot, self.at, self.first, self.last = F, filmstats.Seam(F["W"]), {}, None, 0, None, None

    def feed(self, big, tiny):
        import cv2
        self.first = big.copy() if self.first is None else self.first
        self.last = big
        self.wait[len(self.seam.S)] = cv2.GaussianBlur(cv2.cvtColor(big, cv2.COLOR_BGR2GRAY), (3, 3), 0)
        self.seam.feed(tiny)
        self.go(len(self.seam.S) - 8)

    def jump(self, t):
        return t in self.seam.cand and self.seam.kind(t) == "place"

    def go(self, until, end=False):
        while self.at <= until:
            t, g = self.at, self.wait.pop(self.at)
            if t == 0:
                self.shot = filmstats.Shot(0, self.F)
            elif self.jump(t):
                self.shot.ref = g.copy()
            self.shot.add(g, self.wait[t + 1] if t + 1 in self.wait and not self.jump(t + 1) else None)
            self.at += 1

    def close(self):
        import cv2
        self.last = self.last.copy()
        self.go(len(self.seam.S) - 1)
        self.shot.L, self.shot.how = 0., ""
        return self.shot.close(), [cv2.imencode(".jpg", x, [1, 86])[1] for x in (self.first, self.last)], [t for t in self.seam.cand if self.jump(t)], [t for t in self.seam.cand if self.seam.kind(t) == "cut"]


def work(spec):
    """[shot, first, stop, first and stop for the statistics, everything or only the statistics, file]: measures the shots and writes a file for each"""
    import cv2
    cv2.setNumThreads(1)
    J = read(spec)
    movie, F, items = Path(J["movie"]), J["F"], J["items"]
    src = filmcheck.Source(movie)
    w, h = src.size(480)
    fps, k, span = float(src.fps), src.w / w, max(6, round(float(src.fps)))
    i = 0
    while i < len(items):                                      # neighbours come out of one stream
        j = i + 1
        while j < len(items) and items[j][1] == items[j - 1][2]:
            j += 1
        flow = pictures(movie, F, items[i][1], items[j - 1][2])
        for name, a, b, lo, hi, all_, file in items[i:j]:
            life = Life(F) if hi > lo else None
            if all_:
                P, S, G, K, Z, Y = filmcheck.Pops(src.fps, w, h), filmcheck.Steps(max(3, round(fps / 3)), w, h), filmcheck.Slides(w), filmcheck.Stiff(w, h), filmcheck.Shimmer(src.fps), strobe.Eye()
            T, N, new, dark, old = [], [], "", "", None
            for _ in range(b - a):
                q = next(flow, None)
                if q is None:
                    break
                n, big, mid, grey, tiny = q
                if life and lo <= n < hi:
                    life.feed(big, tiny)
                if all_:
                    P.feed(n - a, mid); S.feed(n, mid); G.feed(n, mid); K.feed(n, mid); Z.feed(n - a, mid); Y.feed(n, grey)
                    x = cv2.GaussianBlur(cv2.cvtColor(mid, cv2.COLOR_BGR2GRAY), (3, 3), 0)
                    new += "01"[old is None or int((cv2.absdiff(x, old) > 9).sum()) >= 12]
                    dark += "01"[float(np.percentile(x, 99.5)) < 14]
                    old = x
                    T.append(filmcheck.thumb(mid))
                N.append(n)
            out, pics = {"n": len(N)}, []
            if not N:
                raise SystemExit(f"shot {name}: pictures {a} to {b - 1} cannot be read")
            if life and life.first is not None:
                s, pics, jumps, cuts = life.close()
                out.update(stats=s, jumps=jumps, cuts=cuts)
            if all_:
                N.append(N[-1] + 1)
                L = [(a, N[-1], name)]
                S.end()
                for r in list(G.open):
                    G.shut(r)
                P.k = k
                pumps, whole, spots, _ = filmcheck.trembling(T, Z.windows, 0, len(T), name, N, span, src.w)
                rel = lambda rows, *at: [[v - a if c in at else v for c, v in enumerate(r)] for r in rows]      # counted from the first picture of the shot, which may lie elsewhere tomorrow
                out.update(new=new, dark=dark, pops=[[*r[:1], r[1] - a, *r[2:-1], " ".join(str(int(v) - a) for v in r[-1].split())] for r in (filmcheck.pops_row(q, k, name) for q in filmcheck.pops_of(P, N, L))],
                           steps=[[r[0], r[1] - a, *r[2:-1], " ".join(str(int(v) - a) for v in r[-1].split())] for r in (filmcheck.steps_row(q, k, name) for q in filmcheck.steps_of(S, L))],
                           slides=rel([filmcheck.slides_row(r, k, name) for r in sorted(G.found, key=lambda r: -r["weight"])], 0, 1), stiff=rel([filmcheck.stiff_row(r, k, name) for r in K.runs(L)[0]], 0, 1),
                           flicker=rel([["strobing", *q[:3], "", "", "", ""] for q in pumps] + [["all trembles", x, y - 1, round(v, 3), "", "", "", ""] for v, x, y, _ in whole] + [["trembles", x, y - 1, round(v, 1), *box] for v, x, y, _, box, _ in sorted(spots, key=lambda q: -q[0])], 1, 2),
                           strobe=[{**{q_: float(q[q_]) for q_ in ("n", "level", "most")}, "name": q["name"], "first": int(q["first"]) - a, "last": int(q["last"]) - a, "box": q["box"]} for q in Y.places()])
            np.savez(f"{file}.new.npz", said=np.frombuffer(json.dumps(out, default=float).encode(), np.uint8), small=np.stack(T) if T else np.zeros(0, np.uint8), **{f"jpg{q}": p for q, p in enumerate(pics)})
            os.replace(f"{file}.new.npz", file)
        flow.close()
        i = j


# -------------------------------------------------------------------- the whole film out of its shots
class Kept:
    """The measured shots of one movie, in order."""

    def __init__(self, M):
        import line
        self.M, self.movie, self.E = M, line.printed(M), edges(M)
        self.root = M.out / "measured"
        self.d = self.root / sha(line.file_mark(M, self.movie), self.E)
        self.d.mkdir(parents=True, exist_ok=True)
        (self.root / "shots").mkdir(exist_ok=True)

    def locked(self, name):
        @contextlib.contextmanager
        def go():
            with open(self.d / f"{name}.lock", "w") as h:
                fcntl.flock(h, fcntl.LOCK_EX)
                yield
        return go()

    def copy(self):
        """What kind of copy it is (borders, noise, repeats): looked at once for a film of this size."""
        f, src = self.root / "copy.json", filmcheck.Source(self.movie)
        q, size = read(f), [src.w, src.h, str(src.fps), self.M.made]
        if not q or q["size"] != size:
            F = filmstats.look_at_copy(str(self.movie), 0., 1e9)
            q = {"size": size, "F": F}
            write(f, q, default=float)
            q = read(f)
        return q["F"]

    def marks(self):
        """{shot: fingerprint of its packed pictures}. From the key picture before it to the next one after it: nothing else can change how it looks."""
        G, E = filmcheck.packets(self.movie), self.E
        whole = None if G and len(G) >= E[-1][2] else sha(str(self.d))
        keys = [i for i, (k, _) in enumerate(G) if k]
        out = {}
        for s, a, b in E:
            x, y = max((i for i in keys if i <= a), default=0), min((i for i in keys if i >= b), default=len(G))
            out[s] = whole or sha(a - x, b - a, [m for _, m in G[x:y]])
        return out

    def measure(self):
        """{shot: its file}; what is missing is measured now"""
        index = self.d / "shots.json"
        with self.locked("shots"):
            if (I := read(index)) and all((self.root / "shots" / f).exists() for f in I["files"].values()):
                return I
            F, code = self.copy(), sha([Path(p.__file__).read_bytes().hex() for p in (filmcheck, filmstats, strobe)], Path(__file__).read_bytes())
            seen, how = {k: F[k] for k in ("W", "vf", "grey", "old", "fps", "noise")}, not F["pulled"]
            marks = self.marks()
            name = lambda s, lo, hi, all_: sha(code, seen, marks[s], lo, hi, all_) + ".npz"
            files = {s: name(s, 0, b - a, True) for s, a, b in self.E}
            self.run(F, [[s, a, b, a if how else 0, b if how else 0, True, files[s]] for s, a, b in self.E])
            I = {"files": files, "F": F, "trimmed": {}, "soft": []}
            if how:
                I["soft"] = soft = self.dissolves(files)
                start, stop = {s: a for s, a, _ in self.E}, {s: b for s, _, b in self.E}
                for (s, a, _), (r, x, _) in zip(self.E, self.E[1:]):      # a dissolve belongs to neither shot
                    for p, q, _ in soft:
                        if p <= x <= q:
                            stop[s], start[r] = max(start[s] + 1, p), min(stop[r] - 1, q)
                part = [(s, a, b, start[s], stop[s]) for s, a, b in self.E if (start[s], stop[s]) != (a, b)]
                I["trimmed"] = {s: [name(s, lo - a, hi - a, False), lo] for s, a, b, lo, hi in part}
                self.run(F, [[s, lo, hi, lo, hi, False, I["trimmed"][s][0]] for s, a, b, lo, hi in part])
            I["prints"] = {p.key: p.print for p in self.M.pieces("shot")} if self.M.made else {}      # what each shot was made from: against.py asks whether somebody has touched it since
            write(index, I)
            for old in sorted((q for q in self.root.iterdir() if q.is_dir() and q.name != "shots" and q != self.d), key=lambda q: -q.stat().st_mtime)[1:]:      # this film and the one before: older ones go
                shutil.rmtree(old, ignore_errors=True)
            used = {f for q in self.root.glob("*/shots.json") for z in [read(q)] for f in [*z["files"].values(), *(v[0] for v in z["trimmed"].values())]}
            for f in (self.root / "shots").iterdir():
                if f.name not in used and time.time() - f.stat().st_mtime > 3600:
                    f.unlink(missing_ok=True)
        return I

    def run(self, F, items):
        items = [[*q[:6], str(self.root / "shots" / q[6])] for q in items if not (self.root / "shots" / q[6]).exists()]
        if not items:
            return
        many = max(1, (os.cpu_count() or 2) // 2)
        size, groups = max(240, sum(q[2] - q[1] for q in items) / (3 * many)), [[]]
        for q in items:
            if groups[-1] and sum(z[2] - z[1] for z in groups[-1]) >= size:
                groups.append([])
            groups[-1].append(q)

        def go(k):
            spec = self.d / f"work-{os.getpid()}-{k}.json"
            write(spec, {"movie": str(self.movie), "F": F, "items": groups[k]})
            r = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), "_work", str(spec)], capture_output=True, text=True, env={**os.environ, "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "VECLIB_MAXIMUM_THREADS": "1"})
            spec.unlink()
            return r
        with ThreadPoolExecutor(many) as pool:
            for r in pool.map(go, sorted(range(len(groups)), key=lambda k: -sum(z[2] - z[1] for z in groups[k]))):
                if r.returncode:
                    raise Wrong(f"{self.movie.name} could not be measured: {(r.stdout + r.stderr).strip()[-300:]}")

    def shot(self, file, *want):
        with np.load(self.root / "shots" / file) as z:
            return {k: (json.loads(z[k].tobytes()) if k == "said" else z[k]) for k in (want or z.files)}

    def small(self, files):
        return np.concatenate([self.shot(files[s], "small")["small"] for s, _, _ in self.E])

    def dissolves(self, files):
        """Changes that are no cuts, only where one shot meets the next; remembered by what the pictures around it look like."""
        f, T, out, now = self.root / "dissolves.json", self.small(files), [], {}
        known = read(f) or {}
        for _, x, _ in self.E[1:]:
            a, b = max(0, x - 130), min(len(T), x + 130)
            k = sha(T[a:b].tobytes(), x - a)
            if k not in known:
                P = list(T[a:b])
                hard = [e - a for _, e, _ in self.E if a < e < b and filmstats.unexplained(T[e - 1], T[e]) > 5 and not any(filmstats.unexplained(T[e - 1], T[z]) < .6 * filmstats.unexplained(T[e - 1], T[e]) for z in range(e + 1, min(b, e + 3)))]
                hard = [e for e in hard if filmstats.unexplained(P[e - 1], P[e]) > 2.6 * float(np.median([filmstats.unexplained(P[z - 1], P[z]) for z in range(max(1, e - 6), min(len(P), e + 7)) if z != e] or [0])) + 3]
                known[k] = [[int(p), int(q), h] for p, q, h in filmstats.slow(P, hard) if p <= x - a <= q]
            now[k] = known[k]
            out += [[p + a, q + a, h] for p, q, h in known[k]]
        write(f, now)
        return [q for i, q in enumerate(out) if q not in out[:i]]


def kept(M):
    if "_kept" not in M.__dict__:
        M._kept = Kept(M)
    return M._kept


def source(M):
    """The printed movie, opened once."""
    if "_source" not in M.__dict__:
        M._source = filmcheck.Source(kept(M).movie)
    return M._source


def measured(M, what):
    known = M.__dict__.setdefault("_measured", {})
    if what not in known:
        K = kept(M)
        f = K.d / f"{what}.json"
        if not f.exists():
            I = K.measure()
            with K.locked(what):
                if not f.exists():
                    write(f, _shotwise(K, I, what) if what in SHOTWISE else globals()[f"_{what}"](M, K, I), default=float)
        known[what] = read(f)
    return known[what]


def _shotwise(K, I, what):
    rows = []
    for s, a, _ in K.E:
        for r in K.shot(I["files"][s], "said")["said"][what]:
            if what == "strobe":
                rows.append({**r, "first": r["first"] + a, "last": r["last"] + a})
                continue
            q = dict(zip(HEAD[what].split(","), r))
            for k in "frame", "first", "last":
                if k in q:
                    q[k] += a
            if q.get("also_at"):
                q["also_at"] = " ".join(str(int(v) + a) for v in q["also_at"].split())
            if "shot" in q:
                q["shot"] = s
            rows.append({k: str(v) for k, v in q.items()})
    if what in ("pops", "steps"):
        rows.sort(key=lambda q: -float(q["strength"]))
        rows = [{"rank": str(i), **q} for i, q in enumerate(rows, 1)]
    return rows


def _frames(M, K, I):
    Q = [K.shot(I["files"][s], "said")["said"] for s, _, _ in K.E]
    return {"n": sum(q["n"] for q in Q), "new": "".join(q["new"] for q in Q), "dark": "".join(q["dark"] for q in Q)}


def small(M):
    """Every picture of the film, 64 x 36, in colour."""
    if "_small" not in M.__dict__:
        K = kept(M)
        M._small = K.small(K.measure()["files"])
    return M._small


def _flash(M, K, I):
    f, x, span = K.root / "flash.json", small(M), round(M.fps)
    known, now, out = read(f) or {}, {}, []
    for _, a, b in K.E:                                        # with the two seconds before: flashes don't stop at a cut
        p = max(0, a - 2 * span)
        k = sha(x[p:b].tobytes(), a - p, span)
        now[k] = known[k] if k in known else [[int(u), int(v), int(n), round(float(share), 3), name] for u, v, n, share, name in flashtest.spans(x[p:b], M.fps, a - p)]
        for u, v, n, share, name in now[k]:
            q = next((q for q in out if q[4] == name and u + p - q[1] <= span), None)
            if q:
                q[1], q[2], q[3] = v + p, max(q[2], n), max(q[3], share)
            else:
                out.append([u + p, v + p, n, share, name])
    write(f, now)
    return out


def _share(M, K, I):
    """{shot: how its time is spent}, read with the ruler with which the styles were measured: another one counts otherwise what stands for four pictures. Neighbours are read in one go, and a shot that is in the next print too keeps its numbers."""
    f, kit = K.root / "share.json", Path(__file__).resolve().parents[1] / "stylekit"
    known, code, groups = read(f) or {}, sha(*[(kit / n).read_bytes() for n in ("bodyshare.py", "motion.py")]), []
    name = {s: sha(code, I["files"][s]) for s, _, _ in K.E}
    many = max(1, (os.cpu_count() or 2) // 2)
    size = max(480, sum(b - a for s, a, b in K.E if name[s] not in known) / many)
    for s, a, b in K.E:
        if name[s] not in known:
            if not groups or groups[-1][-1][2] != a or groups[-1][-1][2] - groups[-1][0][1] >= size:
                groups.append([])
            groups[-1].append([name[s], a, b])

    def go(k):
        spec = K.d / f"share-{os.getpid()}-{k}.json"
        write(spec, {"movie": str(K.movie), "shots": groups[k]})
        r = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), "_share", str(spec)], capture_output=True, text=True, env={**os.environ, "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "VECLIB_MAXIMUM_THREADS": "1"})
        out = read(spec) if not r.returncode else None
        spec.unlink()
        if not isinstance(out, dict) or "shots" in out:
            raise Wrong(f"{K.movie.name} could not be measured: {(r.stdout + r.stderr).strip()[-300:]}")
        return out
    with ThreadPoolExecutor(many) as pool:
        for q in pool.map(go, range(len(groups))):
            known.update(q)
    write(f, {k: known[k] for k in name.values()})
    return {s: known[k] for s, k in name.items()}


def share(spec):
    """One stretch of the film, in a process of its own: the file with the question becomes the answer."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "stylekit"))
    import bodyshare
    J = read(spec)
    a = J["shots"][0][1]
    R = bodyshare.M.scan(J["movie"], a, J["shots"][-1][2] - 1)
    write(spec, {k: {q: v for q, v in bodyshare.shot(R, p - a, z - 1 - a).items() if q not in ("moves", "rests")} for k, p, z in J["shots"]}, default=float)


def _stats(M, K, I):
    F, E = I["F"], K.E
    if F["pulled"]:                                            # a copy with repeated pictures counts otherwise than the file: measured in one piece, as before
        with contextlib.redirect_stdout(io.StringIO()):
            filmstats.measure(str(K.movie), "film", 0., 1e9, str(K.d), False, edges=[a for _, a, _ in E[1:]])
    else:
        fps, shots, pics, jumps = F["fps"], [], {}, []
        change = [next((q for q in I["soft"] if q[0] <= x <= q[1]), [x, x, "cut"]) for _, x, _ in E[1:]]
        mid = [0] + [(p + q) / 2 for p, q, _ in change] + [E[-1][2]]
        for i, (s, a, b) in enumerate(E):
            file, first = I["trimmed"].get(s, [I["files"][s], a])
            z = K.shot(file, "said", "jpg0", "jpg1")
            shots.append({**z["said"]["stats"], "first": first, "seconds": (mid[i + 1] - mid[i]) / fps, "how": "start" if not i else change[i - 1][2]})
            pics[i] = [z["jpg0"], z["jpg1"]]
            jumps += [round((first + t) / fps, 2) for t in z["said"]["jumps"]]
        f = K.root / "alike.json"
        known = read(f) or {}
        F = {**F, "from": 0., "name": "film", "film": K.movie.name}
        cuts, group = filmstats.compose(pics, shots, F, known=known)
        write(f, known)
        F.update(pictures=E[-1][2], seconds=E[-1][2] / fps, jumps_in_place=jumps, soft=[(round(p / fps, 2), round((q - p) / fps, 2), h) for p, q, h in I["soft"]])
        filmstats.save(F, shots, cuts, group, str(K.d), "film")
    j = json.loads((K.d / "film.json").read_text())
    k = .8 if j["film"]["pulled"] else 1
    j["shots"] = [{**s, "shot": min(E, key=lambda e: abs(e[1] * k - s["first"]))[0]} for s in j["shots"]] if F["pulled"] else [{**s, "shot": e[0]} for s, e in zip(j["shots"], E)]
    with open(K.d / "film.cuts.csv", newline="") as f:
        cuts = list(csv.DictReader(f))
    return {"film": {q: j["film"][q] for q in ("fps", "pulled", "seconds", "pictures", "jumps_in_place")}, "shots": j["shots"], "values": filmstats.values(str(K.d), "film"),
            "cuts": [{**c, "from": j["shots"][int(c["cut"]) - 1]["shot"], "to": j["shots"][int(c["cut"])]["shot"], "goes back to": j["shots"][int(c["back_to"])]["shot"] if c["back_to"] else ""} for c in cuts]}


if __name__ == "__main__":
    if sys.argv[1:2] == ["_work"]:
        sys.exit(work(sys.argv[2]))
    if sys.argv[1:2] == ["_share"]:
        sys.exit(share(sys.argv[2]))
    from material import Material
    M = Material(sys.argv[1])
    began = time.time()
    n = len(list((M.out / "measured" / "shots").glob("*.npz")))
    for q in (*SHOTWISE, "frames", "flash", "stats"):
        t = time.time()
        measured(M, q)
        print(f"{q:8}{time.time() - t:7.1f} s", flush=True)
    print(f"OK {len(M.shots())} shots, {sum(s['n'] for s in M.shots()) / M.fps:.0f} s of film, {len(list((M.out / 'measured' / 'shots').glob('*.npz'))) - n} shots measured anew, {time.time() - began:.1f} s")
