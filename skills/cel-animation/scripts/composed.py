"""The picture itself, asked of the storyboard before anybody draws it: which head stands light before dark, what one sees first, what is empty and why, what ONE light covers; and what is asked only when the plan speaks of it: tears, two people who hold each other,
an eye that acts alone, hair in the wind or a head that fills the frame, a face nobody shall see, a crowd on several floors, somebody on the ground, a hat, gloves, lace. owed.py calls this for the gates of the plan and for the order of whoever draws: nobody has to remember it.
Asked is only what nobody has drawn yet. Where the questions come from: great pictures written down as storyboards, and this was what the form had no word for, in nearly every one."""
import json
import re

import board
import owed

LIGHTS = {"one": "one light over the whole person and whatever they touch", "patches": "light that falls in pieces, through leaves or a window", "lamp": "a lamp that lights what lies near it and leaves the faces in half dark", "several": "more than one, and the plan says which one leads",
          "flat": "no direction: overcast, shade, and what then holds the picture together"}
HOW = re.compile(r"\b(hard|soft|sharp|torn|diffuse)\b", re.I)
SEEN = .12                                                     # a head this high shows what the wind does to hair
FORMS = {
    "picture": {"picture": {"first": "her eyes, then the letter", "lightest": "the paper in her hand", "darkest": "the coat of the one in front", "heads": {"ann": "light on dark: the hedge behind her", "ben": "dark on light: the evening sky"}, "gap": "a hand wide, with nothing in it: they nearly touch",
                            "empty": "the upper half, only sky: nobody answers them", "light": "one, hard, from the left: over hair, face, collar and both hands", "lines": "the lines of the room meet left of the middle, behind ben"}},
    "tears": {"special": {"tears": {"ann": "from the left eye only, along the nose to the corner of the mouth, gathers at the chin and falls"}}},
    "contact": {"special": {"contact": "ann holds ben: firmly, the fingers press into the coat; his shoulders give way and his head sinks on hers, her hand carries its weight"}},
    "alone": {"special": {"alone": {"ben": "the left eye closes half, the right one stays open and looks at her"}}},
    "hair": {"special": {"hair": {"ann": "wind from the left, strong: the whole mass lies over to the right as one shape, two locks cross the cheek"}}},
    "hidden": {"special": {"hidden": {"ben": "near and out of focus, only a dark shoulder: he is the one who is looked at"}}},
    "floors": {"special": {"floors": "three on the stairs, one step apart; a dense group on the landing, heads half as large; nobody on the gallery"}},
    "ground": {"special": {"ground": {"ann": "kneels: both knees and the toes carry, the seat rests on the heels, her head is as high as his chest"}}},
    "garment": {"states": {"start": {"ann": {"garment": "a wide straw hat: the brim leans down on the left and covers the brow, its shadow lies over both eyes"}}}}}
ASK = {"tears": "from which eye, where they run, gather and fall", "contact": "who holds or pushes whom, how firmly, who gives way and what bends, whether a hand rests or carries", "alone": "which eye or hand acts alone, and what the other one does",
       "hair": "hair and beard as one large shape: where the wind comes from and how strong, or in a head that fills the frame which folds and which age", "hidden": "who is out of focus or without a face, what one sees of them, and why",
       "floors": "who stands how high, and how large they are there", "ground": "what touches the ground and carries, and how high the head is beside the others"}
