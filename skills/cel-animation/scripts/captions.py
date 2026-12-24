#!/usr/bin/env python3
"""Captions: what is said in a film of the film machine, as a file for a player, a video site, the review page, and for readers who get the film as pictures.

    captions.py FILM OUT.srt               every line of film.json at its time. OUT.vtt: the same for web pages
    captions.py FILM OUT.csv               one row for every word: first,stop,text in pictures. For filmcheck.py first and accents
      --shots 12 20                        only shot 12 to 20, counted from the first of them: for a scene that was printed alone
      --names                              says who speaks whenever that changes. ANN: Is anybody there?
      --wide 42 --rows 2                   letters in a row, rows in a caption

FILM is the folder with film.json, or a film.json that lies somewhere else: the recordings are beside it, in sounds.
The words come from "says", so correct a wrong word there. Their times come from the words.json beside the recordings (recordings.py measures them). A line without measured words is spread
evenly over its recording, and one without a recording over the time its letters usually take.

A caption breaks where the sentence breathes: behind a full stop, a comma, or in a pause. It begins with its first word, stays a moment after its last one, and is gone before the next.
LOOK (ends with 1) names what nobody can read in that time, and places where two people speak at once: there the captions take turns.
It does not know noises or songs. Somebody who cannot hear needs them too: write them into the .srt by hand, [a knock]."""
import argparse, csv, difflib, json, math, re, sys, wave
from pathlib import Path
FAST = 20                                                             # letters a second that a practised reader follows; professional captions stay under 17 to 20
LETTERS = 15                                                          # letters a second somebody says, when there is no recording
STAY, LEAST = .35, 1.                                                 # seconds: so long after the last word, and so long at least, if there is room


class Wrong(Exception): pass


def plain(w): return re.sub(r"[\W_]", "", w.lower())


def words_of(text, known, long):
    """[(from, to, word)] in seconds inside the recording. The words as they are written, the times as they were measured: a number that is written 534 and spoken in five words finds its place between its neighbours."""
    said = text.split(); n = len(said)
    if not n: return []
    at = [None] * n
    if known:
        A, B = [plain(w) for w in said], [plain(str(q[0])) for q in known]
        for i, j, k in difflib.SequenceMatcher(None, A, B, autojunk=False).get_matching_blocks():
            for d in range(k): at[i + d] = float(known[j + d][1]), float(known[j + d][2])
        first, last = float(known[0][1]), float(known[-1][2])
    else: first, last = 0., long
    i = 0
    while i < n:                                                      # a run of words without a time: evenly between those that have one, by their length
        if at[i]: i += 1; continue
        j = i
        while j < n and not at[j]: j += 1
        a, z = at[i - 1][1] if i else first, at[j][0] if j < n else last; z = max(z, a + .02 * (j - i)); parts = [len(w) + 1 for w in said[i:j]]; t = a
        for k, p in zip(range(i, j), parts): e = t + (z - a) * p / sum(parts); at[k] = t, e; t = e
        i = j
    return [(a, z, w) for (a, z), w in zip(at, said)]


def lines(film, shots=None):
    """[(who, [(from, to, word)])] in seconds of the film, in the order in which they are said."""
    f = Path(film); f = f / "film.json" if f.is_dir() else f
    if not f.is_file(): raise Wrong(f"there is no {f}")
    F = json.loads(f.read_text(encoding="utf-8")); fps = F.get("fps", 24); sounds = f.parent / "sounds"; known = {}
    for q in sorted(sounds.rglob("words.json"), key=lambda p: (-len(p.parts), str(p))):      # the folder that is nearest to sounds wins: spare takes lie deeper
        for k, v in json.loads(q.read_text(encoding="utf-8")).items():
            if isinstance(v, list): known[str(q.parent.relative_to(sounds) / k)] = known[k] = v
    names = [str(s.get("shot", i + 1)) for i, s in enumerate(F["shots"])]
    for s in shots or ():
        if s not in names: raise Wrong(f"there is no shot {s}. There are: {', '.join(names)}")
    a, z = (names.index(shots[0]), names.index(shots[-1]) + 1) if shots else (0, len(names)); start = [sum(s["frames"] for s in F["shots"][:i]) for i in range(len(names) + 1)]; out = []
    for i, s in enumerate(F["shots"][:z]):
        for q in s.get("says", ()):
            wav = sounds / q["file"] if q.get("file") else None; key = str(Path(q["file"]).with_suffix("")) if q.get("file") else None
            if wav and wav.is_file() and wav.suffix.lower() == ".wav":
                with wave.open(str(wav)) as w: long = w.getnframes() / w.getframerate()
            else: long = len(q["says"]) / LETTERS
            told = known.get(key) or known.get(Path(key).name) if key else None; t = (start[i] + q.get("at", 0) - start[a]) / fps; W = [(t + x, t + y, w) for x, y, w in words_of(q["says"], told, long)]
            W = [w for w in W if w[1] > 0 and w[0] < (start[z] - start[a]) / fps]
            if W: out.append((q["who"], W))
    return sorted(out, key=lambda q: q[1][0][0]), fps, (start[z] - start[a]) / fps


