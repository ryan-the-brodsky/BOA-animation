#!/usr/bin/env python3
"""What a film is made of, piece by piece, for every check: scenes, shots, cuts, people and takes, the pictures of them, and a fingerprint of each that changes when the piece changes.

    m = Material(FILM)               a film of this skill, or any other film: a folder whose about.json says {"movie": "film.mp4"}. Its shots.csv (shot, first, stop, and if you know it scene, who, says,
                                     what) is written by itself from the cuts, without the last four columns
    m.pieces("shot")                 film, scene, shot, cut (two shots), person (one in one shot), take, cast (one person in the whole film) or place -> [Piece]: key, shots, print, seconds, about
                                     narrated (one text of a narrator); for the ear: line (one spoken line), heard (the sound of a shot), sound (the sound of a scene), mix (of the film). Their prints change with the sound files too
    m.shot("102")                    what the storyboard and the table say about it: scene, first (in the whole film), n, reason, because, sentence, says, people, posture; "every": [(who, take)], all of them, also those that follow one another in one shot
    m.pictures([("102", 12), ...])   -> {("102", 12): picture as BGR}, wide= pixels
    m.people("102", 12)              -> {"ann": {"box": [x0, y0, x1, y1], "joints": {...}, "wears": "..."}} in pixels of a picture 1920 wide; of a foreign film what who.py has read into its joints.json
    card(FILE, [picture, ...])       pictures side by side in one file for a checker

material.py FILM   prints the pieces. Pictures and fingerprints of a foreign film come out of the file itself."""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import csv
import gzip
import hashlib
import json
import os
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
TELLER = {"narrator", "voice", "teller", "storyteller", "commentator"}      # who tells the film and is never in the picture
PAUSE = 4                                                      # so many shots later a text of the narrator may go on after three dots
SAME = 3.6                                                     # grey levels of 255 in one of 9 x 16 fields. Measured on two prints of a film of 202 shots: coded anew, a shot differs by at most 3.0; repaired, by at least 4.5. Six moments of a shot missed 20 of 48 repairs
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))


class Wrong(Exception):
    """Something the caller has to put right: CANNOT RUN."""


@dataclass
class Piece:
    key: str
    shots: list
    print: str
    seconds: float = 0.
    about: dict = field(default_factory=dict)


