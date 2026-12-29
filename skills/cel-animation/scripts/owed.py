#!/usr/bin/env python3
"""What a storyboard owes to whoever draws after it: what each hand does, how a body stands when it acts, what lies at the neck, which real picture the hair of another time is taken from, who the people of a crowd are,
where the light of a place comes from, and who stands where. The gates of the plan refuse it when it is missing (gates/owes.py), and line.py writes it into the order of whoever draws. So nobody has to remember it.
Asked is only what nobody has drawn yet: a finished drawing is looked at by others.

    owed.py FILM [SCENE ...]      what is still missing, and for every hand of the plan which side of it one sees

Where it stands in the storyboard: "detail", "folds", "bare" (detail.py), "hands", "poses", "crowd" and "fluid" in a shot (all but "fluid" in a set-up hold for all its shots), "neck" and "model" of everybody in the start of "states", "places" and "crowds" at the top.
What each of them looks like: FORMS, below. The refusal shows it too. What was said once for a person, a place or a crowd holds for all later scenes. Ends with 0 = nothing is missing, 1 = something is, 2 = CANNOT RUN."""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import gzip
import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import board
import composed
import detail
from material import Material, Wrong, read

SIX = ("up", "down", "in", "out", "front", "back")             # as the person has it. in: towards the middle of the own body; front: away from the chest
WAIST, FILLS = .30, .70                                        # a head smaller than this part of the picture: one sees the body to the waist or farther; a head larger than that fills the picture
ROW, FLAT, SHOULDER = .12, board.DEPTH, .5                           # gaps between people that differ by less are equal; heads that differ by less stand in one plane; metres from shoulder to shoulder
LAPS = {"covered": "something lies over it or stands before it: a table, a desk, the back of a chair, an armrest, somebody in front. The hands lie on that or hold something on it", "below": "it lies under the edge of the picture, which ends at the waist, and the hands come up into it",
        "above": "the camera stands higher than the heads and looks down on it", "side": "one sees them from the side, or turned so far that the near thigh covers the other one, and the body leans", "open": "from the front with both thighs: the hardest view there is, only where the stiffness is the point, and the plan says why"}
HAND, LARGE, SMALL = .8, 1 / 12, .06                           # a hand against its head; a hand higher than this part of the picture gets a line of its own; smaller heads belong to the place (gates/idle.py)
STANDS, FRONT, LONG = 5, 9, 4.                                 # things in a place that are named; whole people in a crowd; seconds after which somebody in a crowd does something
SHOTS = 2                                                      # a place with more shots than this needs a floor plan
NECKS = {"shut": "stands and is closed, tight round the neck", "lies": "a collar that lies on the coat or runs down to the shoulder", "open": "stands open, and each side ends in a clear corner that points outwards", "none": "no collar: a neckline"}
FORMS = {
    "hands": {"hands": {"ben": {"turned": -40, "left": {"does": "turns the watch to his face, as every evening: it says what he will not say", "for": "ann: she has asked for the bus", "touch": "touches nothing; the thumb lies on the first finger, the others hang", "palm": "back", "points": "in",
                                                        "arm": "from the lower right, the elbow at the ribs", "fingers": "loose and bent, the little finger a little off"}, "right": "none: it hangs below the edge of the picture"}}},
    "address": {"detail": "the hand: the letter shakes in it", "folds": {"elbow": "the arm is bent and holds the letter up"}, "bare": "his coat, the sleeves and the wall"},
    "poses": {"poses": {"ann": [{"pose": "sunk together on the bench, chin low", "weight": "on the seat, the feet carry nothing", "turned": [40, 55], "elbows": "left on the thigh, right against the ribs", "seat": "the thighs lie level and flat, the skirt pulls over both knees", "lap": "covered: her bag stands on it, both hands on the clasp"},
                                {"pose": "half up, nose over the toes", "weight": "on both feet, the heels just off", "turned": [40, 30], "elbows": "behind the back, pushing off"}]}},
    "neck": {"states": {"start": {"ben": {"neck": "open: a shirt without a tie, two corners as far as the collarbone"}}}},
    "model": {"states": {"start": {"judge": {"model": "models/judge-1.jpg: the whiskers run from the ear to the corner of the mouth, short and flat"}}}},
    "places": {"places": {"stop": {"light": "from the one lamp at the left edge, warm, low", "dark": "the wall behind the bench and the road out of the town", "stands": ["the bench", "the sign", "the lamp"], "free": "the kerb between the bench and the sign"}}},
    "crowds": {"crowds": {"the market": {"the baker": {"look": "round, flour on the left sleeve", "habit": "weighs everything in his hand"}}}},
    "crowd": {"crowd": {"of": "the market", "front": ["the baker", "the twins", "the smith"], "knots": [["the baker", "the twins"], ["the smith"]], "behind": "14 more in two dense groups, darker, the same people in other clothes", "free": "the way from the gate to the fountain", "does": {"the baker": "turns his head first"}}}}
MANY = re.compile(r"\b(crowds?|crowded|guests|audience|spectators|onlookers|bystanders|passengers|soldiers|troops|regiment|army|choir|procession|parade|mob|congregation|(?:hundreds|thousands|dozens) of|(?:a row|rows) of (?:people|heads|men|women|children|faces))\b", re.I)
OLD = re.compile(r"\b(whiskers|side-?burns|mutton ?chops|m(?:o)?ustaches?|wigs?|powdered|bonnets?|turbans?|helmets?|crowns?|tiaras?|veils?|wimples?|tricornes?|shakos?|top-?knots?|headdress(?:es)?|ruffs?|top hats?)\b", re.I)

many = lambda t: len(re.findall(r"[^\W_]+", str(t or "")))     # words
form = lambda k: json.dumps(FORMS[k], ensure_ascii=False)
said = lambda t: str(t).strip().rstrip(".")
first = lambda t: (re.findall(r"[a-z]+", str(t).lower()) or [""])[0]


def scene(M, key):
    import cards
    known = M.__dict__.setdefault("_owed", {})                 # every place is asked over the whole film
    if key not in known:
        known[key] = cards.program("plans").Scene(M, key)
    return known[key]


def scenes(M, keys=()):
    return [c for f, _ in M.boards() if not keys or f.stem in keys for c in [scene(M, f.stem)] if c.ok]


