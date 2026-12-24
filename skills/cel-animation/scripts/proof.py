#!/usr/bin/env python3
"""Does the plan of a movement work? The grey body moves only on the drawings that are planned, beside the same movement on fewer and on more. Nothing is drawn for it, so a plan can still be changed for nothing.

    proof.py film FILE ...          FILM/charts/NAME.json becomes FILM/proofs/NAME.mp4: your plan and its neighbours, twice at true speed and once slowly; and NAME.json with the numbers
    proof.py page FILM              all proofs on one page for a person who wants to decide: FILM/proofs/index.html. Answers are copied from the page as text
    proof.py desk FILM              the same page from this computer (only this one can open it), and every answer is saved at once in FILM/proofs/decisions.json. Ends with "I am done", or after an hour without anybody
    proof.py decided FILM           what was decided: which plans stay, which get other drawings, and the notes
    proof.py use FILE PLAN          writes a plan of the proof into the chart: studio, ones or keys
    proof.py ask FILM [--send]      nobody is there to look: a model that can watch a film judges every plan (critics.json). Without --send it only says what would go to which company

The body is the one of the later drawings, with its joints and limits. How to read a proof: systems/4-movement.md."""
if __name__ == "__main__":                                     # the Python that has the packages
    import sys, right_python; right_python.go(must=sys.argv[1:2] not in (["decided"], ["-h"], ["--help"], []))
import html, json, math, os, re, subprocess, sys, threading, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [p for p in [str(HERE)] if p not in sys.path]
import chart

FPS = 24
TRUNK, LIMBS = ("head", "spine01", "root"), ("wrist.L", "wrist.R", "foot.L", "foot.R")
CALLED = {"head": "the head", "spine01": "the chest", "root": "the hips", "wrist.L": "the left hand", "wrist.R": "the right hand", "foot.L": "the left foot", "foot.R": "the right foot"}
MOVES = .012                                                   # heads in one picture: less than this is standing still
STILL, SEEN, PART = .02, .08, .3                               # heads that count as moving at all; heads one sees as a jump after a drawing has stood for three pictures; share of the moving time in which that may happen
FAST = .85                                                     # heads that the trunk may go in two pictures; what is faster gets a drawing on every picture
JERKY = 1.7                                                    # heads. chart-limits.csv has "jump", the largest step that still reads; from here on nobody can follow. 18 blind answers about one fall on six plans agreed with both
SKIN, FLOOR, BACK, INK = (214, 204, 194), (206, 204, 198), (232, 230, 224), (74, 64, 58)
TOPS = ((146, 163, 180), (184, 156, 138), (150, 172, 148), (176, 160, 184))


# -------------------------------------------------------------------- the bodies on every picture
def bodies(file):
    """Everybody of a chart on every single picture, not only on the drawings."""
    import numpy as np
    q = chart.make(file, quick=True, whole_way=lambda x: x)
    last = (q["union"] + q["tail"])[-1]
    q["T"] = T = list(range(q["union"][0], last + 1))
    q["P"] = {n: {t: q["people"][n].at(t) if callable(getattr(q["people"][n], "at", None)) else q["people"][n] for t in T} for n in q["names"]}
    chart._fly(q["c"], q["P"][q["names"][0]], np)
    for n, c in zip(q["names"], q["charts"]):                  # a pause that is planned is a pause on every plan
        rows = c["drawings"]
        for r, z in zip(rows, rows[1:]):
            a, b, stay = r["at"], z["at"], min(r["at"] + int(r.get("hold", 0)), z["at"] - 1)
            for t in range(a + 1, b) if stay > a else ():      # first it stays, then it goes the whole way in the pictures that are left
                q["P"][n][t] = q["P"][n][a] if t <= stay else q["people"][n].at(a + (t - stay) * (b - a) / (b - stay))
    return q


def ways(q):
    """For everybody the places of head, chest, hips, hands and feet on every picture, in heads."""
    import numpy as np
    return {n: {t: np.array([q["P"][n][t].P[j] for j in TRUNK + LIMBS]) / q["tall"](q["P"][n][q["T"][0]]) for t in q["T"]} for n in q["names"]}