def read(f, other=None):
    try:
        return json.loads(Path(f).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return other


def write(f, what, **how):
    f = Path(f)
    f.parent.mkdir(parents=True, exist_ok=True)
    new = f.with_name(f"{f.name}.{os.getpid()}.new")           # several gates write at once
    new.write_text(json.dumps(what, ensure_ascii=False, **how), encoding="utf-8")
    new.replace(f)


def write_numbers(f, save, /, *what, **named):
    """The same for numbers. save: np.save or np.savez_compressed. Whoever reads meanwhile gets the old file or the new one, never half of one."""
    new = f.with_name(f"{f.stem}.{os.getpid()}.new{f.suffix}")  # numpy hangs its own ending on a name that has another one
    save(new, *what, **named)
    new.replace(f)


def sha(*what):
    h = hashlib.sha256()
    for w in what:
        h.update(w if isinstance(w, bytes) else json.dumps(w, sort_keys=True, ensure_ascii=False, default=str).encode())
    return h.hexdigest()[:16]


def newer(M, day):
    """Was this film begun after a question came into the line? start.py writes the day into about.json, "begun". An older film has none, or an earlier one: what is new is only said to it and refuses nothing."""
    return str(M.about.get("begun") or "") >= day


def excused(M, s, who, word):
    """Has the shot said that this is meant: "meant": {"hand ANN": "why"}, or {"hand": "why"} for everybody? For arms, hands and necks. The sentence belongs to the drawing about which it was written: when the person is drawn anew, or gets another take, it
    falls, and somebody looks again and writes a new one. It had held for ever, and let through whatever was drawn afterwards. out/line/excuses.json remembers which drawing it was."""
    m = s["row"].get("meant") or {}
    k = next((k for k in (f"{word} {who}", word) if k in m), None)
    if k is None:
        return False
    name, why = f"{s['shot']}|{who}|{k}", " ".join(str(m[k]).split())
    looks = sha([M._content(M.take_file(t)) for w, t in s["every"] if w == who], M._own_drawings(s, who), {n: q for p in s["row"].get("people", ()) if p.get("who") == who for n, q in p.items() if n in ("drawing", "state", "mirror", "take")}) if M.made else M._content(M.home / "register" / f"{s['shot']}.json")
    old = (read(M.out / "excuses.json") or {}).get(name) or {}
    if old.get("why") == why:
        return old["print"] == looks
    from books import write_mine
    write_mine(M.out / "excuses.json", {name: old} if old else {}, {name: {"why": why, "print": looks}})
    return True


def decided(home, key):
    """What a film need not be asked if it is said once for the whole series: its own about.json goes first, whatever stands there; then "about" in the nearest line.json from its folder upwards, the file that switches on the hooks (references/guard.md).
    -> (the answer, the file in which it stands), or (None, None)"""
    home, group = Path(home).resolve(), lambda q: q if isinstance(q, dict) else {}
    if key in (own := group(read(home / "about.json"))):
        return own[key], home / "about.json"
    for d in (home, *home.parents):
        if d in (Path.home(), Path(d.anchor)):
            break
        if key in (q := group(group(read(d / "line.json")).get("about"))):
            return q[key], d / "line.json"
    return None, None


def allowed(home, key):
    """May a model of another maker see this film ("watch"), may it hear its voices ("ears")? -> (its name, who allowed it and when, the file that says so), ("", why nobody may, the file), or (None, "", None) as long as nobody has decided. A name without a yes is no permission."""
    w, f = decided(home, key)
    if isinstance(w, str) and len(w.split()) > 2 and w.strip().lower().startswith("no"):
        return "", w.strip(), f
    if isinstance(w, dict) and w.get("who") and len(str(w.get("yes", "")).split()) > 1:
        return str(w["who"]), str(w["yes"]).strip(), f
    return None, "", None


def readable(b):
    """Has this storyboard shots that one can count? If not, the gate "scenes" names it, and the rest of the film goes on."""
    good = lambda s: isinstance(s, dict) and all(isinstance(s.get(k), (int, float)) for k in ("first", "stop")) and isinstance(b["setups"].get(s.get("setup"), {}), dict)
    return isinstance(b, dict) and isinstance(b.get("setups"), dict) and isinstance(b.get("shots"), list) and all(map(good, b["shots"])) and all({"who", "first", "stop", "text"} <= set(q) for q in b.get("lines", ()))


def every(people):
    return list(dict.fromkeys((p["who"], p["take"]) for p in people if p.get("take")))


def sudden(x, t, borders=()):
    """Is there a cut at picture t at all? x: every picture of the film, small. A border of a shot list may lie in a flash, in doors that open, in the middle of a movement, or where nothing happens, above all in a list that was made for an
    older version of the film. A cut changes at least half as much again as anything in the five pictures before and after it. The other borders do not count among those: two cuts may follow each other closely.
    GUESS, after a film of 344 shots: 16 of its 343 borders were no cuts, and all ten that we looked at were something else."""
    import numpy as np
    change = {i: float(np.abs(x[i].astype(np.int16) - x[i - 1]).mean()) for i in range(max(1, t - 5), min(len(x), t + 6)) if i == t or i not in borders}
    at = change.pop(t, 0)
    return at > 1 and at > 1.5 * max(change.values(), default=0)


class Material:
    def __init__(self, home):
        self.home = Path(home).resolve()
        about = read(self.home / "about.json")
        if about is None:
            raise Wrong(f'there is no film in {self.home}: about.json is missing. start.py film {home} "Title"')
        self.about, self.out = about, self.home / "out" / "line"
        self.movie = self.home / about["movie"] if about.get("movie") else None
        self.made, self._machine, self._shots, self._files = self.movie is None, None, None, None

    # ---------------------------------------------------------------- what is there
    @property
    def machine(self):
        """The film machine with the table of this film. Only when somebody needs a picture or a joint."""
        if self._machine is None:
            from night import film
            self._machine = film.Film(self.home)
        return self._machine

    @property
    def fps(self):
        return float((read(self.home / "film.json") or self.about).get("fps", 24)) if self.made else self._foreign()[1]

    def style_file(self, name):
        """A file of the style in which this film is drawn, hands.json or profile.json: its about.json, or once for a series the line.json above it, says "style": the name of a kit or a folder. None: no style, or it has no such file."""
        said, f = decided(self.home, "style")
        there = (f.parent / said, Path(said), HERE.parent / "styles" / said, HERE.parents[2] / "kits" / said / "skills" / said) if isinstance(said, str) and said.strip() else ()
        return next((p / name for p in there if os.path.isfile(p / name)), None)

    def boards(self):
        return [(f, read(f, {})) for f in sorted((self.home / "boards").glob("*.json"))]

    def shots(self):
        """One dictionary for each shot, in the order of the film."""
        if self._shots is None:
            self._shots = self._own() if self.made else self._foreign()[0]
        return self._shots

    def shot(self, name):
        for s in self.shots():
            if s["shot"] == str(name):
                return s
        raise Wrong(f"there is no shot {name}. There are: {', '.join(s['shot'] for s in self.shots())}")

    def _own(self):
        import board
        rows = {str(r.get("shot", i + 1)): r for i, r in enumerate((read(self.home / "film.json") or {}).get("shots", ()))}
        out, at, seen = [], 0, set()
        for number, (f, b) in enumerate(self.boards(), 1):
            if not readable(b):                                # the gate "scenes" says so
                continue
            posture = {w: q.get("posture") for w, q in b.get("states", {}).get("start", {}).items() if isinstance(q, dict)}
            changes = [c for c in b.get("states", {}).get("changes", ()) if c.get("what") == "posture"]
            for i, s in enumerate(b.get("shots", ()), 1):
                name, u = f"{number}{i:02d}", b.get("setups", {}).get(s.get("setup"), {})
                row, first, n = rows.get(name, {}), s["first"], s["stop"] - s["first"]
                people = row.get("people") or board.rows_of(u, s, "people", "who")
                now = lambda f_: {**posture, **{c["who"]: c["to"] for c in changes if c["at"] <= f_}}
                out.append({"begins at": first, **dict(shot=name, scene=f.stem, first=at, n=n, setup=s.get("setup"), place=row.get("place") or u.get("place"), room=u.get("place") or row.get("place"), reason=s.get("reason", ""), because=s.get("because", ""),
                                what=u.get("what", ""), sentence=b.get("sentence", ""), kind=b.get("kind", ""), angle=u.get("angle"), alive=[[a[0] - first, *a[1:]] if isinstance(a, (list, tuple)) and a else a for a in s.get("alive", ())], row=row, people=list(dict.fromkeys(p["who"] for p in people if "who" in p)),
                                takes={p["who"]: p["take"] for p in people if p.get("take")}, every=every(people), says=[{"who": q["who"], "says": q["text"], "at": q["first"] - first, "for": q["stop"] - q["first"]}
                                for q in b.get("lines", ()) if first <= q["first"] < s["stop"]], begins=now(first + 2), ends=now(s["stop"] - 1))})
                at += n
                seen.add(name)
        for name, row in rows.items():                         # a table that was written by hand
            if name not in seen:
                out.append(dict(shot=name, scene=str(row.get("scene", "film")), first=at, n=int(row["frames"]), setup=None, place=row.get("place"), room=row.get("place"), reason="", because=row.get("note", ""), what="", sentence="",
                                kind="", angle=None, alive=(), row=row, people=list(dict.fromkeys(p["who"] for p in row.get("people", ()))), takes={p["who"]: p["take"] for p in row.get("people", ()) if p.get("take")}, every=every(row.get("people", ())),
                                says=[{"who": q["who"], "says": q["says"], "at": q.get("at", 0), "for": 0} for q in row.get("says", ())], begins={}, ends={}))
                at += int(row["frames"])
        return out

    def _foreign(self):
        """Any film: its cuts, and a small print of every picture of every shot, so that a shot which was only coded anew counts as the same, and one in which two pictures were repaired does not."""
        if self._files is not None:
            return self._files
        import cv2
        import numpy as np
        import filmcheck
        import filmstats
        if not self.movie.exists():
            raise Wrong(f"{self.movie} is not there. about.json says it is the film")
        stamp, kept = [self.movie.stat().st_size, self.movie.stat().st_mtime_ns], read(self.out / "movie.json") or {}
        fps = filmstats.probe(str(self.movie))[2]
        table = self.home / "shots.csv"
        if kept.get("stamp") != stamp or not (self.out / "movie.npy").exists():
            self.out.mkdir(parents=True, exist_ok=True)
            grey = lambda P: np.stack([cv2.cvtColor(p, cv2.COLOR_BGR2GRAY) for p in P])[:, ::2, ::2].reshape(len(P), -1)
            pieces, small = self._pieces(), None
            if table.exists() and pieces and kept.get("pieces") and (self.out / "movie.npy").exists():      # only what is packed otherwise than in the last print is opened
                old, was, src = np.load(self.out / "movie.npy"), {m: (a, n) for m, a, n in kept["pieces"]}, filmcheck.Source(self.movie)
                rows = []
                for m, a, n in pieces:
                    x = old[was[m][0]:was[m][0] + n] if m in was else grey([p for _, p in zip(range(n), src._pipe(64, 36, a))])
                    rows.append(x)
                small = np.concatenate(rows) if all(len(x) == n for x, (_, _, n) in zip(rows, pieces)) else None
            if small is None:
                small = np.stack(list(filmstats.read(str(self.movie), "null", 64, 36)))
            if not table.exists():
                edges = [0, *(i for i, _ in filmcheck.find_cuts(list(small))), len(small)]
                table.write_text("shot,first,stop,scene,who,says,what\n" + "".join(f"{k:03d},{a},{b},,,,\n" for k, (a, b) in enumerate(zip(edges, edges[1:]), 1)), encoding="utf-8")
            write_numbers(self.out / "movie.npy", np.save, grey(small) if small.ndim > 2 else small)
            kept = {"stamp": stamp, "n": len(small), "pieces": pieces if sum(n for *_, n in pieces) == len(small) else []}
            write(self.out / "movie.json", kept)
        small, prints, rows, new = np.load(self.out / "movie.npy"), read(self.out / "prints.json") or {}, [], False
        known = dict(np.load(self.out / "prints.npz")) if (self.out / "prints.npz").exists() else {}
        with open(table, encoding="utf-8", newline="") as t:
            for r in csv.DictReader(t):
                r["shot"] = "_".join(r["shot"].split())        # a name is a word of a command and of a file
                a, b = int(r["first"]), int(r["stop"])
                mine = small[a:b].reshape(-1, 9, 2, 16, 2).astype(np.float32).mean((2, 4)).reshape(b - a, -1).astype(np.float16)      # every picture in 9 x 16 fields
                old = next((p for p in prints.get(r["shot"], ()) if p["n"] == b - a and p["id"] in known and np.abs(known[p["id"]] - mine).max() < SAME), None)
                if old is None:
                    old, new = {"id": sha(r["shot"], b - a, mine.tobytes()), "n": b - a}, True
                    known[old["id"]] = mine
                    prints.setdefault(r["shot"], []).append(old)
                g = lambda k: (r.get(k) or "").strip()
                rows.append(dict(shot=r["shot"], scene=g("scene") or "film", first=a, n=b - a, setup=None, place=g("place"), room=g("place"), reason="", because=g("what"), what=g("what"), sentence="", kind="", angle=None,
                                 alive=(), row={}, people=g("who").replace(",", " ").split(), takes={}, every=[], says=[{"who": x.partition(":")[0].strip(), "says": x.partition(":")[2].strip(), "at": 0, "for": 0}
                                 for x in g("says").split("|") if ":" in x], begins={}, ends={}, print=old["id"]))
        if new:
            write(self.out / "prints.json", prints)
            write_numbers(self.out / "prints.npz", np.savez_compressed, **known)
        self._files = rows, float(fps)
        return self._files

    def _pieces(self):
        """[(fingerprint, first picture, how many)] of a movie, from one key picture to the next: what a packing program can open by itself"""
        import filmcheck
        P = filmcheck.packets(self.movie)
        K = [i for i, (key, _) in enumerate(P) if key]
        return [[sha([m for _, m in P[a:b]]), a, b - a] for a, b in zip(K, [*K[1:], len(P)])] if K and K[0] == 0 else []

    def small(self):
        """Of a foreign film: every picture as a row of 576 grey points (32 x 18), for measuring where something changes."""
        import numpy as np
        self._foreign()
        return np.load(self.out / "movie.npy")

    def narrated(self):
        """[(number of the first shot, of the last one, who, the words)]: the texts of a narrator, each with all shots over which it is spoken. A narrator is called so; in a film of this skill also whoever speaks, is never seen, has no cast file, and of
        whom the line does not say from where ("off")."""
        S, out = self.shots(), []
        seen = {w for s in S for w in s["people"]}
        tells = lambda q: q["who"].lower() in TELLER or self.made and not q.get("off") and q["who"].lower() != "radio" and q["who"] not in seen and not (self.home / "cast" / f"{q['who']}.json").exists()
        B = {f.stem: b for f, b in self.boards() if readable(b)} if self.made else {}
        for name, b in B.items():
            mine = [(i, s["begins at"], s["begins at"] + s["n"]) for i, s in enumerate(S) if s["scene"] == name and "begins at" in s]
            for q in sorted(filter(tells, b.get("lines", ())), key=lambda q: q["first"]):
                if over := [i for i, a, z in mine if a < q["stop"] and z > q["first"]]:
                    out.append((over[0], over[-1], q["who"], q["text"]))
        dots = ("...", "\u2026")
        for i, s in enumerate(S):                              # a table without storyboards, and the list of a film from elsewhere. There a text that runs on over a cut stands in both rows, or in pieces: "The door..." and "...was open."
            for q in filter(tells, s["says"] if s["scene"] not in B else ()):
                k = next((k for k in range(len(out) - 1, -1, -1) if out[k][2] == q["who"]), None)
                a, z, who, said = out[k] if k is not None else (0, -9, "", "")
                if z == i - 1 and said == q["says"]:
                    out[k] = a, i, who, said
                elif i - z <= PAUSE and said.rstrip().endswith(dots) and q["says"].lstrip().startswith(dots):
                    out[k] = a, i, who, f"{said.rstrip(' .\u2026')} ... {q['says'].lstrip(' .\u2026')}"
                else:
                    out.append((i, i, q["who"], q["says"]))
        return sorted(out)

    # ---------------------------------------------------------------- fingerprints
    def _content(self, f):
        """What is in a file, not when it was written. Packed takes are opened, the clock in their head would change every time."""
        f, memory = Path(f), self.__dict__.setdefault("_known", read(self.out / "files.json") or {})
        if not f.exists():
            return "none"
        k, s = str(f.relative_to(self.home)) if f.is_relative_to(self.home) else str(f), f.stat()
        if f.is_dir():
            return "folder"
        if k not in memory or memory[k][:2] != [s.st_size, s.st_mtime_ns]:
            memory[k] = [s.st_size, s.st_mtime_ns, sha(gzip.open(f).read() if f.suffix == ".gz" else f.read_bytes())]
            self._new = True
        return memory[k][2]

    def take_file(self, name):
        return self.home / "takes" / f"{name}.json.gz"

    def _shot_print(self, s):
        if not self.made:
            return s["print"]
        row = {k: v for k, v in s["row"].items() if k not in ("note", "meant", "says", "sounds", "music")}
        files = [self.home / "places" / f"{s['place']}{e}" for e in (".json", ".py")] + sorted((self.home / "places").glob(f"{s['place']}.*.png")) + [self.take_file(t) for _, t in s["every"]]
        files += [self.home / "things" / f"{q.get('thing')}.py" for q in s["row"].get("things", ())]
        return sha(row or [s["n"], s["setup"], s["because"]], [self._content(f) for f in files], *([own] if (own := self._own_drawings(s)) else []))

    def _own_drawings(self, s, who=None):
        """What is in the files of people/ that draw somebody in this shot (or one of them): without a take (NAME.py, "drawing"), or by the "by" of the cast file on the bones of a take. Without it somebody who was drawn anew there was still the
        old one for every gate, with the old answers. What nobody is named after (people/own.py) belongs to all of them."""
        d = self.home / "people"
        if not d.is_dir():
            return []
        by = lambda w: (read(self.home / "cast" / f"{w}.json") or {}).get("by")
        if "_brushes" not in self.__dict__:
            rows = [q for z in self.shots() for q in z["row"].get("people", ())]
            named = {str(n) for q in rows for n in (q.get("drawing", q.get("who")), by(q.get("who"))) if n}
            self._brushes = [f for f in sorted(d.rglob("*.py")) if f.stem not in named and "__pycache__" not in f.parts]
        names = {str(n) for q in s["row"].get("people", ()) if who in (None, q.get("who")) for n in ([by(q["who"])] if q.get("take") else [q.get("drawing", q.get("who"))]) if n}
        mine = [f for f in sorted(d.iterdir()) if f.is_file() and f.name.partition(".")[0] in names]
        return [self._content(f) for f in [*mine, *self._brushes]] if mine else []

    def recording(self, name):
        """The file in sounds/ that is meant, or None. The name may have its ending or not, as in the film machine."""
        d = self.home / "sounds"
        return next((f for f in [d / str(name), *sorted(d.glob(f"{name}.*"))] if f.is_file() and f.suffix != ".py"), None) if name else None

    def _sound_print(self, s):
        """Everything that decides how a shot sounds: its picture too, because the size of a head and the landing of a foot do."""
        if not self.made:
            return sha(s["print"], s["says"], self._content(self.movie))
        table, row = read(self.home / "film.json") or {}, s["row"]
        files = [self.recording(q.get("file") or q.get("sound")) for q in [*row.get("says", ()), *row.get("sounds", ()), *table.get("beds", ())]]
        return sha(self._shot_print(s), s["says"], [row.get(k) for k in ("says", "sounds", "music", "meant")], [table.get(k) for k in ("voices", "rooms", "beds", "loudness")],
                   [self._content(f) for f in [*files, self.home / "sounds" / "code.py"] if f])

    def pieces(self, per, shots=()):
        import board
        S, want = self.shots(), {str(x) for x in shots}
        out = []
        if per == "film":
            out = [Piece("film", [s["shot"] for s in S], sha([self._shot_print(s) for s in S], [[s["says"], s["row"].get("sounds"), s["row"].get("music")] for s in S]), sum(s["n"] for s in S) / self.fps)] if S else []
        elif per == "scene":
            for name in dict.fromkeys(s["scene"] for s in S):
                mine = [s for s in S if s["scene"] == name]
                f = self.home / "boards" / f"{name}.json"
                out.append(Piece(name, [s["shot"] for s in mine], sha({k: v for k, v in board.without(read(f) or {}).items() if k not in ("note", "from the bible")}) if f.exists() else sha([self._shot_print(s) for s in mine]),
                                 sum(s["n"] for s in mine) / self.fps))
        elif per == "shot":
            out = [Piece(s["shot"], [s["shot"]], self._shot_print(s), s["n"] / self.fps) for s in S]
        elif per == "cut":
            out = [Piece(f"{a['shot']}-{b['shot']}", [b["shot"]], sha(self._shot_print(a), self._shot_print(b)), min(a["n"], b["n"]) / self.fps, {"from": a["shot"], "to": b["shot"], "same scene": a["scene"] == b["scene"]})
                   for a, b in zip(S, S[1:])]
            if want:
                return [p for p in out if want & {p.about["from"], p.about["to"]}]
        elif per == "person":
            J = {} if self.made else self.joints()
            for s in S:
                known = {k: v for k, v in J.items() if k.rpartition("_")[0] == s["shot"]}
                if known:                                      # a foreign film in which somebody has read where everybody is
                    out += [Piece(f"{s['shot']}-{w}", [s["shot"]], sha(self._shot_print(s), known), s["n"] / self.fps, {"who": w}) for w in dict.fromkeys(w for v in known.values() for w in v)]
                    continue
                for who in dict.fromkeys(s["people"]):
                    row, mine = [p for p in s["row"].get("people", ()) if p.get("who") == who], [t for w, t in s["every"] if w == who]
                    out.append(Piece(f"{s['shot']}-{who}", [s["shot"]], sha(row, [self._content(self.take_file(t)) for t in mine] or self._shot_print(s), *([own] if (own := self._own_drawings(s, who)) else [])), s["n"] / self.fps, {"who": who, "takes": mine}))
        elif per == "take":
            for t, who in {t: w for s in S for w, t in s["every"]}.items():
                mine = [s for s in S if any(t == x for _, x in s["every"])]
                out.append(Piece(t, [s["shot"] for s in mine], self._content(self.take_file(t)), sum(s["n"] for s in mine) / self.fps, {"who": who,
                                 "file": str(self.take_file(t)), "chart": str(self.home / "charts" / f"{t}.json")}))
        elif per == "line":
            for s in S:
                rows = s["row"].get("says") or s["says"]
                for i, q in enumerate(rows, 1):
                    f = self.recording(q.get("file")) if self.made else None
                    out.append(Piece(f"{s['shot']}-{q['who']}-{i}", [s["shot"]], sha(q, self._content(f) if f else "") if self.made else sha(q, self._sound_print(s)), (q.get("for") or s["n"]) / self.fps,
                                     {"who": q["who"], "says": q["says"], "at": q.get("at", 0), "file": str(f) if f else "", "row": q}))
        elif per == "heard":
            out = [Piece(s["shot"], [s["shot"]], self._sound_print(s), s["n"] / self.fps) for s in S]
        elif per == "said":                                    # a shot and its words, without the sound itself: a shot list that gets its words later opens these pieces again
            known = 3 * sum(bool(s["says"]) for s in S) >= len(S)
            out = [Piece(s["shot"], [s["shot"]], sha(self._shot_print(s), s["says"], known), s["n"] / self.fps, {"words known": known}) for s in S]
        elif per == "narrated":                                # a text of the narrator and the shots over which it is spoken, with the one before and the one after. Its print is what they tell and not how they look: a new print of the film asks nothing again
            tells = lambda s: [s["place"], s["what"], s["people"], [str(e[1]) for e in s["alive"] if isinstance(e, (list, tuple)) and len(e) > 1], [[q["who"], q["says"]] for q in s["says"]]]
            for a, z, who, words in self.narrated():
                near = S[max(0, a - 1):z + 2]
                out.append(Piece(f"{S[a]['shot']}-{'_'.join(who.split())}-{sha(words)[:4]}", [s["shot"] for s in S[a:z + 1]], sha(words, list(map(tells, near))), sum(s["n"] for s in S[a:z + 1]) / self.fps, {"who": who, "says": words, "near": [s["shot"] for s in near]}))
        elif per == "corner":                                  # a shot and the earlier ones that a question has laid beside it and written down (stillthere.py): when one of them is drawn anew, it is asked again
            at = {s["shot"]: self._shot_print(s) for s in S}
            beside = {s["shot"]: read(self.out / "corner" / f"{s['shot']}.json") for s in S}
            out = [Piece(s["shot"], [s["shot"]], sha(at[s["shot"]], [at.get(a) for a in beside[s["shot"]]]) if beside[s["shot"]] else at[s["shot"]], s["n"] / self.fps) for s in S]
        elif per == "sound":
            for name in dict.fromkeys(s["scene"] for s in S):
                mine = [s for s in S if s["scene"] == name]
                out.append(Piece(name, [s["shot"] for s in mine], sha([self._sound_print(s) for s in mine]), sum(s["n"] for s in mine) / self.fps))
        elif per == "mix":
            out = [Piece("film", [s["shot"] for s in S], sha([self._sound_print(s) for s in S]), sum(s["n"] for s in S) / self.fps)] if S else []
        elif per in ("cast", "place"):
            of = (lambda s: s["people"]) if per == "cast" else (lambda s: [s["place"]] if s["place"] else [])
            for k in dict.fromkeys(k for s in S for k in of(s)):
                mine = [s for s in S if k in of(s)]
                files = [self.home / "cast" / f"{k}.json"] if per == "cast" else [self.home / "places" / f"{k}{e}" for e in (".json", ".py")] + sorted((self.home / "places").glob(f"{k}.*.png"))
                out.append(Piece(k, [s["shot"] for s in mine], sha([self._content(f) for f in files]), sum(s["n"] for s in mine) / self.fps, {"who" if per == "cast" else "place": k}))
        else:
            raise Wrong(f"a piece is film, scene, shot, cut, person, take, cast, place, line, narrated, heard, said, corner, sound or mix, not {per!r}")
        if self.__dict__.pop("_new", False):
            write(self.out / "files.json", self._known)
        return [p for p in out if not want or want & set(p.shots)]

    # ---------------------------------------------------------------- pictures
    def pictures(self, wanted, wide=960):
        """{(shot, picture of the shot): BGR}. Ask for all you need of a shot at once: a shot is laid out only one time."""
        import cv2
        import numpy as np
        out, by = {}, {}
        for s, f in wanted:
            by.setdefault(str(s), set()).add(int(f))
        for name, F in by.items():
            n = self.shot(name)["n"]
            F = sorted({max(0, min(n - 1, f)) for f in F})
            if self.made:
                import skia as sk
                s = self.machine.shot(name)
                s.arrange(1.)
                for f in F:
                    im = s.picture(f, 1.)
                    a = np.array(im.toarray(colorType=sk.ColorType.kBGRA_8888_ColorType))[:, :, :3]
                    out[name, f] = cv2.resize(a, (wide, round(a.shape[0] * wide / a.shape[1])), interpolation=cv2.INTER_AREA) if a.shape[1] != wide else a
                s.forget()
            else:
                held = self._whole_shot(name, wide, n)
                if held is not None:
                    out.update({(name, f): held[f] for f in F if f in held})
                    continue
                a, step = self.shot(name)["first"], 90        # in short stretches: a long one would keep hundreds of pictures
                for k in range(0, len(F), step):
                    P = F[k:k + step]
                    pick = "+".join(f"eq(n\\,{f - P[0]})" for f in P)
                    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{max(0., (a + P[0] - .5) / self.fps):.5f}", "-i", str(self.movie), "-vf", f"select='{pick}',scale={wide}:-2:flags=area", "-fps_mode",
                                        "passthrough", "-frames:v", str(len(P)), "-f", "image2pipe", "-c:v", "bmp", "-"], capture_output=True).stdout
                    at = 0
                    for f in P:
                        size = int.from_bytes(r[at + 2:at + 6], "little") if r[at:at + 2] == b"BM" else 0
                        if size:
                            p = out[name, f] = cv2.imdecode(np.frombuffer(r[at:at + size], np.uint8), 1)
                            self.__dict__.setdefault("_size", {})[wide] = p.shape[1], p.shape[0]
                        at += size
        for s, f in wanted:                                    # asked beyond the end: the last one
            k = str(s), int(f)
            if k not in out and (near := [q for q in out if q[0] == k[0]]):
                out[k] = out[min(near, key=lambda q: abs(q[1] - k[1]))]
        return out

    def _whole_shot(self, name, wide, n):
        """Of a foreign film: whoever asks a second time for pictures of one shot in one size will ask again, for every moment of a face. Then the whole shot is read in one go and kept until another one is asked for: 3 thousandths
        of a second for a picture instead of 100, because the video program starts once and not for each of them. None: nobody has asked before, or it would be more than 250 MB."""
        import numpy as np
        asked, k = self.__dict__.setdefault("_asked", {}), (name, wide)
        asked[k] = asked.get(k, 0) + 1
        reel = self.__dict__.setdefault("_reel", {})
        if k in reel:
            return reel[k]
        w, h = self.__dict__.setdefault("_size", {}).get(wide, (0, 0))
        if asked[k] < 2 or n > 1200 or not h or n * w * h * 3 > 250e6:      # the size is that of a picture that was read alone: a film that a telephone has turned on its side is written down as wide as it is high
            return None
        a = self.shot(name)["first"]
        r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{max(0., (a - .5) / self.fps):.5f}", "-i", str(self.movie), "-vf", f"scale={w}:{h}:flags=area", "-fps_mode", "passthrough", "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
        if len(r) != n * w * h * 3:                            # the last shot of a film may be shorter than its table says
            return None
        for old in [q for q in reel if q[0] != name]:
            del reel[old]
        reel[k] = dict(enumerate(np.frombuffer(r, np.uint8).reshape(n, h, w, 3)))
        return reel[k]

    def joints(self):
        """joints.json of a foreign film: who.py writes it, or a program of your own. {"SHOT_PICTURE": {"NAME": {"box", "hair_top", "chin", "wears", "seen": front, side or back, "whole": are the feet in the picture?}}}; a program of your own adds
        "right" and "left" and the throat, as swarm.py describes them. The middle picture of every shot has to be in it, {} if nobody is there: what is missing the checkers read off a ruler."""
        if "_joints" not in self.__dict__:
            self._joints = {k: {w: {"hair_top": None, "chin": None, "wears": w, **q} for w, q in P.items()} for k, P in (read(self.home / "joints.json") or {}).items()}      # of somebody one may see a hand only
        return self._joints

    def limbs_known(self):
        """Has a program of the film written down where arms, hands or necks are? who.py reads only boxes and heads off a picture."""
        return not self.made and any(q.get(k) for v in self.joints().values() for q in v.values() for k in ("left", "right", "neck_l"))

    def people(self, shot, f):
        if not self.made:
            import who
            return {w: {"joints": j, "box": j.get("box"), "wears": j.get("wears", w)} for w, j in who.follow(self, str(shot), int(f)).items()}
        import swarm
        from night import film
        s, out = self.machine.shot(shot), {}
        s.arrange(1.)
        k = 1920 / self.machine.w

        def place(m, q):
            p = m.mapXY(float(q[0]), float(q[1]))
            return [round(float(p.x()) * k, 1), round(float(p.y()) * k, 1)]
        for p in s.persons:
            if isinstance(p, film.Taken) and p.there(f) and (q := swarm._joints_of(p, s, f, self.machine, place)) is not None:
                out[p.who] = {"joints": q[0], "box": q[1], "wears": swarm._wears(self.home, p.who)}
            elif not isinstance(p, film.Taken) and p.there(f) and "arms" in p.first[0].places:      # a drawing of your own that says where its arms are (c.arm)
                out[p.who] = self._told(p, s.camera.matrix(p.away, s.camera.u(f)), place)
        return out

    @staticmethod
    def _told(p, m, place):
        d = p.first[0]
        on, tall = p.matrix(d), d.head
        at = lambda v: place(m, (lambda q: (q.x(), q.y()))(on.mapXY(float(v[0]), float(v[1]))))
        def arm(q):
            if not q:
                return None
            way = q["wrist"] - q["elbow"]
            return {**{k: at(v) for k, v in q.items()}, "tips": at(q["wrist"] + way / (sum(way ** 2) ** .5 or 1) * .75 * tall)}
        A, b = d.places["arms"], d.box
        J = {"hair_top": at(d.places["head"]["crown"]), "chin": at(d.places["head"]["chin"]), **{k: arm(A.get(k)) for k in ("left", "right")}, "neck": {f"{k} shoulder": at(q["shoulder"]) for k, q in A.items() if q and k in ("left", "right")}}
        C = [at(v) for v in ((b.left(), b.top()), (b.right(), b.bottom()))]
        return {"joints": J, "box": [round(min(C[0][0], C[1][0])), round(C[0][1]), round(max(C[0][0], C[1][0])), round(C[1][1])], "wears": p.who, "others": {k: arm(v) for k, v in A.items() if k not in ("left", "right")}}


