#!/usr/bin/env python3
"""Rooms, distance, blows and night.py hear: measures them, and plants a dead pause, a weak blow, a voice without distance and a movement that nobody hears. About half a minute. The noises themselves: night/soundkit.py test.

  selftest_sound.py
"""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import copy
import io
import json
import shutil
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import numpy as np
from night import checks, film, hearing, rooms, sound, soundkit
from night.soundtest import share, speech
from night.waves import HOP, RATE, band, db, lufs, strong

bad = []


def ok(what, good, got=""):
    print(f"  {'ok  ' if good else 'BAD '} {what}" + ("" if good else f": {str(got)[:700]}"), flush=True)
    if not good:
        bad.append(what)


def hear(F):
    said = io.StringIO()
    with redirect_stdout(said):
        code = hearing.hear(F)
    return code, said.getvalue()


def main(home):
    # ---- rooms
    want = {"stop_wide": "street day", "old_kitchen_table": "kitchen", "village_kitchen": "kitchen", "hospital_room": "hospital", "train_station": "hall", "living_room": "room", "forest_edge": "forest", "bus": "car"}
    got = {q: rooms.guess(q)[0] for q in want}
    ok("the word for the place gives its tone", got == want, got)
    ok("a street that was painted at night sounds like the night", rooms.guess("street_ann", "evening")[0] == "street night")
    ok("a name that says nothing gets a quiet room and is asked about", rooms.guess("xk") == ("room", False))
    for r, aim in ("kitchen", -34.5), ("street day", -28), ("fireside", -28):
        n = 60 * RATE
        v = strong(sum(np.take(q, np.arange(n), axis=0, mode="wrap") for q in rooms.room(r)), .5)
        ok(f"the loudest half second of \"{r}\" lies at {aim:g}, beside voices of -20", abs(v - aim) < .5, v)

    table = json.loads((home / "film.json").read_text(encoding="utf-8"))
    F = film.Film(home, table)
    shot = {q["shot"]: q for q in table["shots"]}

    def other(change):
        t = copy.deepcopy(table)
        change(t, {q["shot"]: q for q in t["shots"]})
        return film.Film(home, t)

    # ---- distance
    for s in F.shots:
        s.layout(.25)
        f = (s.n - 1) // 2
        true = {p.who: checks.head_of(s, p, f)[2] / F.h for p in s.persons if p.there(f)}
        mine = {w: s.head_share(w) for w in true}
        ok(f"shot {s.name}: the size of the heads is known without painting them", all(mine[w] and abs(mine[w] / true[w] - 1) < .02 for w in true), (mine, true))
        s.forget()
    line = lambda n, F=F: next((s, q) for s in F.shots for q in s.lines if s.name == n)
    far = sound.halvings(F, *line("101"))
    ok("a head of a tenth of the picture is most of a halving away, a large one is near", .7 < far < .9 and sound.halvings(F, *line("103")) == 0, far)
    G = other(lambda t, s: s["101"]["says"][0].update(near=True))
    d, e = sound.Desk(F), sound.Desk(G)
    a, b = d.says[0][:2]
    x, y = d.part("voice", a, b), e.part("voice", a, b)
    soft = strong(band(x, 0, 4000), 1) - strong(band(y, 0, 4000), 1)
    ok("this voice is 2.2 dB softer for each halving", abs(soft + 2.2 * far) < .4, soft)
    hiss = speech(2, 1., 4) * 0 + np.random.default_rng(2).standard_normal((2 * RATE, 1)).astype("f4") * .05
    ok("and duller above, not below", (lambda h: share(h, 10000, 20000) < .8 * share(hiss, 10000, 20000) and share(h, 200, 4000) > .95 * share(hiss, 200, 4000))(band(hiss, 0, 16000 * 2 ** -.55)))
    ok('"near": true in the row of the line switches it off', e.far[0] == 0 and d.far[0] > 0, (d.far, e.far))
    H = other(lambda t, s: s["101"]["says"][0].update(who="nobody"))
    ok("a narrator has no distance", sound.Desk(H).far[0] == 0)

    # ---- blows
    B = other(lambda t, s: s["103"].update(sounds=[dict(sound="hit", how="wood", at=20), dict(sound="hit", how="body", at=80)]))
    y = sound.mix(B)
    d = sound.last
    at = [a for a, *_ in d.hits]
    over = [strong(y[a:a + int(.7 * RATE)], .5) + 20 for a in at]
    ok("two blows lie 6 to 8 dB over the voices, one of them in the middle of a sentence", len(at) == 2 and all(5.8 < v < 8.6 for v in over), over)
    v, moment = soundkit.make("hit", "wood")
    heavy = soundkit.weighty(v, moment, 1)
    ok("a blow has weight below 120 Hz", share(heavy, 20, 120) > 2 * share(v, 20, 120) and share(heavy, 20, 120) > .25, (share(v, 20, 120), share(heavy, 20, 120)))
    tail = lambda q: q[int(.35 * RATE):int(.7 * RATE)] if len(q) > .7 * RATE else np.zeros((10, 2))
    ok("and something flies about after it", strong(band(tail(heavy), 900, 9000), .3) - strong(heavy) > strong(band(tail(v), 900, 9000), .3) - strong(v) + 6, (strong(band(tail(heavy), 900, 9000), .3), strong(band(tail(v), 900, 9000), .3)))
    ok("soft and far blows stay as they are", not soundkit.blow("hit", "soft") and not soundkit.blow("explosion", "far") and soundkit.blow("fall", "heavy") and not soundkit.blow("cup") and not soundkit.blow("hit", "", False) and soundkit.blow("slam", "", True, True))
    peak = np.zeros((RATE, 2), "f4")
    peak[:40] = .9                                             # one short click: as a blow it goes over the ceiling
    sound.write(home / "sounds" / "slam.wav", peak)
    sound._loaded.clear()
    C = other(lambda t, s: s["104"].update(sounds=[dict(sound="slam", at=100, hit=True)]))
    d = sound.Desk(C)
    g = d.gains(0, d.n)["room"]
    j = d.at(C.shot("104").start + 100) // HOP
    ok("does the ceiling hold a blow down, then it is quieter in the third of a second before it", 20 * np.log10(g[j - 5] / g[j - 60]) < -5 and abs(20 * np.log10(g[j - 60] / g[j - 80])) < 1, 20 * np.log10(g[j - 60:j + 5:5]))

    # ---- night.py hear
    quiet = lambda t, s: (s["102"].update(sounds=[dict(sound="cloth", how="sleeve", at=12)]), s["103"].update(sounds=[dict(sound="cloth", how="coat", at=134)]))
    code, said = hear(other(quiet))
    ok("a film without a fault: OK, no question", code == 0 and "LOOK" not in said, said)
    code, said = hear(F)
    ok("an arm that goes up without a sound is named", code == 1 and "shot 102" in said and "goes up: the sleeve" in said, said)
    code, said = hear(other(lambda t, s: (quiet(t, s), s["102"].update(sounds=[], meant={"unheard": "he is behind glass"}))))
    ok("unless it is meant", code == 0, said)
    code, said = hear(other(lambda t, s: (quiet(t, s), t.update(rooms={k: "none" for k in t["rooms"]}, beds=[]))))
    ok("pauses without a room are dead silence", code == 1 and "dead silence" in said, said)
    code, said = hear(other(lambda t, s: (quiet(t, s), s["101"]["says"][0].update(near=True))))
    ok("a voice without distance is named", code == 1 and "shot 101" in said and "the size of the head asks for" in said, said)
    code, said = hear(other(lambda t, s: (quiet(t, s), s["104"]["sounds"].append(dict(sound="slam", at=100)))))
    ok("a recorded slam that nobody calls a blow is asked about", code == 1 and '"hit": true' in said, said)
    code, said = hear(other(lambda t, s: (quiet(t, s), s["104"]["sounds"].append(dict(sound="hit", how="wood", at=100)))))
    ok("a good blow is OK", code == 0 and "BLOWS\n  OK   shot 104" in said, said)

    # ---- a recording of the place
    t = np.arange(6 * RATE) / RATE
    sound.write(home / "sounds" / "stop.wav", np.stack([.4 * np.sin(2 * np.pi * 440 * t)] * 2, 1))
    sound._loaded.clear()
    d = sound.Desk(film.Film(home, dict(copy.deepcopy(table), beds=[])))
    r = d.part("room", 0, d.n)[RATE:]
    ok("a recording with the name of the place takes the place of the made one, at the same level", share(r, 430, 450) > .95 and abs(strong(r, .5) - rooms.OUTSIDE) < 1, (share(r, 430, 450), strong(r, .5)))
    sound.write(home / "sounds" / "stop_ben.wav", np.stack([.4 * np.sin(2 * np.pi * 880 * t)] * 2, 1))
    sound._loaded.clear()
    G = film.Film(home, dict(copy.deepcopy(table), beds=[]))
    d = sound.Desk(G)
    a, b = d.at(G.shot("102").start) + RATE, d.at(G.shot("102").end) - RATE
    ok("two places of one kind keep their own recordings", share(d.part("room", a, b), 870, 890) > .95 and share(d.part("room", RATE, a - 2 * RATE), 430, 450) > .95, share(d.part("room", a, b), 870, 890))
    print("ALL GOOD" if not bad else f"{len(bad)} BAD: " + "; ".join(bad))
    return int(bool(bad))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as t:
        shutil.copytree(HERE.parent / "assets" / "example-film", Path(t) / "film", ignore=shutil.ignore_patterns("out"))
        raise SystemExit(main(Path(t) / "film"))