# ---------------------------------------------------------------- is it drawn already?
def drawn(M, q):
    """Is there a drawing for this row of a person? A grey line test is none."""
    known, t = M.__dict__.setdefault("_drawn", {}), q.get("take")
    if not t:
        return bool(q.get("drawing")) or (M.home / "people" / f"{q.get('who')}.py").is_file()
    if t not in known:
        f = M.take_file(t)
        known[t] = f.is_file() and b'"rough":true' not in gzip.open(f).read(4000).replace(b" ", b"")
    return known[t]


def waits(M, c, i, who):
    """Does somebody still have to draw this person in this shot?"""
    rows = [q for q in c.rows(i) if q["who"] == who]
    return not rows or not all(drawn(M, q) for q in rows)


def painted(M, name):
    return any((M.home / "places" / f"{name}{e}").is_file() for e in (".py", ".json", ".png"))


def ready(M, c, i):
    """Is everything of this shot drawn, people, things and place?"""
    T = {q.get("thing") for q in board.rows_of(c.setup(i), c.shots[i], "things", "thing")}
    return not any(waits(M, c, i, w) for w in c.seen(i)) and painted(M, board.painting(c.setup(i))) and all(any((M.home / "things" / f"{t}{e}").is_file() for e in (".py", ".png")) for t in T)


# ---------------------------------------------------------------- which side of a hand does one see?
def way(word, turned, which):
    """One of the six words as a direction in the picture: x to the right, y up, z to us. turned: 0 looks at us, -90 to the left edge, 90 to the right one, 180 away from us."""
    a = math.radians(turned)
    front, right = (math.sin(a), 0., math.cos(a)), (-math.cos(a), 0., math.sin(a))
    out = right if which == "right" else tuple(-v for v in right)
    v = {"up": (0., 1., 0.), "front": front, "out": out}.get({"down": "up", "back": "front", "in": "out"}.get(word, word))
    return tuple(-x for x in v) if word in ("down", "back", "in") else v


def side(which, turned, palm, points):
    """-> (is this the arm nearer to us? None: both are as near, what one sees of the hand). The commonest mistake of all in a drawn hand, so nobody has to work it out: palm and fingers are said as the person has them, and the rest follows."""
    n, d = way(palm, turned, which), way(points, turned, which)
    cross = lambda a, b: a[0] * b[1] - a[1] * b[0]             # towards us
    t = cross(d, n) if which == "right" else cross(n, d)       # the thumb
    V = {"the palm": n[2], "the back of the hand": -n[2], "the edge with the thumb": t, "the edge with the little finger": -t, "the fingertips, it points at us": d[2], "the wrist, it points away from us": -d[2]}
    best = [k for k in sorted(V, key=V.get, reverse=True) if V[k] > .38][:2]
    near = way("out", turned, which)[2]
    return None if abs(near) < .2 else near > 0, best[0] + (f", and some of {best[1].partition(',')[0]}" if len(best) > 1 else "")


def floor(M, c, i):
    """(the floor plan of this place, the view of it that this shot shows), or (None, None)"""
    u = c.setup(i)
    P, name = read(M.home / "places" / f"{u.get('place')}.plan.json"), board.painting(u)
    return (P, name.removeprefix(f"{u.get('place')}_")) if isinstance(P, dict) else (None, None)


def camera(P, view):
    """Where a view of a floor plan stands, which way it looks (one metre long), how far it looks, how many metres it sees there"""
    v = (P.get("views") or {}).get(view)
    if not isinstance(v, dict) or not v.get("from"):
        return None
    a, b = spot(P, v["from"]), spot(P, v.get("to"))
    if a is None or b is None or (far := math.dist(a, b)) < .01:
        return None
    return a, ((b[0] - a[0]) / far, (b[1] - a[1]) / far), float(v.get("distance", far)), float(v.get("wide") or (far * 36 / v["lens"] if v.get("lens") else 3.84))


def spot(P, q):
    """A place of the floor plan in metres: [x, y], or the name of somebody or something that stands there"""
    if isinstance(q, str):
        m = (P.get("people") or {}).get(q)
        q = (m.get("at") if isinstance(m, dict) else m) or next((v for t in P.get("things") or () for k, v in t.items() if k == q and isinstance(v, list)), None)
    return tuple(map(float, q[:2])) if isinstance(q, (list, tuple)) and len(q) > 1 and all(isinstance(v, (int, float)) for v in q[:2]) else None


def seen_at(P, view, at):
    """(x in the painting, 0 its left edge and 1 its right one; metres before the camera) of a spot of the floor plan. None: nobody knows this view"""
    if (k := camera(P, view)) is None or at is None or P["views"][view].get("goes"):      # a painting for a camera that walks along is longer than the others
        return None
    a, f, far, wide = k
    d = at[0] - a[0], at[1] - a[1]
    deep = d[0] * f[0] + d[1] * f[1]
    return (.5 + (d[0] * f[1] - d[1] * f[0]) * far / (max(deep, .05) * wide), deep)


def by_the_floor(M, c, i, who):
    """To which side somebody is turned on the screen, as the floor plan has it ("faces")"""
    P, view = floor(M, c, i)
    m = ((P or {}).get("people") or {}).get(who)
    if P is None or (k := camera(P, view)) is None or not m or (at := spot(P, who)) is None:
        return None
    faces = m.get("faces") if isinstance(m, dict) else m[2] if len(m) > 2 else None
    turn = {"south": 0, "southeast": 45, "east": 90, "northeast": 135, "north": 180, "northwest": -135, "west": -90, "southwest": -45}.get(faces, faces)
    if not isinstance(turn, (int, float)):
        to = spot(P, turn)
        if to is None or to == at:
            return None
        turn = math.degrees(math.atan2(to[0] - at[0], at[1] - to[1]))
    d, f = (math.sin(math.radians(turn)), -math.cos(math.radians(turn))), k[1]
    return round(math.degrees(math.atan2(d[0] * f[1] - d[1] * f[0], -(d[0] * f[0] + d[1] * f[1]))))