WHO = "tears", "alone", "hair", "hidden", "ground"             # these are said for each person
TEARS = re.compile(r"\b(tears? (?:run|runs|fall|falls|gather|gathers|come|comes|in|on|down|well)|in tears|a tear\b|(?:her|his|their|the) tears|weeps?|weeping|sobs?|sobbing|cries\b(?! out)|crying\b(?! out))", re.I)
ALONE = re.compile(r"\b(winks?|winking|one eye(?:brow|lid)?|one brow|(?:left|right) eye(?:brow|lid)?|squints?)\b", re.I)
HIDDEN = re.compile(r"\b(out of focus|blurred|face (?:is |stays |remains )?(?:hidden|unseen|covered)|hides? (?:his|her|their) face|faceless)\b", re.I)
FLOORS = re.compile(r"\b(stairs|staircases?|stairway|balcon(?:y|ies)|galler(?:y|ies)|landing|tiers?|upper floor|on (?:two|three|several) floors)\b", re.I)
GROUND = re.compile(r"\b(cross-?legged|on (?:his|her|their|the) (?:heels|knees|floor|ground)|kneel(?:s|ing)?|knelt|squats?|squatting)\b", re.I)
WINDY = re.compile(r"\b(windy|gusts?|gale|storm wind|(?:the|a) (?:\w+ )?wind (?:blows?|tears|takes|lifts))\b", re.I)
WORN = re.compile(r"\b((?:top |straw |wide |felt )?hats?|brim|bonnet|cap|hood|veil|gloves?|jewel\w*|necklace|earrings?|brooch|make-?up|rouge|(?:face|war) ?paint|fur|pelt|robe|shawl|cape|cloak|epaulettes?|cords|fringes?|tail ?coat|lace|cravat|sash|(?:coat|jacket) (?:hung |thrown )?over (?:the|his|her|their) shoulders?)\b", re.I)
SHADES = re.compile(r"\b(hats?|brim|bonnet|cap|hood|veil)\b", re.I)
HOLDS = r"embrac\w+|hug\w*|cling\w*(?: to)?|shov\w+|push\w*|pull\w*|grip\w*|grab\w*|clasp\w*|cradl\w+|carr(?:y|ies)|lift\w*|lean\w* (?:on|against)|hold\w*|press\w*(?: against)?|support\w*|drag\w*"
many = lambda t: len(re.findall(r"[^\W_]+", str(t or "")))     # words
said = lambda t: str(t).strip().rstrip(".")


def waits(M, c, i):
    """Is anything of this picture still to be drawn, a person or the place?"""
    return any(owed.waits(M, c, i, w) for w in c.seen(i)) or not owed.painted(M, board.painting(c.setup(i)))


def of(c, i, key):
    """What the set-up says and over it what the shot says"""
    a, b = c.setup(i).get(key), c.shots[i].get(key)
    return {**(a if isinstance(a, dict) else {}), **(b if isinstance(b, dict) else {})}


def words(c, i):
    """Everything this shot tells in sentences"""
    u, s = c.setup(i), c.shots[i]
    P = [p for w in c.seen(i) for q in (u, s) for p in owed.poses_of(q, w)]
    return " . ".join(str(t) for t in (u.get("what"), u.get("near"), u.get("far"), s.get("because"), *(e[1] for e in s.get("alive") or () if isinstance(e, (list, tuple)) and len(e) > 1), *(p.get("pose") for p in P)) if t)


def large(c, i):
    return [w for w in sorted(c.seen(i)) if (c.setup(i).get("heads") or {}).get(w, 1) >= owed.SMALL]


# ---------------------------------------------------------------- every picture
def lacks(c, i):
    """What the picture of this shot does not say yet"""
    q, W, out = of(c, i, "picture"), large(c, i), []
    out += [k for k, least in (("first", 2), ("lightest", 2), ("darkest", 2)) if many(q.get(k)) < least]
    if many(q.get("empty")) < 4:
        out.append('empty (where, and what for; "none: why" is an answer too)')
    H = q.get("heads") if isinstance(q.get("heads"), dict) else {}
    lost = [w for w in W if not re.match(r"\s*(light|dark) (on|before|against) \w+", str(H.get(w) or ""), re.I) and not (re.match(r"\s*even\b", str(H.get(w) or ""), re.I) and many(H[w]) > 3)]
    if lost:
        out.append(f"heads of {', '.join(lost)} (\"light on dark: ...\", \"dark on light: ...\", or \"even: \" and what parts it from the ground)")
    if len(W) > 1 and many(q.get("gap")) < 4:
        out.append("gap (how wide, what lies in it, what the distance tells)")
    t = str(q.get("light") or "")
    if owed.first(t) not in LIGHTS or many(t) < 6 or not HOW.search(t) or owed.first(t) == "several" and not re.search(r"\bleads?\b", t):
        out.append("light")
    if c.setup(i).get("master") and many(q.get("lines")) < 4:
        out.append("lines (where the lines of the room meet)")
    return out


def pictures(M, c):
    """[(shots, what is wrong)]: every set-up says its picture once, and a shot only what is different"""
    known = {}
    for i in range(len(c.shots)):
        if waits(M, c, i) and (bad := lacks(c, i)):
            known.setdefault((c.shots[i].get("setup"), "; ".join(bad)), []).append(c.names[i])
    return [(S, f"set-up {k} ({', '.join(S)}): {bad}") for (k, bad), S in known.items()]


