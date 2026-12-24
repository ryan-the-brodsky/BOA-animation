"""The words of a person file, cast/NAME.json. A word that nobody knows is told with the words there are, all at once, before anything is drawn (page 3)."""
import difflib

HAIR = "short bob long tail bun curls rim none".split()
FACE = dict(jaw="normal square narrow round long pointed strong weak", nose="normal small long hooked broad upturned straight snub", brows="normal thick heavy thin arched straight bushy",
            eyes="normal large small narrow round hooded", lips="normal thin full wide narrow", cheek="normal hollow high full")
FACE = {k: v.split() for k, v in FACE.items()}
KINDS = dict(top="shirt blouse pullover tshirt dress", bottom="trousers shorts skirt", coat="jacket coat uniform", shoes="shoe pump boot trainer", hat="cap knitted")
KINDS = {k: v.split() for k, v in KINDS.items()}
MORE = {("top", "sleeve"): ["long", "short", "none"], ("top", "neck"): ["round", "v", "high", "collar"], ("hair", "style"): HAIR, ("beard", "style"): ["full", "moustache", "stubble"], ("glasses", "style"): ["round", "square"],
        ("watch", "side"): ["left", "right"], **{("face", k): v for k, v in FACE.items()}, **{(k, "kind"): v for k, v in KINDS.items()}}
HOLDS = "cup glass phone folder book tray".split()
FIELDS = "body skin eyes hair top bottom shoes belt coat tie beard glasses hat face sock watch holds apron legs drawn".split()
FREE = ("name", "note", "voice", "about")                      # may stand there, nobody draws them
OWN = ("by", "body", "state", "rubber")                        # somebody whom a file of the film draws has only these


def _near(word, known):
    m = difflib.get_close_matches(str(word), known, 1, .7); return f" Do you mean {m[0]!r}?" if m else ""


def wrong(look, name="this person"):
    """[sentence, ...]: every word of the file that the wardrobe does not know."""
    if not isinstance(look, dict): return [f"{name}: the file must be {{...}} with {', '.join(FIELDS)}"]
    out = []
    if "by" in look:                                           # a file of the film draws this person (scripts/toon/Toon.md): the wardrobe is not asked
        for k in sorted(set(look) - set(OWN) - set(FREE)): out.append(f"{name}: {k!r} is a word of the wardrobe, but people/{look['by']}.py draws this person. Say it with \"state\", if that file knows it. There are: {', '.join(OWN)}, {', '.join(FREE)}")
        if not isinstance(look["by"], str): out.append(f"{name}, by: the name of a file in people/, without .py")
        if (v := look.get("rubber", 0)) is None or isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v <= 1: out.append(f"{name}, rubber: {v!r} is no number from 0 (off) to 1 (a body of rubber)")
        if not isinstance(look.get("state", {}), dict): out.append(f"{name}, state: {{word: value}}, the words of people/{look['by']}.py")
        return out
    for k in sorted(set(look) - set(FIELDS) - set(FREE)): out.append(f"{name}: nobody knows a field {k!r}.{_near(k, FIELDS)} There are: {', '.join(FIELDS)}")
    for (field, word), known in MORE.items():
        q = look.get(field)
        if field == "hair" and isinstance(q, str) or q is None or not isinstance(q, dict): continue
        v = q.get(word)
        if v is None or v in known: continue
        other = next((w for (f, w), many in MORE.items() if f == field and w != word and v in many), None)
        out.append(f"{name}, {field}: {word} {v!r} is not known{f' ({v!r} is a word for the {other})' if other else ''}.{_near(v, known)} There are: {', '.join(known)}")
    for k in sorted(set(look.get("face") or {}) - set(FACE) - {"lines", "brow"}): out.append(f"{name}, face: nobody knows {k!r}.{_near(k, list(FACE))} There are: {', '.join(FACE)}, lines, brow (a colour)")
    for hand, q in (look.get("holds") or {}).items():
        if hand not in ("left", "right", "both"): out.append(f"{name}, holds: {hand!r} is no hand. There are: left, right, both")
        elif isinstance(q, dict) and q.get("kind") not in HOLDS: out.append(f"{name}, holds: {q.get('kind')!r} is not known. There are: {', '.join(HOLDS)}. Anything else is a thing of the film: \"held\", page 2")
    if (v := look.get("drawn")) is not None and (isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v <= 1): out.append(f"{name}, drawn: {v!r} is no number from 0 (the plain model with a line round it) to 1 (as somebody draws, usual)")
    for field in ("skin", "eyes", "tie", "belt", "sock"):
        v = look.get(field)
        if isinstance(v, str) and not (len(v) == 6 and all(c in "0123456789abcdefABCDEF" for c in v)): out.append(f"{name}, {field}: {v!r} is no colour. A colour is six signs without #, for example \"4a3428\"")
    for field, q in look.items():
        v = q.get("colour") if isinstance(q, dict) else None
        if isinstance(v, str) and not (len(v) == 6 and all(c in "0123456789abcdefABCDEF" for c in v)): out.append(f"{name}, {field}: {v!r} is no colour. A colour is six signs without #, for example \"4a3428\"")
    return out