def turned(M, c, i, who):
    """To which side the shoulders of somebody are turned in this shot: as the plan says it, else as the chart of the movement has it, else the floor plan. None: nobody has said it."""
    for q in (c.shots[i], c.setup(i)):
        h = (q.get("hands") or {}).get(who)
        if isinstance(h, dict) and isinstance(h.get("turned"), (int, float)):
            return h["turned"]
        for p in poses_of(q, who):
            t = p.get("turned")
            t = t[-1] if isinstance(t, list) and t else t
            if isinstance(t, (int, float)):
                return t
    for q in c.rows(i):
        t = ((read(M.home / "charts" / f"{q.get('take')}.json") or {}).get("seen") or {}).get("looks") if q["who"] == who else None
        if isinstance(t, (int, float)):
            return -t if q.get("mirror") else t
    return by_the_floor(M, c, i, who)


# ---------------------------------------------------------------- hands
def large(M, c, i, who):
    """How high a hand of this person is, as a part of the picture. None: the storyboard has no head of them in this shot, so a hand or a back is all one sees."""
    u, s = c.setup(i), c.shots[i]
    h, a, z = (u.get("heads") or {}).get(who), u.get("camera"), s.get("to")
    if h is None:
        return None
    try:
        big = board.large(M.home, who)[0]
    except Exception:                                          # somebody is at work on this figure
        big = 1.
    return HAND * h / big * (max(1., a[2] / z[2]) if isinstance(a, list) and isinstance(z, list) and len(z) > 2 and z[2] else 1.)


def hands_of(c, i, who):
    """{"left": .., "right": ..} as the plan has them: the set-up, and over it the shot. "both": the two of them do the same."""
    out = {}
    for q in (c.setup(i).get("hands"), c.shots[i].get("hands")):
        v = q.get(who) if isinstance(q, dict) else None
        if isinstance(v, str):
            v = {"both": v}
        if isinstance(v, dict):
            both = v.get("both")
            out.update({k: x for k in ("left", "right") if (x := v.get(k, both)) is not None})
    return out


def holds(c, i, who):
    """{"left": thing}: what is in the picture and in a hand of this person"""
    out = {}
    for t in board.rows_of(c.setup(i), c.shots[i], "things", "thing"):
        name = t.get("name", t.get("thing"))
        if t.get("hand") == who:
            out[t.get("which", "right")] = name
        for h in t.get("held") or ():
            w, _, k = str(h[1]).rpartition(" ") if isinstance(h, list) and len(h) > 1 and isinstance(h[1], str) else ("", "", "")
            if w == who and k in ("left", "right", "both"):
                out.update({x: name for x in (("left", "right") if k == "both" else (k,))})
    return out


def full(v):
    """An answer that is whole in two words: "hands not seen" ("out"), "arms down" ("down"). A hand that does nothing is the usual case and needs no excuse. "" = no such answer"""
    if not isinstance(v, str):
        return ""
    return "out" if none(v) or re.match(r"\s*(both )?((hands?|arms?) )?not (to be )?seen\b", v, re.I) else "down" if re.match(r"\s*(both )?((hands?|arms?) )?(hangs? )?down\b", v, re.I) else ""


def none(v):
    """Is this a hand that is not in the picture, with the reason?"""
    return isinstance(v, str) and bool(re.match(r"\s*none\b", v, re.I)) and many(v) > 3


def hands(M, c):
    """[(shots, what is wrong)]: every person whose hands are larger than a twelfth of the picture gets a line for each of them, or the word that there is none, and why"""
    out = []
    for i in range(len(c.shots)):
        for who in sorted(c.seen(i)):
            size = large(M, c, i, who)
            if size is not None and size < LARGE or not waits(M, c, i, who):
                continue
            H, held, n = hands_of(c, i, who), holds(c, i, who), c.name(i)
            if lost := [k for k in ("left", "right") if not H.get(k)]:
                out.append(([c.names[i]], f"{n}: nobody has said what the {' and the '.join(lost)} hand{'s' * (len(lost) > 1)} of {who} {'do' if len(lost) > 1 else 'does'}"))
            for k, v in H.items():
                if isinstance(v, str):
                    if not full(v):
                        out.append(([c.names[i]], f"{n}, {who} {k}: \"{v[:60]}\" is no line. A hand that is not in the picture: \"none: and why\" or \"hands not seen\"; one that hangs and does nothing: \"arms down\""))
                    elif k in held and full(v) == "out":
                        out.append(([c.names[i]], f"{n}, {who} {k}: there is no such hand, says the plan, but it holds the {held[k]}, and that is in the picture"))
                    continue
                bad = [x for x, least in (("does", 5), ("touch", 4), ("arm", 3), ("fingers", 2)) if many(v.get(x)) < least] if isinstance(v, dict) else ["everything"]
                if isinstance(v, dict):
                    odd = [f"\"{x}\" is one of {', '.join(SIX)}, not {v.get(x)!r}" for x in ("palm", "points") if v.get(x) not in SIX]
                    if not odd and way(v["palm"], 0, k) in (way(v["points"], 0, k), tuple(-x for x in way(v["points"], 0, k))):
                        odd = [f"the palm cannot face {v['palm']} while the fingers point {v['points']}: they stand across each other on every hand"]
                    if not odd and turned(M, c, i, who) is None:
                        odd = [f"to which side is {who} turned? \"turned\": 0 looks at us, -90 to the left edge, 90 to the right one"]
                    bad = [f"{', '.join(bad)}: too short or missing"] * bool(bad) + odd
                if bad:
                    out.append(([c.names[i]], f"{n}, {who} {k}: {'; '.join(bad)}"))
    return out


WILD = re.compile(r"\b(fl[iu]ngs?|flinging|flails?|flailing|flaps?|flapping|gesticulat\w*|gestures? (?:wildly|widely|broadly|a lot)|waves?|waving|windmills?|(?:chops?|slices?|cuts?|saws?) the air|(?:throws?|spreads?|stretches|raises?|lifts?) (?:up |out )?(?:both |his |her |their |the )*(?:arms|hands)(?: up| out| wide| apart)?|(?:arms|hands) (?:fly|flying|thrown|spread|outstretched|wide|high|up in the air))\b", re.I)
SHOW = re.compile(r"\b(effect|emphasis|emphasi[sz]\w*|expressive\w*|expression|livel\w+|dynamic\w*|dramatic\w*|interesting|underlin\w*)\b", re.I)      # that is for us, and not for anybody in the scene
US = re.compile(r"\b(audience|viewers?|camera|us|nobody|no one|effect)\b", re.I)