def studio(q, own):
    """The plan, and a drawing more wherever the body is fast: every second picture, and every picture where two of them would carry the trunk further than FAST or a hand further than one head.
    The same number of drawings spread evenly is worse: 14 of 20 pictures, evenly, let the trunk jump 1.7 heads, and well placed 1.1."""
    import numpy as np
    X = ways(q)
    smears, pause = {r["at"] for c in q["charts"] for r in c["drawings"] if r.get("smear")}, {}
    for c in q["charts"]:
        for r in c["drawings"]:
            pause.setdefault(r["at"], []).append(int(r.get("hold", 0)))

    def far(a, b):
        d = np.max([np.linalg.norm(x[b] - x[a], axis=1) for x in X.values()], axis=0)
        return max(d[:3].max() / FAST, d[3:].max())
    out, still = set(own), set()
    for a, b in zip(own, own[1:]):
        if b in smears:                                        # it bridges its way on purpose
            still.add(b)
            continue
        t = min(a + min(pause.get(a, [0])), b - 1)             # a pause that is planned stays a pause
        if t > a:
            still |= {b, t + 2}
        while t < b:
            t += 2 if t + 2 <= b and far(t, t + 2) <= 1 else 1
            out.add(t)
    while True:                                                # a whole fast stretch is on every picture. One, one, two, one, one stutters
        at = sorted(out)
        lone = [b - 1 for z, a, b, y in zip(at, at[1:], at[2:], at[3:]) if b - a == 2 and a - z == y - b == 1 and b not in still]
        if not lone:
            return at
        out |= set(lone)


def plans(q):
    """{name: pictures that get a drawing}. "plan" is what stands in the chart."""
    T, own = q["T"], sorted(set(q["union"]) | set(q["tail"]))
    keys = sorted({r["at"] for c in q["charts"] for r in c["drawings"] if r["is"] in chart.KEYS or r["is"] == "breakdown"} | {T[0]})
    out = {"keys": keys, "plan": own, "studio": studio(q, own), "ones": T}
    return {k: v for k, v in out.items() if k == "plan" or v not in [out[x] for x in out if x != k and (x == "plan" or x == "studio" and k == "ones")] and len(v) >= 2}


NAMES = {"keys": "Only the key drawings", "plan": "Your plan", "studio": "Studio: more where it is fast", "ones": "Every picture"}


def settle(file):
    """Before anything is drawn: the drawings that a fast stretch still needs are written into the chart. Nobody has to think of it, and nobody saves anything without them: a drawing costs two seconds of computing and no tokens.
    Not for a chart that says "without": {"drawings": "the reason"}, and not for walks and runs, whose drawings come from the table of the gaits. -> how many were added"""
    c = json.loads(Path(file).read_text(encoding="utf-8"))
    if chart.is_pose(c) or c.get("kind") == "bend" or any(not d.get("drawings") for d in [c, *c.get("and", ())]) or str((c.get("without") or {}).get("drawings", "")).strip():
        return 0
    q = bodies(file)
    own = sorted(set(q["union"]) | set(q["tail"]))
    more = [t for t in studio(q, own) if t not in own and t < q["union"][-1]]
    if more:
        write_plan(file, c, set(own) | set(more), q)
        print(f"  {len(more)} drawing{'s' * (len(more) > 1)} more where the body is fast, on {', '.join(map(str, more[:12]))}{' ...' * (len(more) > 12)}: written into {Path(file).name}")
    return len(more)


def numbers(q, drawn):
    """How far everybody goes from one drawing to the next, in heads, and for how much of the moving time a drawing visibly stands and then jumps."""
    import numpy as np
    limit, worst, stand = chart.limits_()["jump"], (0., "", 0, 0, ""), (0, 0)
    moving = pairs = threes = longer = 0
    for n, w in zip(q["names"], q["who"]):
        P, tall = q["P"][n], q["tall"](q["P"][n][q["T"][0]])
        X = {t: np.array([P[t].P[j] for j in TRUNK + LIMBS]) / tall for t in q["T"]}
        for a, b in zip(drawn, drawn[1:]):
            d, long = np.linalg.norm(X[b] - X[a], axis=1), b - a
            rests = next((k for k in range(long) if np.linalg.norm(X[a + k + 1] - X[a + k], axis=1).max() > MOVES), long)      # so long nothing moves on any plan: that is a pause
            if d.max() > STILL:
                pairs, moving = pairs + 1, moving + long - rests
            if d.max() > SEEN and long - rests >= 3:
                threes, longer, stand = threes + (long - rests == 3) * 3, longer + (long - rests > 3) * (long - rests), max(stand, (long - rests, a))
            i = int(d[:3].argmax())
            if d[i] > worst[0]:
                worst = float(d[i]), CALLED[(TRUNK + LIMBS)[i]], a, b, w
    if not pairs:
        return dict(drawings=len(drawn), a_second=0., jump=0., says="nothing moves", verdict="rests")
    far, part, a, b, who = worst
    limit = 1.3 if b - a == 1 else limit
    jump = 0 if far <= limit else 1 if far <= JERKY else 2
    steps = 2 if longer > PART * moving else 1 if threes + longer > PART * moving else 0
    rate = pairs / max(moving / FPS, 1 / FPS)
    says = f"{len(drawn)} drawings, {rate:.0f} a second while something moves" + (f". Between {a} and {b} {part}{f' of {who}' if len(q['who']) > 1 else ''} jumps {far:.1f} heads" if jump else "") + (f". One sees single drawings stand, at {stand[1]} for {stand[0]} pictures" if steps else "")
    return dict(drawings=len(drawn), a_second=round(rate, 1), jump=round(far, 2), at=[a, b], part=part, who=who, stands=round((threes + longer) / max(moving, 1), 2), says=says, verdict=("smooth", "a little jerky", "very jerky")[max(jump, steps)])


