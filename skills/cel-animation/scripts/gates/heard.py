"""The sound of every shot, mixed as the print mixes it (night.py hear asks the same questions): dead pauses, weak blows, distance, words under noise, what one sees and does not hear, what one hears and does not see.
Of any other film only its own sound can be measured: is there nothing at all, or a hole?"""
import re

import numpy as np

import ears

NOTHING, HOLE = .3, 30.                                        # seconds without any sound at all (references/sound.md); dB under the film: the client called pauses of 20 to 25 dB under the voices dead, and here also what is not a voice counts
MAKES = {"step": "a foot that lands", "chair": "somebody who sits down, gets up or moves", "cloth": "an arm or a body that moves", "table": "a hand that comes down", "hit": "a blow that arrives", "fall": "something that falls"}
STEP, NEAR = 3, 8                                              # pictures between a step and its landing, between another movement and its noise


def look(m, P):
    return own(m, P) if m.made else foreign(m, P)


def own(m, P):
    from night import hearing, sound, soundkit
    from night.waves import energy
    film, S = m.machine, {}
    y = sound.mix(film)
    d = sound.last
    e = energy(y, len(y))
    ref = soundkit.VOICE + d.told["raised"] if d.says else film.loudness
    add = lambda shot, w, t: S.setdefault(str(shot), []).append((w, t))
    for title, rows in ("p", hearing.pauses(film, d, e, ref)), ("b", hearing.blows(film, d, e, ref)), ("v", hearing.voices(film, d)):
        for word, text in rows:
            if word == "LOOK":
                shot = re.search(r"shots? (\S+?)(?=[,: ]|$)", text)[1]
                add(shot, 1 if title == "v" and '"near": true' not in text or title == "b" and "in its row does that" in text else 2, text[0].upper() + text[1:])
    for name, f, text in d.said:
        add(name or film.shots[0].name, 1 if "LUFS" in text else 2, f"picture {f}: {text}")
    for size, name, f, what, many in hearing.unheard(film)[0]:
        lands = re.match(r"a step of|.* arrives: ", what)
        add(name, 2 if lands else 1, f"picture {f}: {what}" + (f" ({many} times)" if many > 1 else "") + ", and one hears nothing")
    for name, w, text in unseen(film):
        add(name, w, text)
    out = {}
    for p in P:
        if p.key in S:
            rows = sorted(S[p.key], key=lambda r: -r[0])
            more = f"; and {len(rows) - 5} more: night.py hear" if len(rows) > 5 else ""
            out[p.key] = {"weight": rows[0][0], "say": f"Shot {p.key}: " + "; ".join(t for _, t in rows[:5]) + more, "units": [m.shot(p.key)["scene"]]}
    return out


def unseen(film):
    """A noise that a body makes, and no body that makes it. A door behind the camera or a bell far away needs no picture: nobody asks about those."""
    from night import hearing, soundkit, takes
    out, usual = [], (hearing.HAND, hearing.BODY)
    hearing.HAND, hearing.BODY = .05, .03                      # here also a small movement is a cause
    try:
        for s in film.shots:
            if "unheard" in s.row.get("meant", {}) or not s.sounds:
                continue
            s.place = film.place(s.row["place"])
            rows = [r for r in s.people_rows if "take" in r]
            seen = [q for r in rows for q in hearing.of_person(film, s, r)] + hearing.of_things(film, s)
            feet = sorted(q[1] for q in seen if q[3].startswith("a step of"))
            other = [(q[1], q[2]) for q in seen]
            for q in s.sounds:
                try:
                    kind = soundkit.sort(q["sound"], "")[0]
                except soundkit.Unknown:
                    continue
                f = q.get("at", 0)
                if kind not in MAKES or "for" in q or q.get("hit") is False:
                    continue
                if kind == "step" and feet:
                    way = min((abs(x - f), x) for x in feet)
                    if STEP < way[0] <= 24:
                        out.append((s.name, 2, f"picture {f}: a step is heard, and the foot lands on picture {way[1]}"))
                elif not any(a - NEAR <= f <= b + NEAR for a, b in other) and any(film.shot(s.name).head_share(r["who"], 0, s.n) for r in rows):
                    out.append((s.name, 1, f"picture {f}: one hears {q['sound']}, and nobody in the picture does it. It wants {MAKES[kind]}"))
    finally:
        hearing.HAND, hearing.BODY = usual
    return out


def foreign(m, P):
    from night.waves import energy, lufs
    y = ears.load(m.movie)
    if not len(y):
        return {p.key: {"weight": 2, "say": "the film has no sound"} for p in P[:1]}
    e = energy(y, len(y))
    L, whole, out = ears.say_db(e), lufs(e), {}
    for p in P:
        s = m.shot(p.key)
        q = L[int(s["first"] / m.fps * 100):int((s["first"] + s["n"]) / m.fps * 100)]
        none, hole = longest(q < -75), longest(q < whole - HOLE)
        if none / 100 > NOTHING:
            out[p.key] = {"weight": 2, "say": f"Shot {p.key}: for {none / 100:.1f} s there is no sound at all, not even a room"}
        elif hole >= 50:
            out[p.key] = {"weight": 1, "say": f"Shot {p.key}: for {hole / 100:.1f} s the sound lies more than {HOLE:.0f} dB under the film: one hears dead silence"}
    return out


def longest(on):
    edge = np.flatnonzero(np.diff(np.r_[0, on.astype(int), 0]))
    return int((edge[1::2] - edge[::2]).max()) if len(edge) else 0