def purpose(t):
    """"for" of a hand: whom in the scene it is for, a colon, and what in the scene makes it. -> what is wrong with it, or "" """
    who, _, why = str(t or "").partition(":")
    if not str(t or "").strip():
        return "for whom? It does not say"
    if not who.strip() or many(why) < 3:
        return f'"{str(t)[:50]}" needs both: for whom, a colon, and what in the scene makes the hand do it'
    return f'"{str(t)[:50]}" is for effect. A gesture comes out of the scene, for somebody in it; else the arms are down' if US.search(who) or SHOW.search(why) else ""


def purposes(M, c):
    """[(shots, what is wrong)]: every hand that does something does it for somebody, out of the scene. Hands that are not seen and arms that hang are whole answers."""
    out = []
    for i in range(len(c.shots)):
        for who in sorted(c.seen(i)):
            size = large(M, c, i, who)
            if size is not None and size < LARGE or not waits(M, c, i, who):
                continue
            out += [([c.names[i]], f"{c.name(i)}, {who} {k}: {bad}") for k, v in hands_of(c, i, who).items() if isinstance(v, dict) and (bad := purpose(v.get("for")))]
    return out


def flying(M, c):
    """[(shots, words)]: arms that fly about in the plan, and nothing says for whom. Only a hint: words can be meant otherwise. A dance or a fight ("fluid") is not asked."""
    out = []
    for i in range(len(c.shots)):
        for who in sorted(c.seen(i)) if not c.shots[i].get("fluid") else ():
            if not waits(M, c, i, who):
                continue
            H = [v for v in hands_of(c, i, who).values() if isinstance(v, dict)]
            said_so = any(v.get("for") and not purpose(v["for"]) for v in H)
            T = [str(v.get(x) or "") for v in H for x in ("does", "arm") if purpose(v.get("for"))] + [str(p.get(x) or "") for p in poses_of(c.shots[i], who) or poses_of(c.setup(i), who) for x in ("pose", "elbows") if not said_so and purpose(p.get("for"))]
            if m := next((m for t in T if (m := WILD.search(t))), None):
                out.append(([c.names[i]], f"{c.name(i)}, {who}: \"{m[0]}\""))
    return out


# ---------------------------------------------------------------- where does the drawing go?
def address_of(c, i):
    """detail, folds and bare as the plan has them: the set-up, and over it the shot"""
    return {k: v for k in ("detail", "folds", "bare") if (v := c.shots[i].get(k) or c.setup(i).get(k))}


def address(M, c):
    """[(shots, what is wrong)]: every shot with somebody in it whom nobody has drawn yet names the one place that gets the drawing, what pulls the folds, and what stays empty (detail.py)"""
    return [([c.names[i]], f"{c.name(i)}: {'; '.join(F)}") for i in range(len(c.shots)) if any(waits(M, c, i, w) for w in c.seen(i)) and (F := detail.faults(address_of(c, i), True))]


# ---------------------------------------------------------------- bodies that act
def poses_of(q, who):
    v = q.get("poses") if isinstance(q, dict) else None
    v = v.get(who) if isinstance(v, dict) else None
    return [p for p in (v if isinstance(v, list) else [v]) if isinstance(p, dict)]


def acts(c, i, who):
    """Does the body of this person do something in this shot? The shot gives them another take than the set-up, a take begins in it, or the ledger changes their posture or a hand."""
    s = c.shots[i]
    a, z = s["first"], s["stop"]
    mine = [q for q in s.get("people") or () if q.get("who") == who and not q.get("out")]
    begins = lambda q: isinstance(q.get("from"), (int, float)) and abs(q["from"]) < 9999 and q["from"] < z - a
    return any("take" in q and abs(q.get("from", 0)) < 9999 or q.get("then") or begins(q) for q in mine) or any(x.get("who") == who and x.get("what") in ("posture", "left hand", "right hand") and a <= x.get("at", -1) < z for x in (c.b.get("states") or {}).get("changes") or ())


def postures(c, i, who):
    """The postures of this person in this shot, in their order"""
    s = c.shots[i]
    at = [s["first"] + 2, *(x["at"] for x in (c.b.get("states") or {}).get("changes") or () if x.get("who") == who and s["first"] <= x.get("at", -1) < s["stop"]), s["stop"] - 1]
    return list(dict.fromkeys(str((c.states(f).get(who) or {}).get("posture") or "") for f in at))


def sits(c, i, who):
    return any(re.match(r"\s*sit", p, re.I) for p in postures(c, i, who))


def poses(M, c):
    """[(shots, what is wrong)]: whoever acts, and everybody who is seen to the waist or farther, has key poses in words. A body that does something is what a real frame shows; a row of people who stand is what nobody has thought about"""
    out = []
    for i in range(len(c.shots)):
        for who in sorted(c.seen(i)):
            head, act = (c.setup(i).get("heads") or {}).get(who, 1), acts(c, i, who)
            if head < SMALL or not act and head > WAIST or not waits(M, c, i, who):
                continue
            P, n, least = poses_of(c.shots[i], who) or poses_of(c.setup(i), who), c.name(i), min(2, len(postures(c, i, who)))
            if not P and not act:
                out.append(([c.names[i]], f"{n}: one sees {who} to the waist or farther, and nobody has said what the body does (one pose, in the shot or in its set-up)"))
            elif len(P) < least:
                out.append(([c.names[i]], f"{n}: {who} acts and has no key pose" if not P else f"{n}: the posture of {who} changes, so there are two key poses at least, before and after"))
            for k, p in enumerate(P, 1):
                t = p.get("turned")
                bad = [x for x, short in (("pose", 3), ("weight", 2), ("elbows", 2)) if many(p.get(x)) < short]
                bad += ["turned (hips and shoulders, in degrees)"] * (not (isinstance(t, list) and len(t) == 2 and all(isinstance(v, (int, float)) and abs(v) <= 180 for v in t)))
                if bad:
                    out.append(([c.names[i]], f"{n}, {who}, pose {k}: {', '.join(bad)} too short or missing"))
            if P and sits(c, i, who) and not any(many(p.get("seat")) > 3 for p in P):
                out.append(([c.names[i]], f"{n}: {who} sits, and no pose says what the seat does to thighs and clothes (\"seat\")"))
            if P and head <= WAIST and all(re.match(r"\s*sit", q, re.I) for q in postures(c, i, who)) and [w := next((str(p["lap"]) for p in P if p.get("lap")), "")] and (first(w) not in LAPS or many(w) < (8 if first(w) == "open" else 4)):
                out.append(([c.names[i]], f"{n}: {who} sits, and what covers the lap? (\"lap\"" + (f", not {w[:50]!r})" if w else ")")))
    return out


