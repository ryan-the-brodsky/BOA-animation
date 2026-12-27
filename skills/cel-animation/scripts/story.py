#!/usr/bin/env python3
"""The story as cards: one for each shot, with its picture, what one sees, who speaks and why we look there, and a decision under each. For a person who wants to watch over a film before it is drawn, or while it is repaired.
Nobody has to: a round of the line never waits for an answer, but it reads the answers that are there (gate "client").

    story.py desk FILM [SCENE ...]        opens the cards on this computer. Every answer is saved at once in FILM/story/decisions.json. Ends with "I am done", or after an hour without anybody
    story.py page FILM [SCENE ...]        the same as a page to publish: the folder FILM/story. It gives the answers back as text
    story.py say FILM SHOT good|change|out|- "WORDS"      what somebody has said in the chat, or on the published page, about a shot or about "scene NAME"
    story.py decided FILM                 what was decided, as orders

The picture is what the film machine shows today: grey stand-ins at the beginning, later the drawings. Is the whole film printed (night.py print), every card can play its shot. Works for any film (about.json with "movie").
Ends with 0 = nothing to do, 1 = something is to be changed, 2 = CANNOT RUN."""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import desk as table
from desk import text as e
import board
import wait_turn
from material import Material, Wrong, read, sha, write

CHOICES = {"good": "Good", "change": "Change it", "out": "Leave it out"}
SCENE = {"good": "The scene is right", "change": "Change the scene"}
WIDE, MOST, LATER = 640, 5, 10                                  # width of a picture; pictures of a shot at most; so many pictures after it has begun one sees what an event is


def called(scene):
    """1-lamp-room -> Scene 1: Lamp room"""
    n, _, w = scene.partition("-")
    return f"Scene {n}: {w[:1].upper()}{w[1:].replace('-', ' ')}" if n.isdigit() and w else scene


def folder(M):
    d = M.home / "story"
    d.mkdir(exist_ok=True)
    return d


def stamp(M, s):
    """What somebody decided about: the storyboard of this shot, not its drawings. Changes with every change of the plan, and stays while the shot is drawn."""
    if not M.made:
        return s["print"]
    for f, b in M.boards():
        if f.stem == s["scene"]:
            for q in b.get("shots", ()):
                if q["first"] == s.get("begins at") and q.get("setup") == s["setup"]:
                    bare = lambda x: {k: v for k, v in x.items() if k not in ("note", "first", "stop", *board.TOLD)}
                    first = q["first"]                         # the storyboard counts its pictures from the beginning of the scene: a longer shot before this one changes nothing here
                    count = {"alive": s["alive"], **({"move": [v - first for v in q["move"]]} if q.get("move") else {}),
                             **({"camera": {k: v - first if k in ("first", "stop") else v for k, v in q["camera"].items()}} if isinstance(q.get("camera"), dict) else {})}
                    return sha({**bare(q), **count}, q["stop"] - q["first"], bare(b["setups"].get(s["setup"], {})), [[x["who"], x["text"]] for x in b.get("lines", ()) if q["first"] <= x["first"] < q["stop"]])
    return sha(s["shot"], s["n"], s["because"])


def answers(M):
    """{shot, or "scene NAME": the last answer about it}, under the names of today. Shots are counted, so one less moves all that follow: an answer goes with its storyboard and not with the number."""
    now, out, there = {s["shot"]: stamp(M, s) for s in M.shots()}, {}, {}
    at = {p: n for n, p in reversed(now.items())}
    for k, q in table.decisions(M.home / "story").items():
        n = k.partition(" | ")[0]
        if q["print"] and q["print"] in at:
            there[n if now.get(n) == q["print"] else at[q["print"]]] = q
        elif n == k:
            out[n] = q
    return {**out, **there}


def events(s):
    return [(int(a[0]), str(a[1])) for a in s["alive"] if isinstance(a, (list, tuple)) and len(a) > 1 and isinstance(a[0], (int, float))]


