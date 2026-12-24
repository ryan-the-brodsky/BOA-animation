"""A stranger who can watch and hear sees the scene in pieces of half a minute (outside.py). What he says about the sound counts, what he says about the picture is a hint: he sees about one picture a second (references/outside-viewer.md).
Nothing is sent unless about.json says who may have it ("ears"). Otherwise the pieces wait for a person."""
import argparse
from pathlib import Path


def look(m, P):
    import outside
    from line import printed
    out, film = {}, printed(m)
    critic, why = outside.listener(m.home)
    src = outside.fc.Source(film)
    fps = float(src.fps)
    for p in P:
        S = [m.shot(x) for x in p.shots]
        D = m.out / "outside" / f"{p.key}-{p.print[:8]}-{int(film.stat().st_mtime) % 100000}"
        if not (D / "outside.json").exists():
            K = dict(kind="one", film=film.name, still=[], pieces=[])
            for k, (a, b, names) in enumerate(outside.borders([(round(s["first"] / m.fps * fps), round((s["first"] + s["n"]) / m.fps * fps), s["shot"]) for s in S], fps, 30.), 1):
                q = D / "pieces" / f"{k:02d}"
                outside.cut(src, a, b, q / "film.mp4")
                (q / "prompt.txt").write_text(outside.prompt("one", (b - a) / fps), encoding="utf-8")
                K["pieces"].append(dict(name=q.name, start=a / fps, length=(b - a) / fps, shots=names, begins=[s["first"] / m.fps for s in S if s["shot"] in names], files=["film.mp4"]))
            outside.told(D, K)
        _, K = outside.load(D)
        if critic and any(not outside.answer(D, K, q) for q in K["pieces"]):
            settings = next(d / "critics.json" for d in (m.home, *m.home.parents) if (d / "critics.json").is_file())
            outside.ask(argparse.Namespace(files=[str(D)], who=critic["name"], settings=str(settings), send=True))
        said, lost = [], 0
        for q in K["pieces"]:
            rows = outside.answer(D, K, q)
            lost += not rows
            for r in rows:
                if r["fault"].strip(' ".').lower() in ("", "nothing", "none") or r["at"] is None or r["at"] > q["length"] + 1 or not r["grade"].strip().isdigit() or int(r["grade"]) < 2:
                    continue
                ear = r["sense"].lower().startswith("s")
                shot = next((n for n, a in reversed(list(zip(q["shots"], q["begins"]))) if a <= q["start"] + r["at"] + 1e-6), q["shots"][0])
                said.append((2 if ear else 1, shot, f"{'he hears' if ear else 'he sees (look yourself first)'}: {r['fault']}"))
        said.sort(key=lambda r: -r[0])
        if said:
            out[p.key] = {"weight": said[0][0], "say": "A stranger watched it. " + "; ".join(f"shot {s}, {t}" for _, s, t in said[:6]), "shots": list(dict.fromkeys(s for w, s, _ in said if w == said[0][0]))}
        if lost:
            out[p.key] = {**out.get(p.key, {}), "open": f"waits for a stranger who can watch and hear: the film and prompt.txt of each folder in {m.out / 'outside'}, the answer beside them as answer.txt. {why}"}
    return out