# ---------------------------------------------------------------- necks, and faces of another time
def told(M, c, key):
    """{who: words} of one field in the start of "states", in this storyboard or an earlier one. What was said once holds."""
    out = {}
    for f, b in M.boards():
        S = (b.get("states") or {}).get("start") if isinstance(b, dict) and isinstance(b.get("states"), dict) else None
        out.update({w: str(v[key]).strip() for w, v in (S or {}).items() if isinstance(v, dict) and str(v.get(key) or "").strip()})
        if f.stem == c.key:
            break
    return out


def once(M, c, name, of):
    """{who or where: all their shots in the film} of what somebody still has to draw, and only for the first scene that shows it: one person and one place are asked about once, and until the answer is there all of these shots wait."""
    known = M.__dict__.setdefault("_once", {})
    if name not in known:
        known[name] = {}
        for q in scenes(M):
            for i in range(len(q.shots)):
                for x in of(q, i):
                    known[name].setdefault(x, []).append((q.key, q.names[i]))
    return {x: [s for _, s in L] for x, L in known[name].items() if L[0][0] == c.key}


def people(M, c):
    """Everybody whom somebody still has to draw, and who is large enough to have a neck"""
    return once(M, c, "people", lambda q, i: [w for w in sorted(q.seen(i)) if (q.setup(i).get("heads") or {}).get(w, 1) >= SMALL and waits(M, q, i, w)])


def necks(M, c):
    T, out = told(M, c, "neck"), []
    for who, i in people(M, c).items():
        t = T.get(who, "")
        kind, top = first(t), read(M.home / "cast" / f"{who}.json") or {}
        cut = (top.get("top") or {}).get("neck") if isinstance(top.get("top"), dict) else None
        if not t:
            out.append((i, f"{who}: nobody has said what lies at the neck"))
        elif kind not in NECKS or many(t) < 4:
            out.append((i, f"{who}: \"{t[:60]}\" begins with none of {', '.join(NECKS)}, or does not say how"))
        elif cut in ("round", "v") and kind != "none" and not (top.get("coat") or top.get("tie")):
            out.append((i, f"{who}: the storyboard says \"{kind}\", cast/{who}.json has a {cut} neckline without a collar (\"neck\" of \"top\")"))
        elif cut == "collar" and kind == "none":
            out.append((i, f"{who}: the storyboard says there is no collar, cast/{who}.json has one (\"neck\" of \"top\")"))
    return out


def new_face(M, who):
    """Has nobody drawn this person yet?"""
    takes = {t for s in M.shots() for w, t in s["every"] if w == who}
    return not (M.home / "cast" / f"{who}.json").is_file() or not any(drawn(M, {"take": t}) for t in takes)


def picture(M, t):
    """"models/judge-1.jpg: how it sits" -> (the file, or None if there is none, its name, what to take from it)"""
    name, _, what = str(t).partition(":")
    page = board_bible(M)
    f = next((p for d in (M.home, M.home / "bible", *([page.parent] if page else [])) if (p := d / name.strip()).is_file()), None)
    return f, name.strip(), what.strip()


def board_bible(M):
    import bible
    return bible.first_page(M.home)


def models(M, c):
    """A look of another time is taken from a real picture: one word in a script, "whiskers", became grey flaps on a cheek, and ten minutes with portraits of the time would have shown how they sat"""
    T, W, out = told(M, c, "model"), told(M, c, "wears"), []
    for who, i in people(M, c).items():
        if not new_face(M, who):
            continue
        t, old = T.get(who, ""), OLD.search(f"{W.get(who, '')} {told(M, c, 'marks').get(who, '')}")
        if not t:
            out.append((i, f"{who}: nobody has said which picture hair, beard and headdress are taken from"))
        elif said(t).lower() == "plain":
            if old:
                out.append((i, f"{who}: \"plain\", but the storyboard speaks of \"{old[0]}\""))
        else:
            f, name, what = picture(M, t)
            if f is None:
                out.append((i, f"{who}: there is no picture {name or t[:50]!r} in the folder of the film"))
            elif many(what) < 4:
                out.append((i, f"{who}: what is taken from {name}? How it sits, in a sentence"))
    return out


# ---------------------------------------------------------------- places
def rooms(M):
    """{place: [(scene, shot)]} over the whole film"""
    out = {}
    for c in scenes(M):
        for i in range(len(c.shots)):
            out.setdefault(c.setup(i).get("place"), []).append((c, i))
    return out


def place_told(M, c, room):
    """What the storyboards say about a place: this one, or an earlier one"""
    out = {}
    for f, b in M.boards():
        q = b.get("places") if isinstance(b, dict) else None
        out.update((q.get(room) or {}) if isinstance(q, dict) and isinstance(q.get(room), dict) else {})
        if f.stem == c.key:
            break
    return out


def bare_places(M, c):
    """The places that somebody still has to paint"""
    return once(M, c, "places", lambda q, i: [r] if (r := q.setup(i).get("place")) and not painted(M, board.painting(q.setup(i))) else [])


def light(M, c):
    out = []
    for room, i in bare_places(M, c).items():
        q = place_told(M, c, room)
        anybody = any(q_.seen(j) for q_, j in rooms(M)[room])
        bad = [x for x, least in (("light", 4), ("dark", 3), ("free", 3)) if many(q.get(x)) < least and (x != "free" or anybody)]
        S = q.get("stands")
        if bad or not isinstance(S, list) or not S:
            out.append((i, f"{room}: {', '.join(bad + ['stands'] * (not isinstance(S, list) or not S))} too short or missing"))
        elif len(S) > STANDS:
            out.append((i, f"{room}: {len(S)} things stand there, at most {STANDS}: which of them would one miss?"))
    return out


