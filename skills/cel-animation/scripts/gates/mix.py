"""The finished sound of the whole film, out of the file that somebody will get: loudness, peaks, both ears, length. What the mixing desk promises is not asked here, only what is in the file."""
import json
import subprocess

import numpy as np

import ears

PEAK = -1.                                                     # dB, also between two numbers: above it players and codecs begin to rattle (EBU R 128 s1, and the big video sites)
LOW, HIGH = -31., -11.                                         # LUFS of the whole. The machine puts voices at -20, a film with long pauses then measures -21 to -26; sites play at -14 to -16
FLAT = .3                                                      # ears.flat of the worst ten seconds: a healthy limiter leaves none
APART = .1                                                     # seconds between the end of the picture and the end of the sound


def look(m, P):
    from line import printed
    from night.sound import tool
    from night.waves import RATE, energy, lufs
    f = printed(m)
    r = subprocess.run([tool("ffprobe"), "-v", "error", "-show_entries", "stream=codec_type,duration", "-of", "json", str(f)], capture_output=True, text=True)
    T = {s["codec_type"]: float(s.get("duration") or 0) for s in json.loads(r.stdout or "{}").get("streams", ())}
    if "audio" not in T:
        return {p.key: {"weight": 3, "say": f"{f.name} has no sound"} for p in P}
    y, says, where = ears.load(f), [], []                      # where: the seconds in which a fault lies, None: in no single place
    whole, high, cut = lufs(energy(y, len(y))), [], []
    for i in range(0, len(y), 10 * RATE):                      # ten seconds at a time, four numbers between two: the true peak
        q = y[i:i + 10 * RATE]
        loud = np.abs(q).max(1)
        if (peak := float(loud.max())) > .7:
            peak = float(np.abs(np.fft.irfft(np.fft.rfft(q, axis=0), 4 * len(q), axis=0) * 4).max())
        high.append((peak, (i + int(loud.argmax())) / RATE))
        if loud.max() > .5:
            cut.append((ears.flat(q), (i + int(loud.argmax())) / RATE))
    top, at = max(high, default=(0., 0.))
    top = 20 * np.log10(top + 1e-9)
    shot = lambda t: next((s for s in m.shots() if s["first"] <= t * m.fps < s["first"] + s["n"]), None)
    if whole < -60:
        says.append((3, "it is silent"))
    else:
        name = lambda T: ", ".join(dict.fromkeys(f"shot {s['shot']}" for t in T if (s := shot(t)))) or f"second {T[0]:.0f}"
        if top > PEAK:
            over = [t for q, t in sorted(high, reverse=True) if 20 * np.log10(q + 1e-9) > PEAK]
            says.append((2, f"its highest peak lies at {top:+.1f} dB, near second {at:.0f}. At most {PEAK:.0f}. Louder than that: {name(over)}"))
            where += over
        if (rattles := [t for q, t in sorted(cut, reverse=True) if q > FLAT]):
            says.append((2, f"its peaks are cut off flat, it rattles: {name(rattles)}"))
            where += rattles
        if not LOW < whole < HIGH:
            says.append((1, f"the whole has {whole:.0f} LUFS: " + ("very quiet, everybody will turn it up" if whole < LOW else "as loud as an advertisement, nothing in it can be louder")))
        a, b = (float(np.sqrt((y[:, k].astype(float) ** 2).mean()) + 1e-9) for k in (0, 1))
        if abs(20 * np.log10(a / b)) > 6:
            where.append(None)
            says.append((2, f"one ear hears {abs(20 * np.log10(a / b)):.0f} dB more than the other"))
        if float((y[:, 0].astype(float) * y[:, 1]).mean()) / (a * b) < -.3:
            where.append(None)
            says.append((2, "left and right are opposite to each other: on a phone the sound nearly disappears"))
    if T.get("video") and abs(T["video"] - len(y) / RATE) > APART:
        where.append(None)
        says.append((2, f"the picture lasts {T['video']:.2f} s and the sound {len(y) / RATE:.2f} s"))
    at = [shot(t) if t is not None else None for t in where]
    some = {"shots": list(dict.fromkeys(s["shot"] for s in at)), "units": list(dict.fromkeys(s["scene"] for s in at))} if at and all(at) else {}      # it lies in single places: then whoever has these scenes gets it, and nobody else
    return {p.key: {"weight": max(w for w, _ in says), "say": f"{f.name}: " + "; ".join(t for _, t in says), "numbers": {"loudness": round(whole, 1), "peak": round(float(top), 1)}, **some} for p in P} if says else {}