def rows_of(text, wide, most):
    """The caption in at most so many rows, about equally long, broken behind a comma if there is one near the middle. None if it does not fit."""
    if len(text) <= wide: return [text]
    w = text.split(); best = None
    if most < 2: return None
    for i in range(1, len(w)):
        a, rest = " ".join(w[:i]), rows_of(" ".join(w[i:]), wide, most - 1)
        if len(a) <= wide and rest:
            cost = max(len(a), *map(len, rest)) - min(len(a), *map(len, rest)) - 8 * (a[-1] in ".,;:!?")
            if best is None or cost < best[0]: best = cost, [a, *rest]
    return best and best[1]


def cut(W, wide, most):
    """The words of a line in captions: the cheapest way to cut it. A cut costs little behind a full stop or in a pause, more behind a comma, much inside a phrase."""
    n = len(W); best = [(0., 0)] + [(math.inf, 0)] * n
    for j in range(1, n + 1):
        w = W[j - 1][2].rstrip("\"'”’)"); pause = W[j][0] - W[j - 1][1] if j < n else 9.
        edge = 0. if j == n else max(0., (.5 if w[-1:] in ".!?…" else 3. if w[-1:] in ",;:" else 6.) - 6. * max(0., pause - .1))
        for i in range(j - 1, -1, -1):
            text = " ".join(q[2] for q in W[i:j])
            if len(text) > wide * most: break
            if rows_of(text, wide, most) is None: continue
            long = W[j - 1][1] - W[i][0]; cost = best[i][0] + 1. + edge + 4. * max(0., 1. - long) + 2. * max(0., long - 6.) + 1.5 * (len(text) / wide / most) ** 2      # each caption costs something, one that only flashes costs more, and two equal ones are cheaper than a long and a short one
            if cost < best[j][0]: best[j] = cost, i
        if best[j][0] == math.inf: best[j] = best[j - 1][0] + 20., j - 1      # one word that is longer than a row
    out, j = [], n
    while j: i = best[j][1]; out.insert(0, W[i:j]); j = i
    return out


def captions(L, long, wide=42, most=2, names=False):
    """[(from, to, [rows])] and what somebody has to look at"""
    C, told, last = [], [], None
    for who, W in L:
        for k, q in enumerate(cut(W, wide - (len(who) + 2) * names, most)):
            text = " ".join(w for *_, w in q); text = f"{who.upper()}: {text}" if names and not k and who != last else text; C.append([q[0][0], q[-1][1], text, who]); last = who
    C.sort(key=lambda c: c[0])
    for a, b in zip(C, C[1:]):
        if b[0] < a[1] - .1 and b[3] != a[3]: told.append(f"{clock(b[0])}  {a[3]} and {b[3]} speak at once: {b[2]!r}")
    for i, c in enumerate(C):
        end = C[i + 1][0] if i + 1 < len(C) else long; c[1] = min(max(c[1] + STAY, c[0] + LEAST), max(end - .04, c[0] + .2), long)
        speed = len(c[2]) / (c[1] - c[0])
        if speed > FAST: told.append(f"{clock(c[0])}  {speed:.0f} letters a second: {c[2]!r}")
    return [(a, z, rows_of(t, wide, most) or [t]) for a, z, t, _ in C], told


def clock(t, comma="."):
    ms = max(0, round(t * 1000)); return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d}{comma}{ms % 1000:03d}"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, usage="captions.py FILM OUT.srt|OUT.vtt|OUT.csv [--shots FIRST LAST] [--names] [--wide 42] [--rows 2]")
    p.add_argument("film"); p.add_argument("out"); p.add_argument("--shots", nargs="+"); p.add_argument("--names", action="store_true"); p.add_argument("--wide", type=int, default=42); p.add_argument("--rows", type=int, default=2)
    a = p.parse_args(argv); out = Path(a.out); kind = out.suffix.lower()
    if kind not in (".srt", ".vtt", ".csv"): raise Wrong(f"{a.out!r} should end in .srt, .vtt or .csv")
    L, fps, long = lines(a.film, a.shots)
    if not L: raise Wrong("nobody says anything there")
    out.parent.mkdir(parents=True, exist_ok=True); told = []
    if kind == ".csv":
        W = sorted((w for _, q in L for w in q), key=lambda w: w[0])
        with open(out, "w", newline="", encoding="utf-8") as h: csv.writer(h).writerows([("first", "stop", "text"), *((max(0, round(x * fps)), max(round(x * fps) + 1, round(y * fps)), w) for x, y, w in W)])
        print(f"OK {len(W)} words of {len(L)} lines: {out}"); return 0
    C, told = captions(L, long, a.wide, a.rows, a.names); mark = "," if kind == ".srt" else "."
    out.write_text("WEBVTT\n\n" * (kind == ".vtt") + "\n".join(f"{i + 1}\n{clock(x, mark)} --> {clock(y, mark)}\n" + "\n".join(r) + "\n" for i, (x, y, r) in enumerate(C)), encoding="utf-8")
    print(f"{'LOOK' if told else 'OK'} {len(C)} captions for {len(L)} lines: {out}", *told, sep="\n  "); return int(bool(told))


if __name__ == "__main__":
    try: raise SystemExit(main())
    except (Wrong, OSError, KeyError, ValueError) as e: print(f"CANNOT RUN: {type(e).__name__ + ': ' if isinstance(e, (KeyError, ValueError)) else ''}{e}"); raise SystemExit(2)