def plans(M, c):
    """A place with more than two shots has one plan from above, and every painted side of it is a view of that plan. Then: who has to be in the picture by the plan, and is not?"""
    out, R = [], rooms(M)
    for room, i in bare_places(M, c).items():
        if len(R[room]) <= SHOTS or none(place_told(M, c, room).get("plan")):
            continue
        P = read(M.home / "places" / f"{room}.plan.json")
        if not isinstance(P, dict):
            out.append((i, f"{len(R[room])} shots play in {room}, and it has no floor plan"))
            continue
        lost = sorted({n for q, j in R[room] if camera(P, (n := board.painting(q.setup(j))).removeprefix(f"{room}_")) is None})
        if lost:
            out.append((i, f"{', '.join(lost)}: no such view in the plan of {room}. There are: {', '.join(f'{room}_{v}' for v in P.get('views') or {}) or 'none'}"))
        nobody = sorted({w for q, j in R[room] for w in q.seen(j) if spot(P, w) is None})
        if nobody:
            out.append((i, f"{room}: the plan does not say where {', '.join(nobody)} {'stand' if len(nobody) > 1 else 'stands'} (\"people\")"))
    return out + missing(M, c) + rows(M, c) + planes(M, c)


def rows(M, c):
    """People do not stand like fence posts: three and more in one picture who are equally far apart and touch nobody, measured on the floor plan"""
    out, told_ = [], set()
    for i in range(len(c.shots)):
        P, view = floor(M, c, i)
        L = sorted((q[0], q[1], w) for w in c.seen(i) if P is not None and (q := seen_at(P, view, spot(P, w))) and q[1] > .6) if not ready(M, c, i) else []
        if len(L) < 3 or "row" in (c.shots[i].get("meant") or {}) or (names := tuple(w for *_, w in L)) in told_:
            continue
        far, wide = camera(P, view)[2:]
        broad = [SHOULDER * far / (deep * wide) for _, deep, _ in L]
        G = [b[0] - a[0] for a, b in zip(L, L[1:])]
        if min(g - (a + b) / 2 for g, a, b in zip(G, broad, broad[1:])) > 0 and max(G) - min(G) < 2 * ROW * (sum(G) / len(G)):
            told_.add(names)
            out.append(([c.names[i]], f"{c.name(i)}: by the plan {', '.join(names)} stand in a row at equal distances. Knots of two and three who overlap, and somebody alone; meant so: \"meant\": {{\"row\": \"...\"}}"))
    return out


def planes(M, c):
    """Depth instead of a row, the largest gain of all in blind rounds: over the shoulder of one, near, dark and cut by the edge, to the other. Named when every set-up of a scene with two people and more has them all in one plane, each with a reason or as a close shot: a single one without is refused already (board.py, staging)"""
    U = {k: list(h.values()) for k, u in c.b["setups"].items() if len(h := {w: v for w, v in (u.get("heads") or {}).items() if isinstance(v, (int, float)) and v > 0}) > 1}
    if len(U) < 3 or any(max(h) >= FLAT * min(h) for h in U.values()) or any(c.b["setups"][k].get("favours") for k in U) or "one plane" in (c.b.get("meant") or {}):
        return []
    S = [i for i, s in enumerate(c.shots) if s.get("setup") in U and not ready(M, c, i)]
    return [([c.names[i] for i in S], f"set-ups {', '.join(U)}: two people and more, and everywhere all of them in one plane. In one of them a shoulder or the back of a head at the edge, near, dark, out of focus (\"heads\": the near one {FLAT} times as large and more); meant so: \"meant\": {{\"one plane\": \"...\"}} at the top")] if S else []


def missing(M, c):
    """Whoever was in the last picture of the whole place, has not left by the ledger, and stands before the camera of this shot by the plan, but is not in it. Only as long as the painting is not there: then the gates "world" and "goeson" know it better."""
    out, there = [], {}                                        # place -> {who: on which picture of the scene one last saw them}
    for i, s in enumerate(c.shots):
        u, here = c.setup(i), c.seen(i)
        room, (P, view) = u.get("place"), floor(M, c, i)
        if u.get("master"):
            there[room] = {}
        cam = u.get("camera")
        if P is not None and not painted(M, board.painting(u)) and not u.get("close") and isinstance(cam, list):      # a camera that follows a head has no frame yet
            for who, since in there.get(room, {}).items():
                left = any(q.get("who") == who and q.get("what") not in ("left hand", "right hand", "posture") and since <= q.get("at", -1) <= s["first"] + 12 for q in (c.b.get("states") or {}).get("changes") or ())
                if who in here or left or who in (s.get("gone") or u.get("gone") or ()) or f"gone {who}" in (s.get("meant") or {}):
                    continue
                q = seen_at(P, view, spot(P, who))
                if q and q[1] > .6 and (cam[0] - .44 * cam[2]) / 3840 < q[0] < (cam[0] + .44 * cam[2]) / 3840:
                    out.append(([c.names[i]], f"{c.name(i)}: by the plan {who} stands {q[1]:.1f} m before this camera and is not in the picture. Put {who} in (out of focus or from behind is enough), or say why not: \"meant\": {{\"gone {who}\": \"...\"}}"))
        there.setdefault(room, {}).update({w: s["first"] for w in here})
    return out


# ---------------------------------------------------------------- crowds
def groups(M, c):
    """{name of the group: {name: {"look", "habit"}}} of this storyboard and the earlier ones"""
    out = {}
    for f, b in M.boards():
        q = b.get("crowds") if isinstance(b, dict) else None
        out.update({g: v for g, v in (q or {}).items() if isinstance(v, dict)} if isinstance(q, dict) else {})
        if f.stem == c.key:
            break
    return out


def crowd_of(M, c, i):
    """-> (what the plan says about the crowd of this shot, the name of its group, its people)"""
    v = c.shots[i].get("crowd", c.setup(i).get("crowd"))
    G = groups(M, c)
    g = v.get("of") or (next(iter(G)) if len(G) == 1 else "") if isinstance(v, dict) else ""
    return v, g, G.get(g, {})