# -------------------------------------------------------------------- the grey pictures
def frame(q, tall=360):
    """The part of the picture in which something happens, and how large it is shown."""
    import numpy as np
    R, cam = q["G"].R, q["cam"]
    p = np.concatenate([R.project(cam, np.array(list(x.P.values())))[:, :2] for n in q["names"] for x in q["P"][n].values()])
    x0, y0, x1, y1 = *(p.min(0) - (70, 100)), *(p.max(0) + (70, 50))
    if (more := (y1 - y0) * 1.15 - (x1 - x0)) > 0:             # never narrower than this, or a page with several of them has holes
        x0, x1 = x0 - more / 2, x1 + more / 2
    if (more := (x1 - x0) / 2.1 - (y1 - y0)) > 0:
        y0 -= more
    k = min(tall / (y1 - y0), 860 / (x1 - x0))
    return [x0, y0, x1, y1], k


def paint(q, t, box, k):
    """The grey bodies on picture t: light over the shoulder, the shadow on the floor, thin lines where one thing ends."""
    import numpy as np, cv2
    sc, G, D, cam = q["sc"], q["G"], q["D"], q["cam"]
    big = dict(cam, W=int(round(cam["W"] * k)), H=int(round(cam["H"] * k)), f=cam["f"] * k)
    sc.people, sc.things = {n: q["P"][n][t] for n in q["names"]}, []
    q.setdefault("hang", {n: chart._hanging(q["P"][n], np) for n in q["names"]})
    geo = D.geometry(sc, {n: q["looks"][w] for n, w in zip(q["names"], q["who"])}, {n: q["hang"][n](t) for n in q["names"]})
    side = big["fwd"] * .22 + big["right"] * .14 - np.array([0, 0, 1.])      # nearly from above: the shadow lies under the foot and says whether it touches the ground
    b, = G.shoot([big], dict(sun=tuple(side / np.linalg.norm(side))), geo)
    o, lit, far = b["owner"].astype(int), b["lit"], np.where(np.isfinite(b["far"]), b["far"], 99.)
    colour = np.tile(np.array(SKIN, "f4"), (100 + 32 * len(q["names"]), 1))
    colour[0] = FLOOR
    for i, w in enumerate(q["who"]):
        top = np.array(TOPS[i % len(TOPS)], "f4")
        for c, name in enumerate(D.CLASSES):
            colour[100 + 32 * i + c] = top if name in ("top", "sleeve.L", "sleeve.R") else top * .72 if name in ("bottom", "legs", "skirt") else (96, 90, 88) if name in ("hair", "shoe.L", "shoe.R") else SKIN
    im = np.where(o[..., None] >= 0, colour[o.clip(0)], np.array(BACK, "f4"))
    im *= np.where(o > 0, .72 + .30 * np.clip(lit * 1.2 + .1, 0, 1), np.where((o == 0) & (lit <= .05), .70, 1.))[..., None]
    edge = np.zeros(o.shape, "f4")
    for ax in (0, 1):
        cut = [slice(None)] * 2
        cut[ax] = slice(0, -1)
        a, z = np.take(o, range(o.shape[ax] - 1), ax), np.take(o, range(1, o.shape[ax]), ax)
        edge[tuple(cut)] = np.maximum(edge[tuple(cut)], ((a != z) & ((a > 0) | (z > 0))) | ((a > 0) & (z > 0) & (np.abs(np.diff(far, axis=ax)) > .07)))
    e = cv2.GaussianBlur(cv2.dilate(edge, np.ones((2, 2))), (3, 3), 0)[..., None]
    im = im * (1 - .85 * e) + np.array(INK, "f4") * .85 * e
    x0, y0, x1, y1 = (int(round(v * k)) for v in box)
    out = np.tile(np.array(BACK, "f4"), (y1 - y0, x1 - x0, 1))
    out[max(0, (int(np.argmax((o == 0).any(1))) if (o == 0).any() else o.shape[0]) - y0):] = FLOOR
    a0, b0, a1, b1 = max(0, x0), max(0, y0), min(im.shape[1], x1), min(im.shape[0], y1)
    here = slice(b0 - y0, b1 - y0), slice(a0 - x0, a1 - x0)
    who = cv2.dilate((o > 0).astype("u1"), np.ones((3, 3)))[b0:b1, a0:a1] > 0      # the bodies and their lines
    people = im[b0:b1, a0:a1]
    out[here] = np.where(who[..., None], out[here], people)    # first the floor with its shadows, then what stands behind, the bodies, and what stands in front
    out = furniture(q, out, box, k, False)
    out[here] = np.where(who[..., None], people, out[here])
    return furniture(q, out, box, k, True).clip(0, 255).astype("u1")


