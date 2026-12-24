#!/usr/bin/env python3
"""An outside viewer: a model that can watch AND hear a film, and that knows nothing about it. How to use what it says: references/outside-viewer.md

  outside.py FILM.mp4 [SHOTS.csv] [--out FOLDER] [--seconds 30]      cuts the film at its shot borders into pieces of about half a minute, each in a folder of its own with a prompt.txt. Sends nothing
  outside.py ab A.mp4 B.mp4 [SHOTS.csv] [--out FOLDER]               two versions of one film: every piece twice, with the order swapped. Sends nothing
  outside.py ask FOLDER [--who NAME] [--settings critics.json]       says what would go to which company, and sends nothing
  outside.py ask FOLDER --send                                       sends it: PIECES OF THE FILM LEAVE THIS COMPUTER. Only with the yes of the client. Call it again for what is still missing
  outside.py page FOLDER                                             all answers on one page, outside.html, sorted by second; of two versions only what was said in both orders

Who can be asked stands in critics.json (reading.py critics init): the critics with "clip" among their views. Nobody there? Give film.mp4 and prompt.txt of each folder
by hand to a model that can watch and hear, and save its answer beside them as answer.txt. Then: outside.py page FOLDER.
Without SHOTS.csv the cuts are looked for. Ends with 0 = done, 1 = answers are missing or something to look at, 2 = it could not run.
"""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import argparse
import html
import json
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import critics as cr

fc = cr.fc
TEXTS = Path(__file__).resolve().parent.parent / "assets" / "templates"
WIDE = 960                                                     # how wide the pieces are
STILL, ROUND = 1., 1.5                                         # seconds without a change that the meter calls frozen; how far beside it the viewer may point
FROZEN = re.compile(r"froz|freez|still image|static|motionless|no movement|nothing moves|does not move|doesn't move|stands? still|slide ?show", re.I)
LEAVES = "PIECES OF THE FILM LEAVE THIS COMPUTER when they are sent, also when you put them into an app by hand. Ask the client which company may see them."
COLUMNS = {"one": ["second", "sense", "fault", "grade"], "ab": ["question", "better", "second", "fault"]}


# ------------------------------------------------------------------ the pieces
def borders(shots, fps, seconds):
    """[(first, stop, names)]: whole shots, together as near to so many seconds as they can be. A long shot stays whole."""
    out = []
    for a, b, name in shots:
        if out and b - out[-1][0] <= seconds * fps * 1.25 and abs(b - out[-1][0] - seconds * fps) <= abs(a - out[-1][0] - seconds * fps):
            out[-1][1:] = b, out[-1][2] + [name]
        else:
            out.append([a, b, [name]])
    if len(out) > 1 and out[-1][1] - out[-1][0] < seconds * fps / 2:      # a short rest belongs to the piece before it
        a, b, names = out.pop()
        out[-1][1:] = b, out[-1][2] + names
    return out


def look(film, listed):
    """The shots, and the seconds in which nothing moves (the meter)."""
    src, H, T = fc.Source(film), fc.Holds(), []
    if src.kind != "movie":
        fc.stop("this needs a movie with sound, not a folder of pictures.")
    for _, im in src.read(480):
        H.feed(len(T), im)
        T.append(fc.thumb(im))
    if not T:
        fc.stop(f"not one picture could be read from '{src.path.name}'.")
    if listed:
        shots = fc.read_shots(listed, src)
    else:
        cuts = [i for i, sure in fc.find_cuts(T) if sure]
        shots = [(a, b, str(k + 1)) for k, (a, b) in enumerate(zip([0, *cuts], [*cuts, len(T)]))]
    fps = float(src.fps)
    return src, shots, [[a / fps, b / fps] for a, b in H.runs if (b - a) / fps >= STILL]