def speaks_of_many(c, i):
    T = [c.setup(i).get("what"), c.shots[i].get("because"), *(e[1] for e in c.shots[i].get("alive") or () if isinstance(e, (list, tuple)) and len(e) > 1)]
    return next((m[0] for t in T for m in [MANY.search(str(t or ""))] if m), "")


def crowds(M, c):
    """A crowd is people: a few with a name, a look and a habit, the same ones in every picture, and others close together behind them"""
    out, asked = [], set()
    for i, s in enumerate(c.shots):
        v, g, G = crowd_of(M, c, i)
        word, n = speaks_of_many(c, i), c.name(i)
        if not v and not word or none(v) or ready(M, c, i):
            continue
        if not isinstance(v, dict):
            out.append(([c.names[i]], f"{n} speaks of \"{word}\", and nobody has said who they are" if word else f"{n}: \"crowd\" is a group, not {v!r}"))
            continue
        F, does, bad = v.get("front") if isinstance(v.get("front"), list) else [], v.get("does") if isinstance(v.get("does"), dict) else {}, []
        if not G:
            bad.append(f"no storyboard knows the group \"{g}\" (\"crowds\" at its top)")
        elif g not in asked:
            asked.add(g)
            bad += [f"{w} of \"{g}\" needs a look and a habit" for w, q in G.items() if not isinstance(q, dict) or many(q.get("look")) < 2 or many(q.get("habit")) < 2][:4]
        if not F or len(F) > FRONT:
            bad.append(f"{len(F)} people stand in front, it are 1 to {FRONT}, each of them a whole drawing")
        if G and (odd := [w for w in F if w not in G]):
            bad.append(f"{', '.join(odd)}: not in the group \"{g}\"")
        K = v.get("knots")
        if len(F) > 2 and not (isinstance(K, list) and all(isinstance(q, list) for q in K) and any(len(q) > 1 for q in K) and {w for q in K for w in q} == set(F)):
            bad.append("who stands with whom? \"knots\": everybody in front, in groups of two and three who overlap, and somebody alone")
        bad += [f"\"{x}\": {why}" for x, why in (("behind", "how many stand behind them, and how? \"nobody: why\" is an answer too"), ("free", "where is the floor free?")) if many(v.get(x)) < 3]
        if (s["stop"] - s["first"]) / c.fps > LONG and not any(w in F and many(t) > 1 for w, t in does.items()):
            bad.append("the shot is longer than four seconds, and none of them does anything (\"does\")")
        if bad:
            out.append(([c.names[i]], f"{n}: {'; '.join(bad)}"))
    return out


# ---------------------------------------------------------------- the order of whoever draws
SITS = ("How somebody sits (measured on the bodies of the stage): the trunk ends on the seat and the thighs begin there. Hip and knee are equally high, the shins stand upright, the feet lie flat. From the front a thigh is only a quarter as long as it is, "
        "one sees its upper side; the knees lie half a head below the hips, half as far apart again, and are the nearest and widest thing of the body. From three quarters it has three quarters of its length and covers most of the other one. "
        "Cloth lies flat in the lap, its folds run from the hip to the knee and into the bend of the knee; a coat parts and falls beside the seat.")
CROWD = ("Everybody named here is a whole drawing with a face of their own, hands that do something, clothes that fit. Three depths: one or two large at the edge, cut off, dark against the light; the middle group; small ones farther away, their feet higher in the picture. Groups of two and three that overlap, one person alone, "
         "no row, no equal gaps. When something happens the heads turn one after the other, the nearest first, the others within six pictures. The people behind have a head on a neck and something to do with their hands; they stand close together and leave the floor free where it says so.")


def hand_line(M, c, i, who, k, v):
    if isinstance(v, str):
        if full(v) == "down":
            return f"- {c.name(i).capitalize()}, {who}, {k} hand: the arm hangs down and is quiet. It does nothing else."
        why = said(re.sub(r"^\s*none[\s:,.]*", "", v, flags=re.I))
        return f"- {c.name(i).capitalize()}, {who}, {k} hand: not in the picture{f' ({why})' if none(v) else ''}."
    t = turned(M, c, i, who)
    near, sees = side(k, t, v["palm"], v["points"]) if t is not None and v.get("palm") in SIX and v.get("points") in SIX else (None, "")
    arm = "" if near is None else " (the arm nearer to us)" if near else " (the far arm)"
    return f"- {c.name(i).capitalize()}, {who}, {k} hand{arm}: {said(v.get('does', ''))}." + (f" ONE SEES {sees}." if sees else "") + "".join(f" {name}: {said(v[x])}." for x, name in (("for", "For"), ("touch", "Touch"), ("arm", "Forearm"), ("fingers", "Fingers")) if v.get(x))


def pose_line(M, c, i, who, k, p, of):
    t = p.get("turned") if isinstance(p.get("turned"), list) and len(p["turned"]) == 2 else None
    knee = "" if not sits(c, i, who) or t is None or not p.get("seat") else " Both knees are as near to us." if abs(math.sin(math.radians(t[0]))) < .2 else f" The {'right' if way('out', t[0], 'right')[2] > 0 else 'left'} knee is nearest to us."
    return (f"- {c.name(i).capitalize()}, {who}" + (f", pose {k} of {of}" if of > 1 else "") + f": {said(p.get('pose', ''))}. Weight: {said(p.get('weight', ''))}." + (f" Hips turned {t[0]:g}, shoulders {t[1]:g}." if t else "")
            + f" Elbows: {said(p.get('elbows', ''))}." + (f" On the seat: {said(p['seat'])}." if p.get("seat") else "") + (f" The lap: {said(p['lap'])}." if p.get("lap") else "") + knee)


def crowd_lines(M, c, i, known):
    v, g, G = crowd_of(M, c, i)
    if not isinstance(v, dict):
        return []
    F = [w for w in v.get("front") or () if w in G]
    new = [f"  {w}: {said(G[w].get('look', ''))}; {said(G[w].get('habit', ''))}." for w in F if (g, w) not in known and isinstance(G[w], dict)]
    known.update((g, w) for w in F)
    return [f"- {c.name(i).capitalize()}, the crowd \"{g}\". In front: {', '.join(F)}." + "".join(f" Together, one over the other: {', '.join(q)}." for q in v.get("knots") or () if len(q) > 1) + f" Behind: {said(v.get('behind', 'nobody'))}. Free floor: {said(v.get('free', ''))}." + "".join(f" {w} {said(t)}." for w, t in (v.get("does") or {}).items()), *new]