def furniture(q, im, box, k, front):
    """Chairs and tables of the chart, painted as in the line test."""
    if not q["things"]:
        return im
    import numpy as np, skia as sk
    from night import takes
    a = np.dstack([im.clip(0, 255), np.full(im.shape[:2], 255.)]).astype("u1").copy()
    c = sk.Surface(a, colorType=sk.kRGBA_8888_ColorType).getCanvas()
    c.scale(k, k)
    c.translate(-box[0], -box[1])
    first = q["got"][q["names"][0]][q["union"][0]].P["root"]
    q.setdefault("furniture", [chart._thing(q["G"], x, q["cam"], q["eye"], first, q["sc"].light, np) for x in q["things"] if "colour" in x])
    takes.furniture(c, dict(q["out"], things=q["furniture"]), front, k)
    return a[..., :3].astype("f4")


# -------------------------------------------------------------------- the film of a proof
def font(size, bold=False):
    from PIL import ImageFont
    for f, i in (("/System/Library/Fonts/HelveticaNeue.ttc", int(bold)), ("/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf" % ("-Bold" * bold), 0), ("C:/Windows/Fonts/arial%s.ttf" % ("bd" * bold), 0)):
        if Path(f).exists():
            return ImageFont.truetype(f, size, index=i)
    return ImageFont.load_default(size)


COLOUR = {"smooth": (34, 112, 74), "a little jerky": (168, 112, 22), "very jerky": (178, 52, 38), "rests": (90, 90, 90)}


TOP = 72                                                       # points for the words over a picture


