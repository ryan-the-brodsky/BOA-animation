"""Where does this person stand: close to a microphone, in a room, far away, outdoors? The place and the size of the head know it. The card is the line as the film mixes it, with its room and without the music."""
import numpy as np

import _talk
import ears
from night.waves import RATE

WHERE = {"mic": "close to a microphone, as in a radio studio or a telephone call", "room": "in a room, a few steps from me", "far": "far away from me", "out": "outdoors, a few steps from me"}
ROUND = .8                                                     # seconds of the place before and after the line


def card(key, shot, file, true, leave=(), seconds=1.):
    order = [true, *(k for k in WHERE if k != true and k not in leave)]
    return {"key": key, "shot": shot, "file": file, "seconds": seconds, "choices": {"where": [WHERE[k] for k in order]}, "right": {"where": 0}, "tell": {"where": f"In the film the person is {WHERE[true]}"}}


def cards(m, P, d):
    from night import rooms, sound
    P = _talk.recorded(m, P)
    if not P:
        return []
    film, out = m.machine, []
    desk = sound.Desk(film)
    rows = {}
    for (a, b, _, s, q), far in zip(desk.says, desk.far):
        rows[s.name, q["who"], q.get("at", 0)] = a, b, far, s, q
    for p in P:
        r = rows.get((p.shots[0], p.about["who"], p.about["row"].get("at", 0)))
        if r is None or r[4].get("near") or not r[3].head_share(p.about["who"], 0, r[3].n):      # a narrator, a thought, somebody outside the picture: nobody knows where they stand
            continue
        a, b, far, s, q = r
        room = sound.room_of(film, s.row["place"])
        if rooms.find(room) in (None, "none"):
            continue
        i, j = max(0, a - int(ROUND * RATE)), min(desk.n, b + int(ROUND * RATE))
        g = desk.gains(i, j)
        t, steps = np.arange(j - i), np.arange(len(g["room"])) * 480 + 240
        y = desk.part("voice", i, j) + sum(desk.part(k, i, j) * np.interp(t, steps, g[k])[:, None] for k in ("room", "noise"))
        true, leave = ("far", ("out", "room")) if far > 1.2 else (("out", ("far",)) if rooms.outside(rooms.find(room)) else ("room", ("far",))) if far > .3 else ("out" if rooms.outside(rooms.find(room)) else "room", ())
        out.append(card(p.key, p.shots[0], _talk.save(_talk.file(d, "stands_where", p.key), y), true, leave, p.seconds))
    return out


def planted(d):
    from night import rooms
    out = []
    for i, (_, _, y) in enumerate(_talk.spoken(d)):
        n = len(y) + 2 * int(ROUND * RATE)
        dry = np.zeros((n, 2), "f4")
        dry[int(ROUND * RATE):int(ROUND * RATE) + len(y)] = y
        true = "out" if i % 2 else "room"
        tone = sum(np.take(q, np.arange(n), axis=0, mode="wrap") for q in rooms.room("street day" if true == "out" else "kitchen"))
        file = _talk.file(d, "stands_where", i)
        bad = {0: "canned", 1: "where"}.get(i % 5)             # an empty hall on the voice; or no place at all, and close to the microphone
        sound = _talk.hall(dry)[:n] + tone if bad == "canned" else _talk.whisper(dry) * .5 if bad else dry + tone
        out.append((card(f"p{i}", "x", _talk.save(file, sound), true), {bad: True, ("where" if bad == "canned" else "canned"): "either"} if bad else {}))
    return out