# ---------------------------------------------------------------- only when the plan speaks of it
def holds(text, people):
    """Do two of them touch? "holds her cup" is no embrace"""
    names = "|".join(re.escape(w) for w in people)
    return bool(re.search(rf"\b(?:{HOLDS}) (?:(?:him|them|each other|one another|{names})\b(?!')|her\b(?=\s*(?:$|[.,;:]|(?:and|by|at|to|from|away|back|close|tight|up|in|on|against|with)\b)))|\b(?:they|{names}) (?:embrace|hug)\b|\b(?:an|the|their) embrace\b", text, re.I)) if names else False


def asked(M, c, i):
    """{kind: the people it is asked about, or the word that asked}"""
    t, W, u, s = words(c, i), [w for w in large(c, i) if owed.waits(M, c, i, w)], c.setup(i), c.shots[i]
    if not W:
        return {}
    H, near, out = u.get("heads") or {}, lambda rx: (m := rx.search(t)) and m[0], {}
    for k, rx in ("tears", TEARS), ("alone", ALONE), ("hidden", HIDDEN):
        if near(rx):
            out[k] = near(rx)
    if len(c.seen(i)) > 1 and holds(t, c.seen(i)):
        out["contact"] = "two people hold or push each other"
    w = s.get("wind", u.get("wind"))
    blown = isinstance(w, (int, float)) and w >= .5 or near(WINDY)
    if hair := [w for w in W if (h := H.get(w, 0)) >= owed.FILLS or blown and h >= SEEN]:
        out["hair"] = f"{', '.join(hair)}, " + ("wind" if blown else "the head fills the frame")
    if isinstance(owed.crowd_of(M, c, i)[0], dict) and near(FLOORS):
        out["floors"] = near(FLOORS)
    if low := [w for w in W if any(GROUND.search(p) for p in owed.postures(c, i, w)) or any(GROUND.search(str(p.get("pose"))) for q in (u, s) for p in owed.poses_of(q, w))]:
        out["ground"] = ", ".join(low)
    return out


def specials(M, c):
    """[(shots, what is wrong)], and the kinds that were missing, for the form that is shown"""
    out = []
    for i in range(len(c.shots)):
        q = of(c, i, "special")
        for k, why in asked(M, c, i).items():
            v = q.get(k)
            texts = [t for w, t in v.items() if w in c.seen(i)] if k in WHO and isinstance(v, dict) else [v] if k not in WHO else []
            if not texts or any(many(t) < 6 for t in texts):
                out.append(([c.names[i]], f"{c.name(i)} ({why}): \"{k}\", {ASK[k]}. {json.dumps(FORMS[k], ensure_ascii=False)}"))
    return out


def garments(M, c):
    """What hangs, covers and throws a shadow. Once for everybody, for whoever is still to be drawn"""
    T, W, out = owed.told(M, c, "garment"), owed.told(M, c, "wears"), []
    for who, i in owed.people(M, c).items():
        worn = sorted({m[0].lower() for m in WORN.finditer(W.get(who, ""))})
        if worn and (many(T.get(who)) < 8 or any(SHADES.search(x) for x in worn) and not re.search(r"\b(shadow|shade)\b", T.get(who, ""), re.I)):
            out.append((i, f"{who} wears {', '.join(worn)}: how does it hang, what does it cover" + (", does it throw a shadow on the face?" if any(SHADES.search(x) for x in worn) else "?")))
    return out


# ---------------------------------------------------------------- the order of whoever draws
def lines(M, c, i, unit):
    """For a pose, a movement, a place: what the plan says of this picture. For a place only what is painted"""
    q, n, out = of(c, i, "picture"), c.name(i).capitalize(), []
    if q:
        T = [(name, q.get(k)) for k, name in (("first", "One sees first"), ("lightest", "The lightest thing"), ("darkest", "The darkest"), ("empty", "Empty"), ("gap", "Between them"), ("light", "The light"), ("lines", "Perspective")) if q.get(k) and not (unit == "place" and k in ("first", "gap"))]
        if unit != "place" and isinstance(q.get("heads"), dict):
            T += [(f"The head of {w}", t) for w, t in q["heads"].items() if w in c.seen(i)]
        out.append(f"- {n}, the picture. " + " ".join(f"{name}: {said(t)}." for name, t in T))
    if unit != "place":
        for k, v in of(c, i, "special").items():
            if k in ASK:
                out += [f"- {n}, {w}, {k}: {said(t)}." for w, t in v.items() if w in c.seen(i)] if isinstance(v, dict) else [f"- {n}, {k}: {said(v)}."]
    return out
