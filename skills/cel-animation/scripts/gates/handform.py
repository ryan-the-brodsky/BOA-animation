"""Has anybody such a hand? A program gate that reads the register (register.py): every hand that a drawing names (`with c.hand(...)`, or the register of a film with a machine of its own) is measured on its own small picture with
stylekit/handforms.py: fingers against the back, whether they get narrower, whether they run like a comb, light on the knuckles, sinews, whether it touches what it holds. What is allowed stands in the style of the film, not here:
about.json, "style": the name of a kit or a folder that holds a hands.json (handforms.py ranges). A film whose style says nothing about hands has not passed, it is open: a ruler without a scale has measured nothing.
Why it exists: a viewer circled three hands in one film, "weird, close but alien", which had passed every question. Their fingers were 1.5 to 1.9 times as long as the back of the hand (in 30 stills of finished films .6 to 1.6, usually
1.15), and eight patches of light sat on the knuckles of one of them (in 57 stills: none).
What it cannot see: beauty, a wrong thumb (sides, asked), whether a finger has a joint or a curve: the edge of a real finger swings as much as that of a bad one. So look at it large, beside three real hands of the same kind."""
import json
from pathlib import Path

import cv2

import register
from stylekit import handforms as F

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent.parent
SMALL = 60                                                     # points in a picture 1080 high: a smaller hand is a wedge with a gap for the thumb, and nobody sees its fingers
HOW = 'with c.hand("left", "back", fingers, thumb, kind=, wrist=, joints=):'
NOTHING = ("Nothing to measure the hands with: the style of this film says nothing about them. Name in about.json, \"style\", a kit or a folder with a hands.json (stylekit/handforms.py ranges KIT). "
           "Or look at each hand large, beside three real ones that do the same, and write into the shot \"meant\": {\"hand NAME\": \"what you compared it with\"}")


def scale(M):
    """What the style of this film allows: the content of its hands.json, or None"""
    s = M.about.get("style")
    for p in (M.home / str(s), Path(str(s)), SKILL / "styles" / str(s), SKILL.parent.parent / "kits" / str(s) / "skills" / str(s)) if s else ():
        if (p / "hands.json").is_file():
            return json.loads((p / "hands.json").read_text(encoding="utf-8"))
    return None


def picture(M, name):
    """The small picture of a hand: a path of its own, or one beside the rows of the register"""
    return next((cv2.imread(str(p), 0) for p in (Path(name), M.home / "register" / name, M.home / name) if p.is_file()), None)


def _meant(s, who):
    m = s["row"].get("meant", {})
    return "hand" in m or f"hand {who}" in m


def look(M, P):
    out, R, asked = {}, None, False
    for p in P:
        s, bad, n = M.shot(p.key), [], 0
        for r in register.rows(M, p.key):
            parts = {k: q for k, q in (r.get("parts") or {}).items() if q} if r["kind"] == "person" and r["by"] not in ("stage", "a stand-in") else {}
            H = {k: q for k, q in parts.items() if k.endswith(" hand")}
            if not parts or _meant(s, r["id"]):
                continue
            if not asked:
                R, asked = scale(M), True
            if R is None:
                if H:
                    out[p.key] = {"open": NOTHING}
                    break
                continue
            for a in [k.split()[0] for k, q in parts.items() if k.endswith(" arm") and q.get("ends") and k.replace(" arm", " hand") not in H]:
                bad.append((1, f"Nobody has said which hand of {r['id']} hangs at the {a} arm, so no ruler has seen it. In a drawing of your own: {HOW}"))
            for k, q in H.items():
                b = q.get("box")
                if q.get("large", max(b[2] - b[0], b[3] - b[1]) if b else SMALL) < SMALL:
                    continue
                im = picture(M, q["mask"]) if q.get("mask") else None
                if im is None:
                    bad.append((1 if q.get("painted") else 2, f"The {k} of {r['id']} is named and nobody can measure it: there is no picture of it. In a drawing of your own its lines stand indented under `{HOW}`; in a register of your own \"mask\" is the file."))
                    continue
                n += 1
                x = F.form({"wrist": q.get("wrist"), "joints": q.get("joints"), "kind": q.get("kind"), "seen": q.get("seen", "back")}, im)
                if x["fingers"] is None and x["narrow"] is None and q.get("kind") not in F.CLOSED:
                    bad.append((1, f"The {k} of {r['id']} does not say where its joints are, so only its light and its touch were measured. joints={{\"index\": [knuckle, middle joint, last joint, tip], ...}}, wrist=(x, y)."))
                bad += [(min(w, 1) if q.get("posed") else w, f"The {k} of {r['id']}{', which ' + q['kind'] if q.get('kind') else ''}: {say}. Stills: {allowed}.") for w, _, say, allowed in F.verdict(x, R, q.get("kind"))]      # inked over the bones of a posed body: 11 of 16 that the ruler had refused were good fists
        if bad and p.key not in out:
            bad.sort(key=lambda q: -q[0])
            out[p.key] = {"weight": bad[0][0], "say": f"Shot {p.key}: " + " ".join(q[1] for q in bad[:3]) + (f" And {len(bad) - 3} more." if len(bad) > 3 else "") + " Meant so: \"meant\": {\"hand NAME\": \"why\"}.", "numbers": {"hands": n, "places": len(bad)}}
    return out