def card(file, pictures, across=0, tall=0, letters=None, gap=14, ground=(250, 250, 250)):
    """Pictures side by side on white, each with a small letter above it: what a checker opens. letters=[] leaves them away."""
    import cv2
    import numpy as np
    P = [cv2.resize(p, (max(2, round(p.shape[1] * tall / p.shape[0])), tall), interpolation=cv2.INTER_AREA) if tall else p for p in pictures]
    across = across or len(P)
    names = [chr(65 + i) for i in range(len(P))] if letters is None else list(letters)
    top = 30 if names else 0
    rows = [P[i:i + across] for i in range(0, len(P), across)]
    w = max(sum(p.shape[1] + gap for p in r) + gap for r in rows)
    h = sum(max(p.shape[0] for p in r) + top + gap for r in rows) + gap
    out, y, n = np.full((h, w, 3), ground, np.uint8), gap, 0
    for r in rows:
        x = gap
        for p in r:
            if n < len(names) and names[n]:
                cv2.putText(out, str(names[n]), (x + 2, y + 22), cv2.FONT_HERSHEY_SIMPLEX, .8, (20, 20, 20), 2, cv2.LINE_AA)
            out[y + top:y + top + p.shape[0], x:x + p.shape[1]] = p
            x, n = x + p.shape[1] + gap, n + 1
        y += max(p.shape[0] for p in r) + top + gap
    file = Path(file)
    file.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(file), out, [cv2.IMWRITE_JPEG_QUALITY, 90])
    return file


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1].startswith("-"):
        sys.exit(print(__doc__) or 2)
    try:
        m = Material(sys.argv[1])
        for per in ("film", "scene", "shot", "cut", "person", "take", "cast", "place"):
            P = m.pieces(per)
            print(f"{per:7}{len(P):5}   " + "  ".join(f"{p.key} {p.print[:6]}" for p in P[:6]) + (" ..." if len(P) > 6 else ""))
    except Wrong as e:
        sys.exit(print(f"CANNOT RUN: {e}") or 2)