def cut(src, a, b, file):
    fps = float(src.fps)
    file.parent.mkdir(parents=True, exist_ok=True)
    r = fc.run([fc.FF, "-nostdin", "-v", "error", "-y", "-ss", f"{max(0, a - .5) / fps if a else 0:.6f}", "-i", src.path, "-t", f"{(b - a) / fps:.6f}", "-map", "0:v:0", "-map", "0:a:0?",
                "-vf", f"scale='min({WIDE},iw)':-2,setpts=PTS-STARTPTS", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-threads", "2", "-movflags", "+faststart", file], text=True)
    if r.returncode or not file.is_file():
        fc.stop(f"a piece of '{src.path.name}' could not be written. {fc.last(r.stderr)}")


def heard(src):
    return any(s["codec_type"] == "audio" for s in src.info["streams"])


def empty(D):
    if (D / "outside.json").exists() or D.exists() and any(D.iterdir()):
        fc.stop(f"the folder '{D}' is not empty. I never write over older answers: take another one with --out.")
    D.mkdir(parents=True, exist_ok=True)


def prompt(kind, seconds):
    return (TEXTS / ("task-outside.txt" if kind == "one" else "task-outside-ab.txt")).read_text(encoding="utf-8").replace("[LENGTH]", f"{seconds:.0f}")


def told(D, P):
    (D / "outside.json").write_text(json.dumps(P, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"OK {len(P['pieces'])} folders in {D / 'pieces'}, each with its film and its prompt.txt. Nothing was sent.")
    print(f"   With a critic from critics.json: outside.py ask {D}   By hand: give the film and prompt.txt of each folder to a model that can watch and hear, a new conversation for each, and save the answer beside them as answer.txt")
    print(f"   Then: outside.py page {D}\n   {LEAVES}")
    return 0


def one(o):
    if len(o.files) > 2:
        fc.stop("one film and, if you like, its list of shots. For two versions: outside.py ab A.mp4 B.mp4")
    film = Path(o.files[0])
    D = Path(o.out or f"{film.stem}-outside")
    src, shots, still = look(film, o.files[1] if len(o.files) > 1 else None)
    empty(D)
    if not heard(src):
        print("LOOK this film has no sound, and sound is what an outside viewer is best at")
    P = dict(kind="one", film=film.name, still=still, pieces=[])
    for k, (a, b, names) in enumerate(borders(shots, float(src.fps), o.seconds), 1):
        n = f"{k:02d}"
        cut(src, a, b, D / "pieces" / n / "film.mp4")
        (D / "pieces" / n / "prompt.txt").write_text(prompt("one", (b - a) / float(src.fps)), encoding="utf-8")
        P["pieces"].append(dict(name=n, start=a / float(src.fps), length=(b - a) / float(src.fps), shots=names, begins=[s[0] / float(src.fps) for s in shots if s[2] in names and a <= s[0] < b], files=["film.mp4"]))
    return told(D, P)


def ab(o):
    if len(o.files) not in (2, 3):
        fc.stop("ab needs: A.mp4 B.mp4 [SHOTS.csv]")
    A, B = map(Path, o.files[:2])
    src, shots, _ = look(A, o.files[2] if len(o.files) > 2 else None)
    other = fc.Source(B)
    if other.kind != "movie" or abs(other.count / float(other.fps) - src.count / float(src.fps)) > .5:
        fc.stop("the two versions are not equally long, so the same second is another place. Cut the same scene out of both, then compare these.")
    D = Path(o.out or f"{A.stem}-or-{B.stem}")
    empty(D)
    P, fps = dict(kind="ab", film=A.name, other=B.name, pieces=[]), float(src.fps)
    for k, (a, b, names) in enumerate(borders(shots, fps, o.seconds), 1):
        x, y = D / "pieces" / f"{k:02d}-first", D / "pieces" / f"{k:02d}-swapped"
        at = a / fps * float(other.fps), b / fps * float(other.fps)
        cut(src, a, b, x / "a.mp4")
        cut(other, *map(round, at), x / "b.mp4")
        y.mkdir(parents=True)
        (y / "a.mp4").write_bytes((x / "b.mp4").read_bytes())
        (y / "b.mp4").write_bytes((x / "a.mp4").read_bytes())
        for d, real in (x, {"a": "A", "b": "B"}), (y, {"a": "B", "b": "A"}):
            (d / "prompt.txt").write_text(prompt("ab", (b - a) / fps), encoding="utf-8")
            P["pieces"].append(dict(name=d.name, piece=k, start=a / fps, length=(b - a) / fps, shots=names, files=["a.mp4", "b.mp4"], real=real))
    return told(D, P)


def load(folder):
    D = Path(folder).resolve()
    if not (D / "outside.json").is_file():
        fc.stop(f"'{folder}' was not made by outside.py.")
    return D, json.loads((D / "outside.json").read_text(encoding="utf-8"))


def answer(D, P, q):
    """The rows of one answer, or an empty list."""
    f = D / "pieces" / q["name"] / "answer.txt"
    if not f.is_file():
        return []
    rows = cr.table(f.read_text(encoding="utf-8", errors="replace"), COLUMNS[P["kind"]])
    for r in rows:                                             # 12.5, 12,5 s, 0:12.5
        m = re.search(r"(?:(\d+):)?(\d+(?:\.\d+)?)", r["second"])
        r["at"] = 60 * int(m[1] or 0) + float(m[2]) if m else None
    return rows


# ------------------------------------------------------------------ narrow questions for the ear (cards.py)
def listener(home):
    """(critic, "") or (None, why not). Nothing goes to anybody of whom about.json does not say who allowed it."""
    about = json.loads((Path(home) / "about.json").read_text(encoding="utf-8")).get("ears") or {}
    if not about.get("who") or len(str(about.get("yes", "")).split()) < 3:
        return None, 'nobody may have the sounds of this film. If the client agrees, write into about.json "ears": {"who": "gemini", "yes": "who allowed it, and when"}'
    f = next((d / "critics.json" for d in (Path(home), *Path(home).parents) if (d / "critics.json").is_file()), None)
    if f is None:
        return None, "there is no critics.json (reading.py critics init)"
    c = next((c for c in cr.settings(str(f))[0]["critics"] if c["name"] == about["who"]), None)
    if c is None or "clip" not in c["views"] or c["how"] != "command" or not cr.usable(c):
        return None, f"{about['who']} is not on in critics.json, cannot listen, or has no quota now"
    return c, ""


SIGNALS = ("whistle", "knocking", "hum", "hiss")               # none of them stands in a transcript
TRIES = 3                                                      # so often a sound is sent again to somebody who did not hear it


def signal(name):
    """Which signal goes in front of this sound, and what it sounds like. Whoever names it has heard the file."""
    import numpy as np
    k, t = sum(map(ord, name)) % 4, np.arange(int(1.3 * 48000)) / 48000
    r = np.random.default_rng(1).standard_normal(len(t))
    y = (np.sin(2 * np.pi * np.cumsum(900 + 700 * t) / 48000), sum(np.where((t > a) & (t < a + .12), r * np.exp(-(t - a) * 60), 0) for a in (.05, .35, .65, .95)), np.sin(2 * np.pi * 110 * t) + .5 * np.sin(2 * np.pi * 220 * t), r * .6)[k]
    return SIGNALS[k], y / abs(y).max() * .35


def as_clip(sound, folder, least=9.):
    """A sound as a video with a test picture: first a signal, then the sound, repeated until it is long enough. Measured with one maker's model: of a .wav and of clips under about four seconds it got a transcript and heard nothing, of others only
    sometimes; that is why the signal is there. The same eight sentences, said again and again, it heard: a man or a woman, 8 of 8."""
    import wave

    import numpy as np
    out, w = Path(folder) / f"{Path(sound).stem}.mp4", Path(folder) / f"{Path(sound).stem}.wav"
    raw = subprocess.run([fc.FF, "-nostdin", "-v", "error", "-i", str(sound), "-f", "f32le", "-ac", "2", "-ar", "48000", "-"], capture_output=True, check=True).stdout
    y, pause = np.frombuffer(raw, "<f4").reshape(-1, 2), np.zeros((48000, 2), "f4")
    turns = max(1, int(-(-least * 48000 // (len(y) + 48000))))
    y = np.concatenate([np.repeat(signal(out.stem)[1].astype("f4")[:, None], 2, 1), pause[:24000], *[x for _ in range(turns) for x in (y, pause)]])
    with wave.open(str(w), "wb") as h:
        h.setnchannels(2), h.setsampwidth(2), h.setframerate(48000), h.writeframes((np.clip(y, -1, 1) * 32767).astype("<i2").tobytes())
    subprocess.run([fc.FF, "-nostdin", "-v", "error", "-y", "-i", str(w), "-f", "lavfi", "-i", "testsrc2=s=640x360:r=12", "-map", "1:v", "-map", "0:a", "-shortest", "-c:v", "libx264", "-preset", "fast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", str(out)], check=True)
    w.unlink()
    return out


def listen(home, d, left):
    """Sends pages of questions with their sounds, one after the other, and writes the answers where cards.py looks for them. An answer counts only if it names the signal in front of the sound."""
    c, why = listener(home)
    if c is None:
        print(f"   nothing was sent: {why}")
        return 1
    print(f"   {len(left)} pages with {sum(len(q) for _, q in left)} sounds go to {c['maker']} ({c['name']})", flush=True)
    bad = 0
    for name, cards in left:
        w = d / "ears" / name
        w.mkdir(parents=True, exist_ok=True)
        page, clips, got = (d / "ears" / f"{name}.md").read_text(encoding="utf-8"), {}, {}
        for q in cards:
            clips[q["id"]] = as_clip(q["file"], w)
            page = page.replace(str(q["file"]), clips[q["id"]].name).replace(Path(q["file"]).name, clips[q["id"]].name)
        head, *lines = re.split(r"\n(?=- )", page.partition("## Files")[2])
        for turn in range(TRIES):
            open_ = [q["id"] for q in cards if q["id"] not in got]
            if not open_:
                break
            (w / "sent.txt").write_text(f"The files lie in the folder you are in. Each one is a video with a test picture: only its SOUND matters. It begins with a signal: {', '.join(SIGNALS[:-1])} or {SIGNALS[-1]}. Then comes the sound itself, a short one several times "
                                        "with a second of silence between. Open each file by itself with your read_file tool and VideoOptions ContentLayers audio, and listen. Begin what you hear with the one word for the signal: it proves that you heard the file, for no transcript contains it. "
                                        "You did not hear the signal? Then open the file once more; still nothing: write \"nothing\" in its place. The signal does not belong to what is asked. Open nothing else, change no file.\n\n"
                                        + page.partition("## Files")[0] + "## Files" + head + "".join("\n" + x for x in lines if x[2:].partition(":")[0] in open_) + "\n", encoding="utf-8")
            text, why = cr.call(c, w / "sent.txt", [clips[k] for k in open_], w, w / "raw.txt", 60 * c.get("minutes", 10))
            m = re.search(r"\{.*\}", text, re.S)
            try:
                a = json.loads(m[0]) if m else {}
            except ValueError:
                a = {}
            for k in open_:
                v = a.get(k) if isinstance(a, dict) else None
                if isinstance(v, list) and len(v) > 1 and str(v[0]).lower().lstrip(' "a').startswith(signal(clips[k].stem)[0][:4]):
                    got[k] = [re.sub(r"^\W*\w+\W*", "", str(v[0])) or str(v[0]), *v[1:]]
            if cr.REFUSED.search(f"{why} {text[-3000:]}"):
                break
        if got:
            (d / "answers" / f"{name}.json").write_text(json.dumps(got), encoding="utf-8")
        if len(got) < len(cards):
            bad += 1
            print(f"   {name}: {len(cards) - len(got)} of {len(cards)} sounds were not heard" + (f". {why}" if why else ""))
    return int(bool(bad))


# ------------------------------------------------------------------ asking
def ask(o):
    D, P = load(o.files[0])
    s, path = cr.settings(o.settings)
    able = {c["name"]: c for c in s["critics"] if "clip" in c["views"]}
    order = [n for n in dict.fromkeys([*s.get("who", {}).get("clip", []), *able]) if n in able]
    c = able.get(o.who) if o.who else next((able[n] for n in order if cr.usable(able[n]) and able[n]["how"] == "command"), None)
    if c is None or c["how"] != "command" or not cr.usable(c):
        why = f"{o.who} has no quota until {cr.refused(c)}" if c and cr.refused(c) else f"'{o.who}' is not on, or is no program that can watch a clip" if o.who else "no critic that is on in critics.json can watch a clip"
        fc.stop(f"{why}. Do it by hand: film and prompt.txt of each folder in '{D / 'pieces'}' to a model that can watch and hear, the answer beside them as answer.txt. {LEAVES}")
    open_ = [q for q in P["pieces"] if not answer(D, P, q)]
    size = sum((D / "pieces" / q["name"] / f).stat().st_size for q in open_ for f in q["files"]) / 1e6
    if not open_:
        print(f"OK all {len(P['pieces'])} have an answer. outside.py page {o.files[0]}")
        return 0
    if not o.send:
        print(f"LOOK nothing was sent. With --send {len(open_)} pieces, {size:.0f} MB with picture and sound, go to {c['maker']} ({c['name']}). {LEAVES}")
        return 1
    print(f"{len(open_)} pieces, {size:.0f} MB, go to {c['maker']} ({c['name']})", flush=True)
    bad, empty_ = {}, []

    def go(q):
        if empty_:
            bad[q["name"]] = "not asked, no quota left"
            return
        d = D / "pieces" / q["name"]
        page, out = d / "sent.txt", d / "raw.txt"
        page.write_text((c.get("say", "") + " The films: " + ", ".join(q["files"]) + ". Listen to their sound as well. Open nothing else, ask nobody, change no file.\n\n").lstrip() + (d / "prompt.txt").read_text(encoding="utf-8"), encoding="utf-8")
        text, why = cr.call(c, page, [d / f for f in q["files"]], d, out, 60 * c.get("minutes", 10))
        out.write_text(text or why, encoding="utf-8")
        if cr.table(text, COLUMNS[P["kind"]]):
            (d / "answer.txt").write_text(text, encoding="utf-8")
            return
        said = f"{why} {text[-3000:]}"
        if cr.REFUSED.search(said):
            until, _ = cr.reset_time(said)
            empty_.append(f"{until:%Y-%m-%d %H:%M}")
        bad[q["name"]] = f"no quota until {empty_[0]}" if empty_ else why or "no table in its answer, see raw.txt"
    with ThreadPoolExecutor(max(1, c.get("at_once", 1))) as pool:
        list(pool.map(go, open_))
    if empty_:
        cr.note(path, {c["name"]: {"no_quota_until": empty_[0]}})
    for n, why in sorted(bad.items()):
        print(f"LOOK {n}: {why}")
    print(f"{'LOOK' if bad else 'OK'} {len(open_) - len(bad)} of {len(open_)} answered. Then: outside.py page {o.files[0]}")
    return int(bool(bad))


# ------------------------------------------------------------------ the page
CSS = "body{font:16px/1.45 system-ui,sans-serif;max-width:64rem;margin:2rem auto;padding:0 1rem;color:#222;background:#fff}table{border-collapse:collapse;width:100%}td,th{text-align:left;vertical-align:top;padding:.4rem .6rem;border-bottom:1px solid #ddd}.sound{background:#eef5ff}.no{color:#888}"
clock = lambda t: f"{int(t // 60)}:{t % 60:04.1f}"
cell = lambda t: f"<td>{html.escape(str(t))}</td>"


def written(D, title, notes, head, rows):
    f = D / "outside.html"
    f.write_text(f"<!doctype html><html lang='en'><meta charset='utf-8'><meta name='viewport' content='width=device-width'><title>{html.escape(title)}</title><style>{CSS}</style><h1>{html.escape(title)}</h1>"
                 + "".join(f"<p>{html.escape(t)}</p>" for t in [*notes, LEAVES]) + "<table><tr>" + "".join(f"<th>{html.escape(t)}</th>" for t in head) + "</tr>" + "".join(rows) + "</table></html>", encoding="utf-8")
    return f


def verdict(P, r, at):
    """What to do with one remark."""
    if r["sense"].lower().startswith("s"):
        return "believe it, then measure it: night.py hear"
    if FROZEN.search(r["fault"]):
        return "the meter agrees: nothing moves here" if any(a - ROUND <= at <= b + ROUND for a, b in P["still"]) else "the meter says no: something moves here"
    return "look at it before you believe it"


def page(o):
    D, P = load(o.files[0])
    A = {q["name"]: answer(D, P, q) for q in P["pieces"]}
    lost = [n for n, v in A.items() if not v]
    if len(lost) == len(A):
        fc.stop("there is no answer yet. The answer of each piece belongs beside its film, as answer.txt.")
    notes = [f"No answer yet for: {', '.join(lost)}."] if lost else []
    if P["kind"] == "ab":
        return both(D, P, A, notes, lost)
    rows, without = [], 0
    for q in P["pieces"]:
        for r in A[q["name"]]:
            if r["fault"].strip(' ".').lower() in ("", "nothing", "none") or r["grade"].strip() == "0":
                continue
            if r["at"] is None or r["at"] > q["length"] + 1:
                without += 1
                continue
            at = q["start"] + r["at"]
            shot = next((n for n, a in reversed(list(zip(q["shots"], q["begins"]))) if a <= at + 1e-6), q["shots"][0])
            rows.append((at, q, shot, r, verdict(P, r, at)))
    rows.sort(key=lambda t: t[0])
    if without:
        notes.append(f"{without} remarks had no second in their piece and were left out.")
    notes.insert(0, "Believe what he says about the sound. He sees about one picture a second, so check every remark about the picture by looking. \"Frozen\" counts only if the meter agrees.")
    line = lambda at, q, shot, r, v: f"<tr class='{'sound' if r['sense'].lower().startswith('s') else ''}{' no' if v.startswith('the meter says no') else ''}'><td><a href='pieces/{q['name']}/film.mp4#t={max(0, r['at'] - 1.5):.1f}'>{clock(at)}</a></td>" + cell(shot) + cell(r["sense"]) + cell(r["fault"]) + cell(r["grade"]) + cell(v) + "</tr>"
    f = written(D, f"What an outside viewer says about {P['film']}", notes, ["second", "shot", "sense", "what", "grade", "what to do"], [line(*t) for t in rows])
    n = sum(t[3]["sense"].lower().startswith("s") for t in rows)
    print(f"{'LOOK' if rows or lost else 'OK'} {n} remarks about the sound, {len(rows) - n} about the picture: {f}" + (f"\n   {notes[-1] if without else notes[1]}" if lost or without else ""))
    return int(bool(rows or lost))


def both(D, P, A, notes, lost):
    """Two versions: only what he says in both orders counts."""
    rows, tally, first, asked = [], {}, 0, 0
    title = {"A": P["film"], "B": P["other"] if P["other"] != P["film"] else P["other"] + " (the second one)", "same": "equal"}
    for k in sorted({q["piece"] for q in P["pieces"]}):
        pair, votes = [q for q in P["pieces"] if q["piece"] == k], {}
        for q in pair:
            for r in A[q["name"]]:
                x, w = r["question"].strip().lower(), r["better"].strip().lower()
                if x in ("picture", "sound", "whole") and w in ("a", "b", "same"):
                    votes.setdefault(x, {})[q["name"]] = q["real"].get(w, "same"), r["fault"]
                    asked, first = asked + (w != "same"), first + (w == "a")
        for x in ("picture", "sound", "whole"):
            v = list(votes.get(x, {}).values())
            who = v[0][0] if len(v) == 2 and v[0][0] == v[1][0] else None
            said = title[who] if who else "asked only once" if len(v) < 2 else "does not count: he changed his mind with the order"
            tally.setdefault(x, []).append(who)
            rows.append(f"<tr class='{'sound' if x == 'sound' else ''}{'' if who else ' no'}'><td>{clock(pair[0]['start'])}</td>" + cell(", ".join(pair[0]["shots"])) + cell(x) + cell(said) + cell(" / ".join(t for _, t in v)) + "</tr>")
    notes[:0] = ["Every piece was shown twice, with the order swapped. Only what he said in both orders counts.", f"He chose the file called \"a\" {first} times out of {asked}. Half would be fair."]
    total = [f"{x}: " + ", ".join(f"{title[w]} {v.count(w)}" for w in ("A", "B", "same") if w in v) + (", " if any(v) else "") + f"undecided {v.count(None)}" for x, v in tally.items()]
    f = written(D, f"{title['A']} or {title['B']}?", notes + total, ["from", "shots", "question", "better", "why"], rows)
    print(f"{'LOOK' if lost else 'OK'} {f}\n   " + "\n   ".join(notes[1:] + total))
    return int(bool(lost))


def main(argv):
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(__doc__)
        return 0 if argv else 2
    todo = dict(ab=ab, ask=ask, page=page)
    p = argparse.ArgumentParser(prog="outside.py", usage=__doc__)
    p.add_argument("files", nargs="+")
    p.add_argument("--out")
    p.add_argument("--seconds", type=float, default=30.)
    p.add_argument("--who")
    p.add_argument("--settings")
    p.add_argument("--send", action="store_true")
    o = p.parse_args(argv[1:] if argv[0] in todo else argv)
    return todo.get(argv[0], one)(o)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
