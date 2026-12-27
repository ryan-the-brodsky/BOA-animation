"""Music of a scene: does it come in and leave with something that happens, does it stay under the voices, does one piece go on and on, is a recording cut off in the middle of a bar?"""
import numpy as np

import ears

BESIDE = 8                                                     # pictures between the edge of a piece and a cut, a line or an event: a third of a second is still felt as "on it"
HANGS = 48                                                     # pictures: a piece that ends so soon after the scene has crossed the cut for nothing
LONG = 60.                                                     # seconds of one piece without a change of mood: twice the longest of 19 pieces in a finished film of twelve minutes (1.7 to 28.6 s)
UNDER, LEAST = 10., 6.                                         # dB a voice has to stand over the music: the mix aims at 14, below 6 a word is lost
BREAKS = -12.                                                  # dB under its own loudness: a recording that is still louder than this at its end was cut off


def look(m, P):
    from night import sound
    from night.waves import HOP, RATE, energy, lufs
    film, out = m.machine, {}
    if not any(s.music or s.sounds or film.beds for s in film.shots):
        return {}
    d, g, fps = None, None, film.fps
    rows = sorted(((s.start + q.get("at", 0), s.start + q.get("at", 0) + q["for"], s, q) for s in film.shots for q in s.music), key=lambda r: r[0])
    if rows and any(s.lines for s in film.shots):
        d = sound.Desk(film)
        g = d.gains(0, d.n)
    marks = lambda s: [s.start, s.end, *(s.start + a[0] for a in m.shot(s.name)["alive"]), *(x for q in s.lines for x in (q["start"], q["start"] + len(q["loud_at"]))), *(s.start + q.get("at", 0) for q in s.sounds),
                       *(s.start + c[0] for r in s.people_rows for c in r.get("changes", ()))]
    M = np.array(sorted({x for s in film.shots for x in marks(s)}))
    parts = {}                                                 # one piece may be written in several rows
    for a, b, s, q in rows:
        k = q["music"], q.get("how", "")
        if k in parts and a - parts[k][-1][1] < 2 * fps and not q.get("hits"):
            parts[k][-1][1] = max(b, parts[k][-1][1])
        else:
            parts.setdefault(k, []).append([a, b, s.name])
    for p in P:
        S, says = [film.shot(x) for x in p.shots], []
        first, last = S[0].start, S[-1].end
        for a, b, s, q in rows:
            if s.name not in p.shots:
                continue
            name = f"the music \"{q['music']}\" of shot {s.name}"
            if last < b <= last + HANGS and b < film.n:
                says.append((2, s, f"{name} goes on for {(b - last) / fps:.1f} s after the scene is over: let it end on the cut, or carry it through the next scene"))
            elif np.abs(M - b).min() > BESIDE and q.get("leave", "ring") != "fade":
                says.append((1, s, f"{name} ends on picture {b - s.start}, and nothing happens there: end it on a look, a word or a cut"))
            if np.abs(M - a).min() > BESIDE:
                says.append((1, s, f"{name} comes in on picture {a - s.start}, and nothing happens there: an action, or the first quiet after an important line"))
            if q.get("leave") == "stop" and np.abs(M - b).min() > 2:
                says.append((1, s, f"{name} breaks off, and nothing in the picture makes it stop"))
            for x, y_, want, t, line in d.says if d else ():
                if x < d.at(b) and y_ > d.at(a) and t.name in p.shots:
                    i, j = max(x, d.at(a)) // HOP, min(y_, d.at(b)) // HOP
                    v, w = d.e["voice"][i:j], (d.e["music"] * g["music"] ** 2 + (d.e["room"] * g["room"] ** 2 if "radio" in q.get("how", "") else 0))[i:j]
                    on = v > v.max() * .02 if len(v) and v.max() > 0 else []
                    if np.any(on) and (over := float(10 * np.log10(v[on].mean() / (w[on].mean() + 1e-14)))) < UNDER:
                        says.append((2 if over < LEAST else 1, t, f"the music \"{q['music']}\" does not go down far enough under {line['who']}, \"{line['says'][:30]}\": the voice stands only {over:.0f} dB over it"))
        for (name, _), runs in parts.items():
            for a, b, shot in runs:
                hits = [h for x, y_, s, q in rows if q["music"] == name and a <= x < b for h in q.get("hits", ()) if isinstance(h, (list, tuple))]
                if shot in p.shots and (b - a) / fps > LONG and not hits:
                    says.append((1, film.shot(shot), f"the music \"{name}\" goes on for {(b - a) / fps:.0f} s without a change: let it rest where somebody says something important, or change its mood with a hit"))
        for s in S:
            for q in s.sounds:
                v = sound.own(film.home, q["sound"])
                n = int(q.get("for", 0) / fps * RATE)
                if v is not None and n > 2 * RATE and len(v) > n + RATE // 5:
                    e = energy(v[:n], n)
                    if len(e) > 20 and ears.say_db(e[-6:].mean()) - lufs(e) > BREAKS:
                        says.append((2, s, f"the recording {q['sound']} of shot {s.name} is cut off after {n / RATE:.1f} s while it is still loud: let it fade, or end it where it is quiet"))
        if says:
            says.sort(key=lambda r: -r[0])
            out[p.key] = {"weight": says[0][0], "say": "; ".join(t[0].upper() + t[1:] for *_, t in says[:5]), "shots": list(dict.fromkeys(s.name for w, s, _ in says if w == says[0][0]))}
    return out