def panel(im, title, n, drawn, T, t, wide):
    from PIL import Image, ImageDraw
    h, w = im.shape[:2]
    c = Image.new("RGB", (wide, h + TOP + 38), (250, 249, 246))
    c.paste(Image.fromarray(im), ((wide - w) // 2, TOP))
    g, ink = ImageDraw.Draw(c), COLOUR[n["verdict"]]
    g.text((14, 6), f"{title}: {n['verdict']}", font=font(21, True), fill=ink)
    lines, small = [""], font(14)
    for word in n["says"].split():
        if g.textlength(f"{lines[-1]} {word}", font=small) > wide - 28:
            lines.append("")
        lines[-1] = f"{lines[-1]} {word}".strip()
    for i, line in enumerate(lines[:2]):
        g.text((14, 31 + 17 * i), line, font=small, fill=(96, 92, 86))
    x, y = (lambda f: 18 + (wide - 36) * (f - T[0]) / max(1, T[-1] - T[0])), h + TOP + 20
    g.line((x(T[0]), y, x(T[-1]), y), fill=(200, 196, 188))
    for f in drawn:
        g.line((x(f), y - 8, x(f), y + 8), fill=ink, width=2)
    g.ellipse((x(t) - 5, y - 5, x(t) + 5, y + 5), fill=(30, 30, 30))
    return c


def shown(T):
    """The pictures in the order in which the film shows them: twice as fast as it is, then once slowly."""
    rest = min(16, max(8, len(T) // 4))
    once = [T[0]] * 6 + T + [T[-1]] * rest
    return once * 2 + [T[0]] * 10 + [t for t in T for _ in range(4)] + [T[-1]] * rest


def write(file, pictures, size):
    from night import sound
    p = subprocess.Popen([sound.tool("ffmpeg"), "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{size[0]}x{size[1]}", "-r", str(FPS), "-i", "-",
                          "-pix_fmt", "yuv420p", "-crf", "19", "-preset", "fast", "-movflags", "+faststart", str(file)], stdin=subprocess.PIPE)
    for x in pictures:
        p.stdin.write(x)
    p.stdin.close()
    if p.wait():
        raise chart.Wrong(f"{file} could not be written")


def film(file):
    """One proof: NAME.mp4 (the plans side by side), NAME-alone.mp4 (your plan by itself and without words, for somebody who shall judge it blind), NAME.json."""
    import numpy as np
    file = Path(file).resolve()
    q = bodies(file)
    out = file.parent.parent / "proofs"
    out.mkdir(exist_ok=True)
    P, T = plans(q), q["T"]
    N = {k: numbers(q, v) for k, v in P.items()}
    box, k = frame(q)
    ims = {t: paint(q, t, box, k) for t in T}
    h, w = ims[T[0]].shape[:2]
    wide = max(w, 460) // 2 * 2
    at = lambda v, t: max(x for x in v if x <= t)
    cols = 2 if len(P) == 4 else len(P)
    rows = -(-len(P) // cols)
    H = (h + TOP + 38 + 1) // 2 * 2
    from PIL import Image
    store = {}
    for t in T:
        c = Image.new("RGB", (cols * wide, rows * H), (250, 249, 246))
        for i, (name, v) in enumerate(P.items()):
            c.paste(panel(ims[at(v, t)], NAMES[name], N[name], v, T, t, wide), (i % cols * wide, i // cols * H))
        store[t] = c.tobytes()
    write(out / f"{file.stem}.mp4", (store[t] for t in shown(T)), (cols * wide, rows * H))
    own, w2, h2 = P["plan"], w // 2 * 2, h // 2 * 2
    once = [own[0]] * 6 + [at(own, t) for t in T] + [own[-1]] * 12
    write(out / f"{file.stem}-alone.mp4", (ims[t][:h2, :w2].tobytes() for t in once * 2), (w2, h2))
    Image.frombytes("RGB", (cols * wide, rows * H), store[T[len(T) // 2]]).save(out / f"{file.stem}.jpg", quality=86)
    said = dict(chart=chart.stamp(file), who=q["who"], kind=q["c"].get("kind"), because=q["c"].get("because", ""), pictures=T[-1] - T[0] + 1, size=[cols * wide, rows * H], plans={k: {**N[k], "at_pictures": P[k]} for k in P}, chart_says=[x for x in q["bad"] if "answer the question" not in x], impossible=q["never"])
    (out / f"{file.stem}.json").write_text(json.dumps(said, indent=1, ensure_ascii=False), encoding="utf-8")
    return said


def tell(name, said):
    own = said["plans"]["plan"]
    good = next((k for k in ("studio", "ones") if said["plans"].get(k, {}).get("verdict") == "smooth"), None)
    print(f"{'OK' if own['verdict'] in ('smooth', 'rests') else 'LOOK'} {name}: {own['says']}: {own['verdict']}" + ("" if own["verdict"] in ("smooth", "rests") or not good else f". Smooth with {said['plans'][good]['drawings']} drawings (proof.py use charts/{name}.json {good})"))
    for x in (said["impossible"] + said["chart_says"])[:4]:
        print("  -", x)
    return own["verdict"] in ("smooth", "rests")


# -------------------------------------------------------------------- the page for a person who decides
CHOICES = {"plan": "The plan is good", "studio": "The studio plan", "ones": "Every picture", "other": "The movement itself is wrong"}


def proofs(home):
    """All proofs of a film, the worst first. A chart that was changed after its proof is marked."""
    out = []
    for f in sorted((home / "proofs").glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        if "plans" not in d:
            continue
        c = home / "charts" / f"{f.stem}.json"
        out.append(dict(d, name=f.stem, old=not c.exists() or chart.stamp(c) != d["chart"]))
    if not out:
        raise chart.Wrong(f"{home / 'proofs'} has no proof yet. First: proof.py film {home}/charts/NAME.json")
    return sorted(out, key=lambda d: (("very jerky", "a little jerky", "smooth", "rests").index(d["plans"]["plan"]["verdict"]), d["name"]))


def page(home, desk=False):
    """index.html beside the films: opens with a double click, can be published as it is, and is what the desk shows."""
    e = lambda t: html.escape(str(t))
    about = home / "about.json"
    title = json.loads(about.read_text(encoding="utf-8")).get("title", home.resolve().name) if about.exists() else home.resolve().name
    cards = []
    for d in proofs(home):
        own, seen = d["plans"]["plan"], d.get("viewer")
        offer = [k for k in CHOICES if k in ("plan", "other") or k in d["plans"]]
        cards.append(f'''<article data-name="{e(d["name"])}" data-chart="{e(d["chart"])}"><h2>{e(d["name"].replace("-", " "))}</h2>
<p class="why">{e(" and ".join(w.replace("-", " ").title() for w in d["who"]))}{f": {e(d['because'])}" if d["because"] else ""}</p>
<video src="{e(d["name"])}.mp4" poster="{e(d["name"])}.jpg" width="{d["size"][0]}" height="{d["size"][1]}" muted loop playsinline controls preload="none"></video>
<p class="v {own["verdict"].replace(" ", "-")}">The plan: {e(own["says"])}. <b>{e(own["verdict"])}</b></p>'''
                     + (f'<p class="seen">{e(seen["by"])} watched it without knowing the plan: {e(seen["movement"])}. {e(seen["why"])}</p>' if seen else "")
                     + ('<p class="old">The chart was changed after this proof was made.</p>' if d["old"] else "")
                     + "".join(f'<p class="old">{e(x)}</p>' for x in d["impossible"][:3])
                     + '<div class="choice" role="group">' + "".join(f'<button type="button" data-choice="{k}" aria-pressed="false">{CHOICES[k]}</button>' for k in offer)
                     + '</div><label>A note, if you like<textarea rows="2"></textarea></label></article>')
    text = (HERE.parent / "assets" / "proof" / "page.html").read_text(encoding="utf-8")
    text = text.replace("{{TITLE}}", e(title)).replace("{{CARDS}}", "\n".join(cards)).replace("{{DESK}}", "true" if desk else "false").replace("{{KEPT}}", json.dumps(decisions(home), ensure_ascii=False).replace("</", "<\\/") if desk else "{}")
    if not desk:
        (home / "proofs" / "index.html").write_text(text, encoding="utf-8")
    return text


def decisions(home):
    f = home / "proofs" / "decisions.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def desk(home, patience=60.):
    """A web server for one person on this computer. It gives away the films of the proofs and takes decisions, nothing else."""
    import secrets
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    folder, key, last, lock = (home / "proofs").resolve(), secrets.token_urlsafe(9), [time.time()], threading.Lock()
    names = {d["name"] for d in proofs(home)}

    class Desk(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def say(self, code, body=b"", kind="text/plain; charset=utf-8", **more):
            self.send_response(code)
            for k, v in {"Content-Type": kind, "Content-Length": len(body), "Cache-Control": "no-store", **{k.replace("_", "-"): v for k, v in more.items()}}.items():
                self.send_header(k, str(v))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def mine(self):
            """Only this address with this key: a page of somebody else that is open in the same browser gets nothing."""
            here = f"127.0.0.1:{self.server.server_port}"
            return self.headers.get("Host") == here and self.path.startswith(f"/{key}/") and self.headers.get("Origin", f"http://{here}") == f"http://{here}"

        def do_GET(self):
            if not self.mine():
                return self.say(404)
            last[0], name = time.time(), self.path.split("?")[0].removeprefix(f"/{key}/")
            if name in ("", "index.html"):
                return self.say(200, page(home, desk=True).encode(), "text/html; charset=utf-8")
            f = folder / name
            if f.parent != folder or f.suffix not in (".mp4", ".jpg") or not f.is_file():
                return self.say(404)
            b, kind = f.read_bytes(), "video/mp4" if f.suffix == ".mp4" else "image/jpeg"
            m = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", ""))
            if not m or m[1] == m[2] == "":
                return self.say(200, b, kind, Accept_Ranges="bytes")
            a = int(m[1]) if m[1] else max(0, len(b) - int(m[2]))
            z = min(len(b) - 1, int(m[2])) if m[1] and m[2] else len(b) - 1
            return self.say(206, b[a:z + 1], kind, Accept_Ranges="bytes", Content_Range=f"bytes {a}-{z}/{len(b)}") if a <= z else self.say(416, Content_Range=f"bytes */{len(b)}")

        do_HEAD = do_GET

        def do_POST(self):
            n = int(self.headers.get("Content-Length") or 0)
            if not self.mine() or n > 100_000:
                return self.say(404)
            last[0] = time.time()
            if self.path.endswith("/done"):
                self.say(200, b"ok")
                threading.Thread(target=self.server.shutdown, daemon=True).start()
                return
            try:
                q = json.loads(self.rfile.read(n))
                assert q["name"] in names and q.get("choice") in (None, *CHOICES)
                row = {"choice": q.get("choice"), "note": str(q.get("note", ""))[:4000], "chart": str(q.get("chart", ""))[:80], "at": time.strftime("%Y-%m-%d %H:%M")}
            except (ValueError, KeyError, TypeError, AssertionError):
                return self.say(400)
            with lock:
                new = folder / "decisions.new"
                new.write_text(json.dumps({**decisions(home), q["name"]: row}, indent=1, ensure_ascii=False), encoding="utf-8")
                new.replace(folder / "decisions.json")
            return self.say(200, b"ok")
    with ThreadingHTTPServer(("127.0.0.1", 0), Desk) as server:
        server.daemon_threads = True

        def watch():
            while time.time() - last[0] < patience * 60:
                time.sleep(2)
            server.shutdown()
        threading.Thread(target=watch, daemon=True).start()
        print(f"The desk is open: http://127.0.0.1:{server.server_port}/{key}/\nOnly this computer can open it. It closes with \"I am done\", or when nobody has touched it for {patience:.0f} minutes.", flush=True)
        try:
            server.serve_forever(.2)
        except KeyboardInterrupt:
            pass
    return decided(home)


def decided(home):
    """The answers as orders. Whatever stands in a note are the words of the client."""
    A, P = decisions(home), {d["name"]: d for d in proofs(home)}
    todo = 0
    for n, d in P.items():
        q = A.get(n, {})
        choice, own = q.get("choice"), d["plans"]["plan"]
        if d["old"]:
            line, todo = f"the chart has changed since. Again: proof.py film charts/{n}.json", todo + 1
        elif choice in ("studio", "ones"):
            line, todo = f"{CHOICES[choice].lower()} -> proof.py use charts/{n}.json {choice}", todo + 1
        elif choice == "other":
            line, todo = "the movement itself is wrong -> new poses in the chart, then a new proof", todo + 1
        elif choice == "plan":
            line = "the plan stays" + ("" if own["verdict"] in ("smooth", "rests") else f", although it is {own['verdict']}")
        elif own["verdict"] in ("smooth", "rests"):
            line = "nobody has decided, and the numbers are good: the plan stays"
        else:
            line, todo = f"nobody has decided, and it is {own['verdict']} -> more drawings, or another way", todo + 1
        print(f"{'OK  ' if '->' not in line and 'Again' not in line else 'LOOK'} {n}: {line}" + (f"\n       they wrote: {q['note']}" if q.get("note") else ""))
    print(f"{len(P)} movements, {todo} to do")
    return int(todo > 0)


def share_of(q, who, t, a, b):
    """How much of its way from the key at a to the key at b the body has done at t, by the measure of the charts (chart._times): on the planned way, without the arms that swing after it."""
    import numpy as np
    p = q["people"][q["names"][who]]
    P = [p.m.at(float(k)).P for k in (a, np.interp(t, p.ts, [p.when[k] for k in p.ts]), b)]
    x, y, z = (np.array([v[j] for j in ("head", "root", "wrist.L", "wrist.R", "lowerarm01.L", "lowerarm01.R", "lowerleg01.L", "lowerleg01.R", "foot.L", "foot.R")]) for v in P)
    go, rest = np.linalg.norm(y - x, axis=1).sum(), np.linalg.norm(y - z, axis=1).sum()
    return float(go / max(go + rest, 1e-9))


def write_plan(file, c, want, q):
    """Other drawings for a chart. Key drawings always stay. A drawing that comes between two others lies on the way that the body takes (q: its bodies), never before the one ahead of it or behind the next."""
    hold = lambda r: r.get("pose") is not None or r["is"] in chart.KEYS or r["is"] == "breakdown" or r.get("name")
    turning = lambda r: bool(r.get("pose")) or not 0 <= r.get("share", .5) <= 1      # here a stretch ends and the next one begins at 0: a pose, the way back before it, the bit too far
    for who, d in enumerate([c, *c.get("and", ())]):
        if not d.get("drawings"):
            continue
        rows = d["drawings"]
        at, way = [r["at"] for r in rows], any("share" in r for r in rows)
        new = [r for r in rows if r["at"] in want or hold(r)]
        for t in (t for t in sorted(want) if t not in at and at[0] + int(rows[0].get("hold", 0)) < t < at[-1]):
            i = next(i for i, x in enumerate(at) if x > t)
            if t <= at[i - 1] + int(rows[i - 1].get("hold", 0)):
                continue                                       # inside a pause
            a, b = 0. if turning(rows[i - 1]) else rows[i - 1].get("share", 0.), 1. if turning(rows[i]) else rows[i].get("share", 1.)
            r = {"at": t, "is": "between"}
            if way:                                            # charts on curves, walks and runs have no shares: there the body knows its way by itself
                z, y = next((k["at"] for k in reversed(rows[:i]) if turning(k)), at[0]), next((k["at"] for k in rows[i:] if turning(k)), at[-1])
                low, high = min(a, b), max(a, b)
                r["share"] = round(min(high - .01 * (high - low), max(low + .01 * (high - low), share_of(q, who, t, z, y))), 3)
            new.append(r)
        d["drawings"] = sorted(new, key=lambda r: r["at"])
    Path(file).write_text(chart.text(c), encoding="utf-8")


def use(file, plan):
    """Writes the drawings of another plan of the proof into the chart."""
    c = json.loads(Path(file).read_text(encoding="utf-8"))
    q = bodies(file)
    want = plans(q).get(plan)
    if want is None:
        raise chart.Wrong(f"{plan}? For this chart there are: {', '.join(k for k in plans(q) if k != 'plan')}")
    was = len(c["drawings"])
    write_plan(file, c, set(want), q)
    print(f"{file}: {was} -> {len(c['drawings'])} drawings")
    return chart.main(["check", str(file)])


# -------------------------------------------------------------------- nobody is there to look
QUESTION = """This is a rough 3D test of one movement for a cartoon, shown before anybody draws it. Plain grey figures, no faces: that is meant to be so. It is shown twice in a row at its true speed, 24 pictures a second.
Look only at how the movement goes on from picture to picture. Judge what you see, do not guess what would be polite.
Answer with JSON only, nothing before or after it:
{"positions": how many DIFFERENT body positions you can tell apart in the first of the two rounds, while something moves (a whole number), "movement": "smooth" or "a little jerky" or "very jerky", "approve": true if this movement may go to the artists as it is, false if it needs more drawings first, "why": one sentence}"""


def weigh(seen, own):
    """(does the plan pass, what to add). Ten blind answers about two slow movements: at 3, 6 and 24 drawings a second the viewer and the numbers said the same; at 12 it always saw "a little jerky", and studios animate most acting on 12."""
    good = own in ("smooth", "rests")
    if seen == "smooth":
        return True, "" if good else f" (The numbers say {own}: look at it yourself)"
    if seen == "a little jerky" and good:
        return True, " (It says so of everything that has a new drawing on every second picture, and most films live on that. More drawings only for what is large, fast or important)"
    return False, f" (The numbers say {own}: look at the clip itself before you say that the viewer is wrong)" if good else ""


def ask(home, send, who=None):
    """Every proof blind: the viewer gets the plan alone, under a number, and is not told how many drawings it has."""
    import critics as cr
    from concurrent.futures import ThreadPoolExecutor
    s, path = cr.settings(home / "critics.json" if (home / "critics.json").is_file() else None)
    able = [c for c in s["critics"] if "clip" in c["views"] and c["how"] == "command" and cr.usable(c) and who in (None, c["name"])]
    if not able:
        raise chart.Wrong(f"nobody in {path} may watch clips now. Turn one on (\"on\": true) with the yes of the client, or give proofs/NAME-alone.mp4 to somebody by hand")
    c = able[0]
    open_ = [d for d in proofs(home) if not d["old"] and "viewer" not in d]
    if not open_:
        print("OK every proof has been watched")
        return 0
    if not send:
        print(f"LOOK nothing was sent. With --send {len(open_)} grey clips, without a name and without any drawing of the film, go to {c['maker']} ({c['name']})")
        return 1
    say = re.sub(r"(\bFPS |frame rate of )\d+", r"\g<1>24", c.get("say", "")).replace("['frames', 'audio'], so that you hear it as well", "['frames']")

    def one(i, d):
        import shutil
        folder = home / "proofs" / "asked" / f"{i:02d}"
        folder.mkdir(parents=True, exist_ok=True)
        shutil.copy(home / "proofs" / f"{d['name']}-alone.mp4", folder / "film.mp4")
        page_, out = folder / "sent.txt", folder / "raw.txt"
        page_.write_text(f"{say} The film: film.mp4. Open nothing else, ask nobody, change no file.\n\n{QUESTION}".lstrip(), encoding="utf-8")
        text, why = cr.call(c, page_, [folder / "film.mp4"], folder, out, 60 * c.get("minutes", 10))
        out.write_text(text or why, encoding="utf-8")
        try:
            a = json.loads(re.search(r"\{.*\}", text, re.S)[0])
            a = dict(by=c["maker"], positions=int(a["positions"]), movement=str(a["movement"]), approve=a["approve"] is True, why=str(a["why"])[:300])
            assert a["movement"] in ("smooth", "a little jerky", "very jerky")
        except (TypeError, ValueError, KeyError, AssertionError):
            print(f"LOOK {d['name']}: no usable answer. {why}")
            return 1
        f = home / "proofs" / f"{d['name']}.json"
        f.write_text(json.dumps({**json.loads(f.read_text(encoding="utf-8")), "viewer": a}, indent=1, ensure_ascii=False), encoding="utf-8")
        good, more = weigh(a["movement"], d["plans"]["plan"]["verdict"])
        print(f"{'OK  ' if good else 'LOOK'} {d['name']}: {a['movement']}, {a['positions']} positions. {a['why']}{more}", flush=True)
        return int(not good)
    with ThreadPoolExecutor(max(1, c.get("at_once", 1))) as pool:
        return max(pool.map(lambda x: one(*x), enumerate(open_, 1)))


def main(a):
    if not a or a[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    word, rest = a[0], [x for x in a[1:] if not x.startswith("--")]
    if word == "film":
        if not rest:
            raise chart.Wrong("proof.py film FILM/charts/NAME.json ...")
        good = True
        for f in rest:
            c = chart.load(f)
            if chart.is_pose(c) or c.get("kind") == "bend":
                print(f"OK {Path(f).stem}: {'one held drawing' if chart.is_pose(c) else 'a small bend of a finished drawing'}, there is no plan to prove")
                continue
            said = film(f)
            good &= bool(said) and tell(Path(f).stem, said)
        return int(not good)
    if word == "use":
        if len(rest) != 2:
            raise chart.Wrong("proof.py use FILM/charts/NAME.json studio, ones or keys")
        return use(*rest)
    if word in ("page", "desk", "decided", "ask"):
        home = Path(rest[0] if rest else ".")
        if word == "page":
            page(home)
            print(f"{(home / 'proofs' / 'index.html').resolve()}: open it, or publish the folder proofs")
            return 0
        return desk(home) if word == "desk" else decided(home) if word == "decided" else ask(home, "--send" in a)
    raise chart.Wrong(f"{word}? There are: film, page, desk, decided, use, ask")


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    try:
        sys.exit(main(sys.argv[1:]))
    except (chart.Wrong, FileNotFoundError) as e:
        print(f"CANNOT RUN: {e}")
        sys.exit(2)
