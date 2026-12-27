"""Does somebody look like the 3D figure under the drawing? The measurement and its limits are those of traced.py: 11 bare models had .12 to .29 of the figure in shade, sleeves 1.6 to 1.9 times as wide as the arm, forearms 1.05 to
1.3 times a straight tube; what the stage draws has .32 to .60, 2.0 to 2.4 and 1.2 to 1.6. Little shade alone is only a remark: light from behind does that too."""
import onedrawing as D
import traced


def look(M, pieces):
    out = {}
    for p in pieces:
        t, worst, say, N = D.opened(p.about["file"]), 0, [], {}
        for who, q in t["people"].items() if not t.get("rough") else ():
            if "ops" not in q["drawings"][0]:
                continue
            bad, mid, low = traced.judge(q)
            N[who] = {k: round(v, 2) for k, v in mid.items() if v is not None}
            if bad:
                worst = max(worst, 2 if len(low) > 1 else 1)
                say.append(f"{who} looks traced from a 3D figure: " + ", ".join(f"{mid[k]:.2f} {traced.WORDS[k]}, at least {traced.AIM[k]} wanted" for k in low) + '. See "Drawn, not traced" in systems/3-body.md')
        out[p.key] = {"weight": worst, "say": "; ".join(say), "numbers": N}
    return out
