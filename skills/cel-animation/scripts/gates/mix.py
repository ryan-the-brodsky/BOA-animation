"""The finished sound of the whole film, out of the file that somebody will get: loudness, peaks, both ears, length. What the mixing desk promises is not asked here, only what is in the file."""
import json
import subprocess

import numpy as np

import ears

PEAK = -1.                                                     # dB, also between two numbers: above it players and codecs begin to rattle (EBU R 128 s1, and the big video sites)
LOW, HIGH = -31., -11.                                         # LUFS of the whole. The machine puts voices at -20, a film with long pauses then measures -21 to -26; sites play at -14 to -16
FLAT = .02                                                     # share of a second's numbers that stand at one flat top: a healthy limiter leaves none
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
    y, says = ears.load(f), []
    whole, top, flat, at = lufs(energy(y, len(y))), 0., 0., 0
    for i in range(0, len(y), 10 * RATE):                      # ten seconds at a time, four numbers between two: the true peak
        q = y[i:i + 10 * RATE]
        if (peak := float(np.abs(q).max())) > .7:
            peak = float(np.abs(np.fft.irfft(np.fft.rfft(q, axis=0), 4 * len(q), axis=0) * 4).max())
        if peak > top:
            top, at = peak, i / RATE
        if np.abs(q).max() > .5:
            edge = np.abs(q) >= .995 * np.abs(q).max()
            flat = max(flat, float((edge[:-2] & edge[1:-1] & edge[2:]).sum() / RATE))
    top = 20 * np.log10(top + 1e-9)
    if whole < -60:
        says.append((3, "it is silent"))
    else:
        if top > PEAK:
            says.append((2, f"its highest peak lies at {top:+.1f} dB, near second {at:.0f}. At most {PEAK:.0f}"))
        if flat > FLAT:
            says.append((2, "its peaks are cut off flat, it rattles"))
        if not LOW < whole < HIGH:
            says.append((1, f"the whole has {whole:.0f} LUFS: " + ("very quiet, everybody will turn it up" if whole < LOW else "as loud as an advertisement, nothing in it can be louder")))
        a, b = (float(np.sqrt((y[:, k].astype(float) ** 2).mean()) + 1e-9) for k in (0, 1))
        if abs(20 * np.log10(a / b)) > 6:
            says.append((2, f"one ear hears {abs(20 * np.log10(a / b)):.0f} dB more than the other"))
        if float((y[:, 0].astype(float) * y[:, 1]).mean()) / (a * b) < -.3:
            says.append((2, "left and right are opposite to each other: on a phone the sound nearly disappears"))
    if T.get("video") and abs(T["video"] - len(y) / RATE) > APART:
        says.append((2, f"the picture lasts {T['video']:.2f} s and the sound {len(y) / RATE:.2f} s"))
    return {p.key: {"weight": max(w for w, _ in says), "say": f"{f.name}: " + "; ".join(t for _, t in says), "numbers": {"loudness": round(whole, 1), "peak": round(float(top), 1)}} for p in P} if says else {}