def place_line(M, c, room, short=False):
    q = place_told(M, c, room)
    if not q:
        return []
    return [f"- The light in {room}: {said(q.get('light', ''))}. In the dark: {said(q.get('dark', ''))}." + ("" if short else (f" What stands there: {', '.join(map(str, q.get('stands') or ()))}, and nothing else that one would notice." if q.get("stands") else "") + (f" The floor is free here: {said(q['free'])}." if q.get("free") else ""))]


def lines(M, st, unit, u, mine):
    """The part of an order that the storyboard has written: for whoever draws a person, a pose, a movement or a place. Nothing for the planner, whose words they are."""
    if st["who"] != "drawer" or not M.made or unit == "film":
        return []
    C, H, P, W, N, L, D, A, small, seat, known = {}, [], [], [], [], [], [], [], {}, False, set()
    for s in mine:
        c = C.setdefault(s["scene"], scene(M, s["scene"]))
        if not c.ok or s["shot"] not in c.names:
            continue
        i = c.names.index(s["shot"])
        room, U = c.setup(i).get("place"), c.setup(i)
        if unit != "person" and U.get("near") and U.get("far"):
            D.append(f"- {c.name(i).capitalize()} is staged in depth. Near and large: {said(U['near'])}. Far: {said(U['far'])}. {said(U.get('cut', '')).capitalize()}.")
        if unit != "person" and c.shots[i].get("whole"):
            D.append(f"- {c.name(i).capitalize()}, seen from head to foot: {said(c.shots[i]['whole'])}.")
        L += place_line(M, c, room, unit != "place")
        D += composed.lines(M, c, i, unit) if unit != "person" else []
        if unit == "place":
            v = crowd_of(M, c, i)[0]
            L += [f"- In {c.name(i)} a crowd stands here. Free floor: {said(v['free'])}."] if isinstance(v, dict) and v.get("free") else []
            continue
        W += crowd_lines(M, c, i, known)
        A += [f"- {c.name(i).capitalize()}: {'. '.join(q)}." for q in [detail.lines(address_of(c, i))] if q and unit != "person"]
        F = c.states(c.shots[i]["first"] + 2)
        for who in sorted(c.seen(i)) if unit != "person" else [u]:
            neck, model = (F.get(who) or {}).get("neck") or told(M, c, "neck").get(who), told(M, c, "model").get(who)
            if neck:
                N.append(f"- The neck of {who}: {said(neck)}. ({NECKS.get(first(neck), 'as the storyboard has it')})")
            if garment := told(M, c, "garment").get(who):
                N.append(f"- What {who} wears hangs like this: {said(garment)}.")
            if model and said(model).lower() != "plain":
                f, name, what = picture(M, model)
                N.append(f"- Hair, beard and headdress of {who} are taken from {f or name}: {said(what)}. Open it before you draw. Take how it sits, never the likeness.")
            if unit == "person":
                continue
            Q = poses_of(c.shots[i], who) or poses_of(c.setup(i), who)
            if (big := (c.setup(i).get("heads") or {}).get(who, 0)) >= FILLS:
                N.append(f"- The head of {who} fills {c.name(i)} ({big:.0%} of its height): draw a face for this size. Two lights in the eye, the fold of the lid, the edge of the lip. A face made for a smaller picture and blown up is an evenly lit mask with a helmet, and lost against the smaller one.")
            P += [pose_line(M, c, i, who, k, p, len(Q)) for k, p in enumerate(Q, 1)]
            seat |= sits(c, i, who) and waits(M, c, i, who)
            if (size := large(M, c, i, who)) is not None and size < LARGE:
                small.setdefault(who, []).append(s["shot"])
            else:
                H += [hand_line(M, c, i, who, k, v) for k, v in hands_of(c, i, who).items()]
        if c.shots[i].get("fluid"):
            P.append(f"- {c.name(i).capitalize()} flows ({said(c.shots[i]['fluid'])}): a new drawing on every second picture without a stop, wide steps, and only at the quickest place four to twelve pictures with a drawing on each. The shots beside it are calm.")
    T = [f"Where the drawing goes. {detail.RULE}", *A] if A else []
    if H or small:
        T += ["Hands. Left is always the person's own left. What is not named here is not in the picture, and nobody draws it:", *H] + ["- Small, one closed outline with a thumb and no gaps between the fingers: " + "; ".join(f"{w} in {', '.join(n)}" for w, n in small.items()) + "."] * bool(small)
    if P:
        T += ["Key poses, for the grey figure first (degrees: 0 looks at us, -90 to the left edge, 90 to the right one). Is the weight over that foot, does the hand hold what it holds? Then draw:", *P]
    for of in D, N, W, L:
        T += list(dict.fromkeys(of))
    return ["", "## What the plan says for the drawing", *T, *[SITS] * seat, *[CROWD] * bool(W)] if T or seat else []


def main(W):
    if not W or W[0] in ("-h", "--help"):
        print(__doc__)
        return 2
    M, left = Material(W[0]), 0
    C = scenes(M, W[1:])
    if not C:
        raise Wrong(f"there is no storyboard {' '.join(W[1:])} in {M.home / 'boards'}")
    for c in C:
        print(f"\n{c.key}")
        for name, f in (("where the drawing goes", address), ("hands", hands), ("for whom", purposes), ("arms that fly about", flying), ("poses", poses), ("necks", necks), ("models", models), ("light", light), ("floor plan", plans), ("crowds", crowds), ("picture", composed.pictures), ("special", composed.specials), ("clothes", composed.garments)):
            for _, said_ in f(M, c):
                left += 1
                print(f"  LOOK {name}: {said_}")
        for i in range(len(c.shots)):
            for who in sorted(c.seen(i)):
                for k, v in hands_of(c, i, who).items():
                    print("  " + hand_line(M, c, i, who, k, v)[2:])
    print(f"\n{'LOOK: ' + str(left) + ' things are missing' if left else 'OK nothing is missing for whoever draws'}")
    return int(bool(left))


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Wrong as e:
        sys.exit(print(f"CANNOT RUN: {e}") or 2)