def moments(s):
    """Which pictures of a shot a card shows: one for each event, a moment after it has begun."""
    E, n = events(s), s["n"]
    if not E:
        return [n // 2]
    if len(E) > MOST:
        E = [E[round(i * (len(E) - 1) / (MOST - 1))] for i in range(MOST)]
    ends = [b[0] for b in E[1:]] + [n]
    return sorted({max(0, min(a + LATER, (a + z) // 2 if z - a < 2 * LATER else z - 2, n - 1)) for (a, _), z in zip(E, ends)})


def pictures(M, shots):
    """The pictures of these shots, drawn only when something in them has changed. -> {shot: [(moment, file name)]}"""
    d, out, todo = folder(M), {}, []
    _films.clear()                                             # the desk stays open while somebody works on the film: what was drawn a moment ago may be another film now
    known = read(d / "pictures.json") or {}
    for s in shots:
        F = moments(s)
        k = [M._shot_print(s), F]
        out[s["shot"]] = [(f, f"{s['shot']}-{f:03d}.jpg") for f in F]
        if known.get(s["shot"]) != k or not all((d / n).exists() for _, n in out[s["shot"]]):
            todo.append((s["shot"], F, k))
    if todo:
        print(f"   {sum(len(F) for _, F, _ in todo)} pictures of {len(todo)} shots", flush=True)
    jobs = [(str(M.home), shot, F) for shot, F, _ in todo]
    many = min(wait_turn.crew(3), len(jobs))
    if many > 1:                                               # a drawing takes a second: several shots at once, each in a process of its own
        import multiprocessing
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(many, mp_context=multiprocessing.get_context("spawn")) as ex:
            done = zip(todo, ex.map(_draw, jobs))
            for (shot, _, k), _ in done:
                known[shot] = k
                write(d / "pictures.json", known)
    else:
        for (shot, _, k), job in zip(todo, jobs):
            _draw(job)
            known[shot] = k
            write(d / "pictures.json", known)
    return out


_films = {}


def _draw(job):
    import cv2
    home, shot, F = job
    M = _films.setdefault(home, Material(home))
    d = folder(M)
    for old in d.glob(f"{shot}-???.jpg"):
        old.unlink()
    for (_, f), p in M.pictures([(shot, f) for f in F], WIDE).items():
        cv2.imwrite(str(d / f"{shot}-{f:03d}.jpg"), p, [cv2.IMWRITE_JPEG_QUALITY, 82])
    return shot


def watch(M):
    """The whole film, small, with a full picture twice in a second, so that a phone finds every shot at once. False: it is not printed yet, or older than the storyboards."""
    import line
    f, small = line.printed(M), folder(M) / "film.mp4"
    if f is None:
        return False
    if not small.exists() or small.stat().st_mtime < f.stat().st_mtime:
        new = small.with_name("new.mp4")
        import filmcheck
        r = subprocess.run([filmcheck.FF, "-nostdin", "-y", "-v", "error", "-i", str(f), "-vf", f"scale={WIDE}:-2", "-c:v", "libx264", "-crf", "27", "-preset", "veryfast", "-g", "12", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", str(new)], capture_output=True, text=True)
        if r.returncode:
            print(f"   the film cannot be shown on the cards: {r.stderr.strip()[-160:]}")
            return False
        os.replace(new, small)
    return True


def found(M):
    """{shot: [what the line says against it]}: only faults, not what somebody should look at, and not what somebody has turned down."""
    import line
    out, G = {}, line.table()[1]
    for f in sorted((M.out / "gates").glob("*.json")):
        if f.stem != "client" and f.stem in G:
            for r in line.heard(M, f.stem, G[f.stem]).values():
                if r.get("weight", 0) > 1 and r.get("say"):
                    for s in r.get("shots", ())[:3]:
                        out.setdefault(s, []).append(r["say"].partition(" [the judge")[0][:220])
    return out


def card(M, s, P, film, proofs, said, old):
    fps, name = M.fps, s["shot"]
    first = P[len(P) // 2]
    rows = sorted([(f, 0, t) for f, t in events(s)] + [(q["at"], 1, q) for q in s["says"]], key=lambda r: r[:2])
    near = lambda f: table.quote(min(P, key=lambda p: (p[0] < f, abs(p[0] - f)))[1])
    L = [f'<li><button type="button" data-src="{near(x[0])}" aria-current="{str(near(x[0]) == table.quote(first[1])).lower()}">{e(x[2])}</button></li>' if not x[1] else f'<li class="says"><b>{e(x[2]["who"].replace("-", " ").title())}</b> “{e(x[2]["says"])}”</li>' for x in rows]
    who = ", ".join(w.replace("-", " ").title() for w in s["people"][:5])
    why = s["because"] or s["what"]
    out = f'<article data-name="{e(name)}" data-print="{stamp(M, s)}"><div class="pic"><img src="{table.quote(first[1])}" alt="{e(why or "shot " + name)}" loading="lazy" width="{WIDE}" height="{WIDE * 9 // 16}">'
    if film:
        out += f'<button type="button" class="watch" data-at="{s["first"] / fps:.3f}" data-stop="{(s["first"] + s["n"]) / fps:.3f}">Watch</button>'
    out += f'</div><h3>{e(name)}<span>{s["n"] / fps:.1f} s{" · " + e(who) if who else ""}</span></h3>' + (f'<p class="why">{e(why[:1].upper() + why[1:])}</p>' if why else "") + (f"<ol>{''.join(L)}</ol>" if L else "")
    if proofs:
        out += f'<details><summary>{"The movement" if len(proofs) == 1 else f"The {len(proofs)} movements"} in grey</summary>' + "".join(f'<p>{e(t.replace("-", " "))}</p><video src="proof-{table.quote(t)}.mp4" muted loop playsinline controls preload="none"></video>' for t in proofs) + "</details>"
    if said:
        out += f'<details><summary class="old">The checks name {"one thing" if len(said) == 1 else f"{len(said)} things"}</summary>' + "".join(f"<p>{e(x)}</p>" for x in said[:6]) + "</details>"
    if old:
        out += f'<p class="old">You wanted: {e(CHOICES.get(old["choice"], "a note"))}{". “" + e(old["note"]) + "”" if old["note"] else ""}. It has been changed since.</p>'
    return out + table.answer(CHOICES) + "</article>"


def page(M, scenes=(), desk=False):
    S = [s for s in M.shots() if not scenes or s["scene"] in scenes]
    if not S:
        raise Wrong(f"there is no shot yet{' in ' + ', '.join(scenes) if scenes else ''}. Scenes: {', '.join(dict.fromkeys(s['scene'] for s in M.shots())) or 'none, first the storyboards (board.py new)'}")
    d = folder(M)
    P, film, D, wrong, body = pictures(M, S), watch(M), answers(M), found(M), []
    for name in dict.fromkeys(s["scene"] for s in S):
        mine = [s for s in S if s["scene"] == name]
        who = list(dict.fromkeys(w for s in mine for w in s["people"]))
        length = sum(s["n"] for s in mine) / M.fps
        body.append(f'<section><article class="scene" data-name="scene {e(name)}" data-print="{sha([stamp(M, s) for s in mine])}"><h2>{e(called(name))}</h2><p>{e(mine[0]["sentence"])}</p>'
                    f'<p class="why">{length:.0f} seconds, {len(mine)} shots{": " + e(", ".join(w.replace("-", " ").title() for w in who[:6])) if who else ""}</p>{table.answer(SCENE)}</article><div class="cards">')
        for s in mine:
            proofs = []
            for _, t in s["every"]:
                if (f := M.home / "proofs" / f"{t}-alone.mp4").exists() and t not in proofs:
                    if not (g := d / f"proof-{t}.mp4").exists() or g.stat().st_mtime < f.stat().st_mtime:
                        g.write_bytes(f.read_bytes())
                    proofs.append(t)
            q = D.get(s["shot"])
            body.append(card(M, s, P[s["shot"]], film, proofs, wrong.get(s["shot"], []), q if q and q["choice"] in ("change", "out") and q["print"] != stamp(M, s) else None))
        body.append("</div></section>")
    now = {n: q for n, q in D.items() if n.startswith("scene ") or any(s["shot"] == n and stamp(M, s) == q["print"] for s in S)}
    intro = "One card for each shot, in the order of the film. " + ("Press Watch to see it move. " if film else "") + "Press a line of the text to see its picture. Whatever you leave open goes on as it is planned."
    out = table.page(f"{M.about.get('title', M.home.name)}: the story", intro, "\n".join(body), "story", now if desk else None)
    if not desk:
        (d / "index.html").write_text(out, encoding="utf-8")
    return out


def wishes(M):
    """What still waits: [(scene, shot or "" for the scene, choice, note)]. A shot whose storyboard was changed after the decision has got its answer."""
    D, out = answers(M), []
    for name in dict.fromkeys(s["scene"] for s in M.shots()):
        mine = [s for s in M.shots() if s["scene"] == name]
        q = D.get(f"scene {name}")
        if q and (q["choice"] == "change" or q["note"] and not q["choice"]) and q["print"] in ("", sha([stamp(M, s) for s in mine])):
            out.append((name, "", q["choice"], q["note"]))
        for s in mine:
            q = D.get(s["shot"])
            if q and (q["choice"] in ("change", "out") or q["note"] and not q["choice"]) and q["print"] in ("", stamp(M, s)):
                out.append((name, s["shot"], q["choice"], q["note"]))
    return out


def told(shot, choice, note):
    what = {"change": "they want it otherwise", "out": "they want this shot to go: board and lines without it, and what it told is told elsewhere or not at all", None: "they wrote"}[choice]
    return f"{'shot ' + shot if shot else 'the whole scene'}: {what}" + (f': "{note}"' if note else "")


def decided(M):
    W, D = wishes(M), answers(M)
    for scene, shot, choice, note in W:
        print(f"LOOK {scene}, {told(shot, choice, note)}")
    good = sum(q["choice"] == "good" for q in D.values())
    for n, q in D.items():
        if q["choice"] == "good" and q["note"]:
            print(f'OK   {n}: good. They wrote: "{q["note"]}"')
    print(f"{good} good, {len(W)} to change, {len(M.shots()) - sum(1 for s in M.shots() if s['shot'] in D)} shots without a decision: they go on as planned." + (f" line.py round {M.home.name} gives the changes to the planner" if W else ""))
    return int(bool(W))


def main(W):
    if len(W) < 2 or W[0] not in ("desk", "page", "say", "decided") or W[0] == "say" and len(W) < 4:
        print(__doc__)
        return 2
    M = Material(W[1])
    if W[0] == "decided":
        return decided(M)
    if W[0] == "say":
        name, choice, note = W[2], None if W[3] == "-" else W[3], " ".join(W[4:])
        scene = name.removeprefix("scene ") if name.startswith("scene ") else None
        if choice not in (None, *(SCENE if scene else CHOICES)):
            raise Wrong(f"{choice}? One of: {', '.join(SCENE if scene else CHOICES)}, or - for a note alone")
        mine = [s for s in M.shots() if s["scene"] == scene] if scene else [M.shot(name)]
        if not mine:
            raise Wrong(f"there is no scene {scene}")
        table.keep(folder(M), name, choice, note, sha([stamp(M, s) for s in mine]) if scene else stamp(M, mine[0]))
        return decided(M)
    if W[0] == "page":
        page(M, W[2:])
        print(f"OK {folder(M) / 'index.html'}: open it, or publish the folder where only they can see it")
        return 0
    page(M, W[2:], desk=True)                                  # so that nobody waits before an empty window
    names = {s["shot"] for s in M.shots()} | {f"scene {s['scene']}" for s in M.shots()}
    table.serve(folder(M), lambda: page(Material(M.home), W[2:], desk=True), names, {**CHOICES, **SCENE})
    return decided(Material(M.home))


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Wrong as x:
        sys.exit(print(f"CANNOT RUN: {x}") or 2)
