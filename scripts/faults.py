#!/usr/bin/env python3
"""faults: what goes wrong in drawn animation, and what to do instead. Ask one question. Never open the folder of cards.
  faults.py before "she takes the glass from his hand"   BEFORE you draw: what usually goes wrong with this, and what to do
  faults.py find "her hand looks like a paw"              you SEE something odd: which fault is it?
  faults.py show hand-paw                                 the whole card, and where its picture is (bad beside good)
  faults.py list [GROUP] [page=2]                         the groups, or the cards of one group
  faults.py ask GROUP [GROUP ...] [n=8 page=2 ids=yes]    questions to hand to a reviewer. Every "no" is a fault
  faults.py exam OUTDIR [group=hands n=20 lib=DIR]        a test for a reviewer: faults and faultless pictures, mixed
  faults.py mark OUTDIR ANSWERS.csv                       what the reviewer found and missed, and the false alarms
  faults.py add lib=DIR FILM FRAMES CARD "what is wrong" "what a person would do" by=client [grade=3 who= second= note= box=x,y,w,h]
  faults.py stats lib=DIR                                 a project's own cases: how many of each kind, and who found them
lib=DIR is a project's private library (cases.csv and pictures/). before, find and show look there too."""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go(must=False)
import csv
import difflib
import math
import os
import random
import re
import sys
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path

HOME = Path(os.environ.get("FAULTS_DIR") or Path(__file__).resolve().parent.parent / "assets" / "faults")
GROUPS = dict(hands="hands and fingers", arms="arms, elbows, sleeves, tails", bodies="sitting, walking, turning, listening, two people together", faces="heads, eyes, mouths",
              cuts="what does not match across a cut or a change of scene", things="glasses, letters, veils: held, passed, in front, behind", moves="timing and weight",
              looks="line, paint, paper", light="flicker, flashes, wrong hour", story="jokes, pauses, talking heads", sound="voices, noises, music",
              checks="when a check or a reader is wrong", work="printing, repairs, team, disk")
FIELDS = ("group", "looks", "when", "words", "why", "do", "ask", "check")
COLUMNS = ["id", "first", "last", "frames", "kind", "second kind", "who", "what is wrong", "what a person would do", "grade", "found by", "read but not named by", "repair package", "note"]
MOST, WIDE, ROWS = 6, 200, 22                                   # cards in one answer, characters in one line, rows on one page


def stop(text):
    """The question could not be answered at all."""
    print("CANNOT RUN: " + text)
    raise SystemExit(2)


def say(rows, then, extra=0, code=0):
    """Every answer goes out here. Its last line says what it cost and what the next step is."""
    text = "\n".join(rows)
    print(f"{text}\n(about {max(10, round((len(text) + len(then) + 24) / 4 / 10) * 10)} tokens. {then})")
    return code


def short(text, wide=WIDE):
    """As many whole sentences as fit into one line. Cut inside a sentence only if the first one is too long."""
    text = " ".join(text.split())
    if len(text) <= wide:
        return text
    ends = [m.end() for m in re.finditer(r"[.!?](?= )", text[:wide + 1])]
    return text[:ends[-1]] if ends else text[:wide - 4].rsplit(" ", 1)[0] + " ..."


def gist(do):
    """What to do in one line: the first lines of `do`, up to where its list of steps begins."""
    lines = do.split("\n")
    n = next((i for i, t in enumerate(lines) if re.match(r"\s*(\d+\.|-) ", t)), len(lines))
    return short(" ".join(t for t in lines[:n] if n == len(lines) or not t.rstrip().endswith(":")) or do, WIDE - 7)


# ------------------------------------------------------------------ the cards
def read_card(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    m = re.fullmatch(r"# ([a-z0-9-]+) \| (.+)", lines[0].strip()) if lines else None
    card, key = dict(id=m[1] if m else path.stem, title=m[2] if m else path.stem, asks=[], **{f: "" for f in FIELDS}), None
    for t in lines[1:]:
        m = re.match(r"([a-z]+): ?(.*)", t)
        if m and m[1] in FIELDS:
            key = m[1]
            if key == "ask":
                card["asks"].append(m[2])
            card[key] += (" " if card[key] else "") + m[2]
        elif key and t.strip():
            card[key] += "\n" + t.rstrip()
            if key == "ask":
                card["asks"][-1] += " " + t.strip()
    return card


@lru_cache(None)
def cards():
    folder = HOME / "cards"
    found = [read_card(p) for p in sorted(folder.glob("*.md"))] if folder.is_dir() else []
    if not found:
        stop(f"there are no cards in '{folder}'. The library belongs there, one file for each fault.")
    try:                                                       # the worst and most frequent first. A card that is not named there comes after them
        first = {i: n for n, i in enumerate((folder / "_order.txt").read_text(encoding="utf-8").split())}
    except OSError:
        first = {}
    return sorted(found, key=lambda c: (first.get(c["id"], 9999), c["id"]))


def groups():
    """The groups in their order, each with its cards."""
    out = {g: [] for g in GROUPS}
    for c in cards():
        out.setdefault(c["group"] or "other", []).append(c)
    return {g: cs for g, cs in out.items() if cs}


def group_named(name):
    G = groups()
    for g in G:
        if name.lower().rstrip("s") == g.rstrip("s") or name.lower() == {"bodies": "body"}.get(g):
            return g
    stop(f"there is no group '{name}'. There are: {', '.join(list(G)[:20])}.")


def nearest(word, n=3):
    ids = [c["id"] for c in cards()]
    close = difflib.get_close_matches(word.lower(), ids, n, .55)
    for _, c in search(word.replace("-", " "), cards(), FIND):
        if len(close) < n and c["id"] not in close:
            close.append(c["id"])
    return close or ids[:n]


# ------------------------------------------------------------------ the search: words, their stems, their neighbours, small typing errors
# (words that must be there, or the pattern is not even tried; pattern; what it becomes). Said in many ways, meant as one thing.
PHRASES = [(a.split("|"), re.compile(b), c) for a, b, c in (
    ("'|\u2019|`", r"['\u2019`]", ""),
    ("look", r"\b(it )?looks? (a bit |a little |just )?(like|as if|as though)\b", " "),
    ("look|feel|seem", r"\b(it )?(looks?|feels?|seems?) (?=odd|strange|wrong|weird)", " "),
    ("close", r"\bclose[- ]?ups?\b", " closeup "),
    ("cut", r"\bcut[- ]?outs?\b", " cutout "),
    ("piece|block|cutout|unit|slab|as one|whole|all in|bloc", r"\b(in |as |like )?(one|1|a|a single|the same)( \w+)? (piece|block|cutout|unit|slab)\b|\bas (one|a whole)\b|\ball in one( go)?\b|\ben bloc\b", " onepiece stiff "),
    ("together", r"\b(moves?|drifts?|drops?|sinks?|rises?|falls?|shifts?|travels?|slides?|straightens?|comes?|goes|go|tips?|bobs?|lifts?|swings?|turns?)( (?!and\b)\w+){0,3} together\b", r" onepiece \1 "),
    ("drawing|frame|already|suddenly", r"\b(from one|in one|in a single|in two|within two|one|a) (drawing|frame) (to the next|later|before)\b|\b(in|within) (one|a single|two) (drawing|frame)s?\b|\b(is|are) (already|suddenly) (there|here|at)\b", " onedrawing "),
    (" cut|shot|picture|view|scene|back again| one", r"\b(after|across|at|over|on|before|round|behind) (the|a|this|that|each) cut\b|\b(in|for) the (next|previous|other|following|last) (shot|picture|view|scene|one)\b|\b(in|from) one (view|shot|picture)\b|\b(wide|close|closer|wider) (view|shot|picture)\b|\b(one|two|some|\d) shots? (later|before|earlier)\b|\bback again\b", " acrosscut "),
    ("doesnt|does not|do not|dont|never|without|nor |no |stay", r"\b(does ?nt|does not|do not|dont|never|without|nor|no) (\w+ )?(give|gives|giving|yield|yields|react|reacts|reacting|reaction|respond|responds|response|answer|answers|notice|notices|noticing)( way| in)?\b|\bstays? (level|smooth|the same)\b", " noreact "),
    ("look", r"\b(does ?nt|does not|do not|dont|never|without|not) (even )?look(s|ing)?( at)?\b|\blook(s|ing)? (past|away|elsewhere)\b", " looksaway "),
    ("itself|themselves| own", r"\b(by|all by|on) (itself|themselves|its own|their own)\b", " byitself "),
    (" up", r"\b(get|gets|getting|got|stand|stands|standing|stood|jump|jumps|jumping) (back )?up\b", " getup "),
    ("rise from|rises from|rising from|rose from", r"\b(ris(e|es|ing)|rose) from\b", " getup "),
    ("out of", r"\b(climb|get|come)(s|ing|ting)? out of (the |a |his |her |their )?(bed|chair|sofa|couch|armchair|bath|car)\b", r" getup \4 "),
    (" down", r"\b(sit|sits|sitting|sat|kneel|kneels|kneeling|crouch|crouches|squats?) down\b", " sitdown "),
    ("a seat", r"\btak(e|es|ing) a seat\b", " sitdown "),
    ("hand", r"\b(shak(e|es|ing)|shook) hands?\b|\bhand-?shakes?\b", " handshake hand "),
    ("pick", r"\bpick(s|ed|ing)? (\w+ )?up\b", r" pickup \2 "),
    ("hand", r"\bhand(s|ed|ing)? (over|him|her|them|it to)\b", " give "),
    ("hands|pass|gives|giving", r"\b(hands|passes|gives|passing|handing|giving) (?=\w+ (the|a|an|his|her|their)\b)", " give "),
    ("noone|no one|nobody", r"\bno ?one( else)?\b|\bnobody( else)?\b", " nobody "),
    ("nowhere|nothing", r"\bout of (nowhere|nothing)\b", " nowhere "),
    ("come in|comes in|coming in", r"\bcom(e|es|ing) (in|into)\b", " enter "),
    (" by| past", r"\b(walk|walks|walking|go|goes|run|runs)( straight)? (by|past)\b", " walk pass "),
    ("in the air", r"\bin the air\b", " air "),
    ("in front", r"\bin front( of)?\b", " front "),
    ("next to|side by", r"\bnext to each other\b|\bside by side\b", " together "),
    ("shirt", r"\bt[- ]?shirt\b", " shirt "))]
STOP = set("""a an the this that these those there here it its he she his her hers him they them their theirs we us our you your i me my mine is are was were be been being am do does did done has have had
 and or but if then than so as of to in on at by for with from into onto off out up down over under not no dont doesnt didnt isnt arent wasnt cant couldnt wont should would could can will just only very too really
 some somebody someone something anybody anyone thing things when while where what which who whose how why because about around again also still all any each every own other another
 look looks looking looked like seem seems feel feels get gets getting got go goes going make makes making made let lets one two bit little kind sort man woman guy girl boy person people figure character draw drawing drawn drawings animate animation shot picture film scene frame""".split())
KEEP = set("across through under over out off down up around round two one still other only no all own again twice three where whose who".split())     # small words that carry meaning in some cards; they count little
ODD = {k: b for b, ks in dict(take="took taken", give="gave given", hold="held", sit="sat seated", stand="stood", drink="drank drunk", run="ran", ride="rode ridden", throw="threw thrown", fall="fell fallen", foot="feet", write="wrote written",
       bend="bent", shake="shook shaken", hang="hung", speak="spoke spoken", break_="broke broken", child="children kid kids", leave="left_", lie="lying lay lain", swing="swung", stick="stuck", shrink="shrank shrunk", grow="grew grown", freeze="froze frozen",
       swim="swam", blow="blew blown", tooth="teeth", scarf="scarves", knife="knives", hear="heard", tell="told", sleep="slept asleep", catch="caught", bring="brought", rise="rose risen", spin="spun", color="colour colours coloured", gray="grey greys",
       center="centre", mustache="moustache", pajamas="pyjamas", jewelry="jewellery", tire="tyre", program="programme", theater="theatre", twin="twins", die="dying dead dies").items() for k in ks.split()}
NEAR = [w.split() for w in """glass cup mug tumbler goblet wineglass teacup beaker
bottle flask jug pitcher can carafe
drink sip swallow gulp toast slurp beer wine coffee tea water juice milk soup eat bite straw
phone telephone mobile smartphone cellphone screen tablet
pen pencil brush chalk marker crayon write sign draw
letter paper note card envelope page sheet document newspaper book map photo ticket folder binder file
seat chair sofa couch armchair stool bench settee throne bed
getup rise stand sitdown kneel crouch squat bend
table desk counter bar worktop
typing type keyboard computer laptop piano keys
press push button bell doorbell switch key dial tap poke
elevator lift
walk step stroll march stride wander pace tiptoe limp pass enter leave cross run jog sprint hurry follow guard waiter
glide slide slid skate float hover drift
enter arrive approach come entrance
run jog sprint race chase
jump leap hop bounce skip
dance waltz spin twirl whirl
ride rider horse pony camel donkey elephant bike bicycle cycle motorbike motorcycle scooter saddle gallop trot
car truck van taxi bus train boat ship tram cart driver passenger steering
hug embrace cuddle comfort shoulder
touch pat stroke caress tap cheek
kiss hug embrace
hit punch slap kick blow smack strike thump bang slam
hold grip grasp clutch carry grab
pickup lift take grab
give pass offer exchange
throw toss hurl fling chuck
catch grab
wave greet greeting hail
point show indicate
raise raised lift
handshake greeting greet
turn rotate twist swivel spin
flip mirror mirrored flipped reverse reversed swap
backwards mirrored reversed backward
nowhere ownerless ghost
missing gone vanish disappear lost absent
appear pop suddenly sudden
frozen still motionless statue wax static immobile unmoving photograph photo rigid
stiff rigid wooden robot robotic cardboard cutout puppet
puppet marionette flash cutout
paw claw mitten bear
sausage fat thick chubby balloon
hose noodle spaghetti rubber pipe snake tube
tentacle tail rope octopus squid trunk snake whip lasso
short stubby stub tiny flipper
grow longer stretch lengthen elongate extend
shrink shorter smaller
big bigger large larger huge giant enormous oversized
small smaller tiny little mini
wrong odd strange weird incorrect off funny
broken snapped twisted dislocated
glued stuck attached pasted
line seam outline edge border
sleeve cuff shirt jacket coat sweater jumper pullover cardigan blouse
trousers pants legs
veil cape cloak scarf shawl hair ponytail braid
window pane glass
door gate doorway
wall background backdrop room set
sign poster label letters text word words lettering title caption
ring watch bracelet jewelry nails necklace
eye eyes gaze stare glance pupil squint
mouth lips lip jaw
head face
torso chest body trunk bust
notice react reaction respond ignore
listen listener audience hear
talk speak say chat conversation dialogue speech
nobody none
flicker flickering strobe blink pulse
flash lightning strobe photographer photographers disco paparazzi
light brightness lamp lighting lit
night dark evening midnight
day daylight noon sunny morning
shimmer wobble jitter boil tremble shiver vibrate crawl
jerk jolt hitch stutter skip
sticker decal
computer digital vector artificial ai
child toddler baby kid childlike
size scale proportion
swap swapped switch switched change changed
cut edit transition
after next following
pose posture position
neighbour neighbor beside next
twice double duplicate two
voice voices speaker narrator actor
whisper whispery breathy hoarse husky murmur
close near intimate
noise sound effect sfx thud bang boom rustle creak
music song tune soundtrack
applause clap clapping
early late ahead before sync
quiet silent inaudible faint hear heard
crash crashed error failed
ok okay pass passed green clean fine
intended purpose deliberate meant intentional deliberately
correction feedback note reviewer critic reader comment
joke gag funny punchline humor humour
boring dull empty
water underwater swim swimming
weight heavy weightless
floor ground ice
foot shoe shoes boot boots
leg knee thigh
finger fingers fingertip fingertips knuckle
elbow forearm
disk disc drive storage space
print render export
repair fix correct redo
place location somewhere
front behind layer order
cover hide block hidden covered obscure
through intersect clip clipping penetrate
colleague coworker partner couple pair friend
crowd audience group
together shared share
tray plate dish
bag purse suitcase handbag backpack
hour time clock""".splitlines()]


@lru_cache(None)
def stem(w):
    w = ODD.get(w, w).rstrip("_")
    if len(w) > 4 and w.endswith("ies"):
        w = w[:-3] + "y"
    elif len(w) > 3 and re.search(r"(ss|x|ch|sh)es$", w):
        w = w[:-2]
    elif len(w) > 3 and w.endswith("s") and not w.endswith(("ss", "us", "is")):
        w = w[:-1]
    for e in ("ing", "ed", "ly"):
        if w.endswith(e) and len(w) - len(e) >= 3 and re.search("[aeiouy]", w[:-len(e)]):
            w = w[:-len(e)]
            if len(w) > 3 and w[-1] == w[-2] and w[-1] not in "lsz":
                w = w[:-1]
            break
    return w[:-1] if len(w) > 3 and w.endswith("e") else w


def fitting(text, patterns=PHRASES):
    """The few patterns that can have something to do in this text. Looking for a word costs little, trying a pattern costs much."""
    return [x for x in patterns if any(m in text for m in x[0])]


def words(text, patterns=PHRASES):
    text = " " + text.lower() + " "
    for _, a, b in fitting(text, patterns):
        text = a.sub(b, text)
    return re.findall(r"[a-z]+|\d+", text)


LITTLE = {stem(w) for w in STOP | KEEP}
FAMILY = {}
for n_, line_ in enumerate(NEAR):
    for w_ in line_:
        FAMILY.setdefault(stem(w_), set()).add(n_)
FIND = dict(id=3, title=3, words=3, looks=2.4, asks=1.4, when=1.1, why=.3, do=.3)
BEFORE = dict(when=3, words=2, title=1.8, id=1.8, looks=1.4, asks=1, do=.9, why=.4)


def fields_of(c):
    """The stems of each line of a card."""
    lines = {k: " ".join(c[k]) if k == "asks" else c[k].replace("-", " ") if k == "id" else c[k] for k in FIND}
    patterns = fitting(" " + " \n ".join(lines.values()).lower() + " ")
    return {k: {stem(w) for w in words(v, patterns)} for k, v in lines.items()}


def apart(a, b, most):
    """How many letters are missing, wrong, too many or exchanged with their neighbour. Gives up above `most`."""
    old, last = None, list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        now = [i]
        for j, y in enumerate(b, 1):
            now.append(min(last[j] + 1, now[-1] + 1, last[j - 1] + (x != y)))
            if old and j > 1 and x == b[j - 2] and a[i - 2] == y:
                now[-1] = min(now[-1], old[j - 2] + 1)
        if min(now) > most:
            return most + 1
        old, last = last, now
    return last[-1]


def meant(s, known):
    """The known word that somebody wanted to type, or nothing. Short words need care: 'salt' is not 'slat'."""
    most = 2 if len(s) > 7 else 1 if len(s) > 4 else 0
    near = [(apart(s, v, most), v) for v in known | set(FAMILY) if v[0] == s[0] and abs(len(v) - len(s)) <= most and len(v) > 3]
    near = [x for x in near if x[0] <= most]
    return min(near)[1] if near and most else ""


def search(text, cs, weights):
    """The cards that fit these words best: [(score, card)]. A word counts more the fewer cards have it, and the more telling the line it stands in."""
    raw = list(dict.fromkeys(words(text)))
    ask = [w for w in raw if w not in STOP or w in KEEP]
    if not ask:
        return []
    F = [fields_of(c) for c in cs]
    known = set().union(*(ws for f in F for ws in f.values()))
    terms = []                                                 # each word of the question: its stem, how sure we are of it, how much it counts
    for w in ask:
        s, sure = stem(w), 1.
        if s not in known and s not in FAMILY:                 # a typing error, perhaps
            s, sure = meant(s, known), .8
        if s:
            terms.append((s, sure, .3 if s in LITTLE else 1.))
    if not terms:
        return []
    asked = {s for s, _, _ in terms}
    kin = set().union(*(FAMILY.get(s, ()) for s in asked))
    akin = {w for w, g in FAMILY.items() if g & kin}
    plain, near = [], []                                       # for each card: the weight of every word that was asked for, and of its family
    for f in F:
        p, q = {}, {}
        for k, ws in f.items():
            for w in ws & asked:
                p[w] = max(p[w], weights[k]) + .1 * min(p[w], weights[k]) if w in p else weights[k]
            for w in ws & akin:
                for g in FAMILY[w] & kin:
                    q[g] = max(q.get(g, 0), weights[k])
        plain.append(p)
        near.append(q)
    rare = lambda n: math.log(1 + len(cs) / (n + .5))
    score, hit = [0.] * len(cs), [0.] * len(cs)
    for s, sure, much in terms:
        exact, family = rare(sum(s in p for p in plain)), {g: rare(sum(g in q for q in near)) for g in FAMILY.get(s, ())}
        for i, (p, q) in enumerate(zip(plain, near)):
            v = max([p.get(s, 0) * exact] + [.55 * q[g] * r for g, r in family.items() if g in q])
            score[i] += v * sure * much
            hit[i] += much * (v > 0)
    total = sum(much for _, _, much in terms)
    out = [(v * (.7 + .3 * hit[i] / total), -i) for i, v in enumerate(score) if v > 0]
    return [(v, cs[-i]) for v, i in sorted(out, reverse=True)]


# ------------------------------------------------------------------ a project's own cases
def cases(lib, must=True):
    p = Path(lib) / "cases.csv"
    if not p.is_file():
        if must:
            stop(f"there is no cases.csv in '{lib}'. A library starts with its first case: faults.py add lib={lib} FILM FRAMES CARD \"what is wrong\" \"what a person would do\" by=client")
        return []
    with open(p, newline="", encoding="utf-8-sig") as fh:
        rows = [{k: (v or "").strip() for k, v in r.items() if k} for r in csv.DictReader(fh)]
    if rows and not {"id", "kind", "what is wrong"} <= set(rows[0]):
        stop(f"'{p}' is not a list of cases. It needs the columns {', '.join(COLUMNS)}.")
    return [r for r in rows if r.get("id")]


def case_cards(rows):
    """Cases in the shape of cards, so that the same search reads them."""
    return [dict(id="", title="", words=f"{r['kind']} {r.get('second kind', '')}".replace("-", " "), looks=r["what is wrong"][:600], when=r.get("who", ""), why="", do="", asks=[], row=r) for r in rows]


# ------------------------------------------------------------------ the commands
def options(args, known):
    pos, opt = [], {}
    for a in args:
        m = re.fullmatch(r"-{0,2}([a-z]+)=(.*)", a, re.S)
        if m and m[1] in known:
            opt[m[1]] = m[2]
        elif m and " " not in a:
            stop(f"there is no option '{m[1]}='. Options here: {', '.join(k + '=' for k in known) or 'none'}.")
        else:
            pos.append(a)
    return pos, opt


def number(opt, k, default, low=1, high=10 ** 6):
    try:
        return min(max(int(opt.get(k, default)), low), high)
    except ValueError:
        stop(f"{k}= needs a whole number, not '{opt[k]}'.")


def answer(args, weights, name):
    pos, opt = options(args, ("lib",))
    text = " ".join(pos).strip()
    if not text:
        stop(f"say in a few words what you {'are going to draw' if name == 'before' else 'see'}: faults.py {name} \"...\"")
    own = search(text, case_cards(cases(opt["lib"])), weights) if "lib" in opt else []
    own = [c for v, c in own if v > .5 * own[0][0]][:2]
    got = search(text, [c for c in cards() if name == "find" or c["group"] not in ("checks", "work")], weights)
    got = [c for v, c in got if v > .4 * got[0][0]][:MOST - len(own)]
    rows = []
    for c in got:
        rows += [f"{c['id']}: {c['title']}", "   do: " + gist(c["do"]) if name == "before" else "   looks: " + short(c["looks"], WIDE - 10)]
    for c in own:
        r = c["row"]
        rows += [f"case {r['id'][:20]} ({r['kind'][:30]}, frames {r.get('frames', '')[:30]})", "   " + short(r["what is wrong"], WIDE - 3)]
    if not rows:
        return say([f"Nothing here fits \"{short(text, 80)}\"."], "Try other words for what you see, or look through the groups: faults.py list", code=1)
    more = f" lib={opt['lib']}" if own else ""
    return say(rows, f"The whole card, and its picture: faults.py show {got[0]['id'] if got else own[0]['row']['id']}{more}")


def before(args):
    return answer(args, BEFORE, "before")


def find(args):
    return answer(args, FIND, "find")


def jpeg_size(p):
    """Width and height from the head of a jpg. (0, 0) if it is none."""
    with open(p, "rb") as fh:
        b = fh.read(300000)
    i = 2
    while b[:2] == b"\xff\xd8" and i + 9 < len(b):
        if b[i] != 0xFF:
            i += 1
        elif 0xC0 <= b[i + 1] <= 0xCF and b[i + 1] not in (0xC4, 0xC8, 0xCC):
            return int.from_bytes(b[i + 7:i + 9], "big"), int.from_bytes(b[i + 5:i + 7], "big")
        elif b[i + 1] == 0xFF or b[i + 1] == 0x01 or 0xD0 <= b[i + 1] <= 0xD8:
            i += 1 if b[i + 1] == 0xFF else 2
        else:
            i += 2 + int.from_bytes(b[i + 2:i + 4], "big")
    return 0, 0


def picture_line(p, what):
    if not p.is_file():
        return "picture: no picture yet"
    w, h = jpeg_size(p)
    return f"picture: {p}\n  {what}, {w} x {h}, {p.stat().st_size / 1000:.0f} KB, about {round(w * h / 750 / 10) * 10} tokens to open"


def show(args):
    pos, opt = options(args, ("lib",))
    if len(pos) != 1:
        stop("show needs one id, for example: faults.py show hand-paw")
    name = pos[0].strip().removesuffix(".md")
    for c in cards():
        if c["id"] == name.lower():
            text = (HOME / "cards" / f"{c['id']}.md").read_text(encoding="utf-8").rstrip()
            pic = HOME / "pictures" / f"{c['id']}.jpg"
            return say([text, picture_line(pic, "bad with a red corner, good with a green one")], "Open the picture if the words are not enough." if pic.is_file() else f"More like this: faults.py list {c['group']}")
    if "lib" in opt:
        for r in cases(opt["lib"]):
            if r["id"] == name:
                p = next((q for e in (".jpg", ".jpeg", ".png") for q in [Path(opt["lib"]) / "pictures" / (name + e)] if q.is_file()), Path("-"))
                return say([f"{k}: {short(r[k], 500)}" for k in COLUMNS if r.get(k)] + [picture_line(p, "from the film")], f"What to do about it: faults.py show {r['kind']}")
    return say([f"There is no card '{name[:60]}'. The nearest: {', '.join(nearest(name[:60]))}."], "Or say what you see: faults.py find \"...\"", code=1)


def page_of(rows, opt):
    n = number(opt, "page", 1)
    last = max(1, math.ceil(len(rows) / ROWS))
    n = min(n, last)
    return rows[(n - 1) * ROWS:n * ROWS], n, last


def list_(args):
    pos, opt = options(args, ("page",))
    if not pos:
        G = groups()
        rows, n, last = page_of([f"{g:7} {len(cs):4}  {short(GROUPS.get(g, ''), 80)}" for g, cs in G.items()], opt)
        return say(rows, f"{len(cards())} cards. One group: faults.py list hands")
    g = group_named(pos[0])
    rows, n, last = page_of([f"{c['id']}: {c['title'][:60]}" for c in groups()[g]], opt)
    return say(rows, (f"Page {n} of {last}. The next one: faults.py list {g} page={n + 1}. " if n < last else "") + f"One card: faults.py show {rows[0].split(':')[0]}")


def ask(args):
    pos, opt = options(args, ("n", "page", "ids"))
    if not pos:
        stop(f"ask needs a group, for example: faults.py ask hands. There are: {', '.join(list(groups())[:20])}.")
    G = list(dict.fromkeys(group_named(p) for p in pos))
    n, page = number(opt, "n", 8, 1, 20), number(opt, "page", 1)
    lists = [[(c["asks"][k], c["id"]) for k in range(2) for c in groups()[g] if len(c["asks"]) > k] for g in G]
    mixed = [q[i] for i in range(max(map(len, lists))) for q in lists if i < len(q)]      # one from each group in turn, the most important first
    part = mixed[(page - 1) * n:page * n]
    if not part:
        stop(f"there are only {len(mixed)} questions in {' and '.join(G)}.")
    rows = [f"{(page - 1) * n + i + 1}. {short(q)}" + (f"  [{c}]" if opt.get("ids") else "") for i, (q, c) in enumerate(part)]
    left = len(mixed) - page * n
    return say(rows, 'Every "no" is a fault.' + ("" if opt.get("ids") else " Which one: the same command with ids=yes.") + (f" {left} more questions: page={page + 1}" if left > 0 else ""))


# ------------------------------------------------------------------ an exam for a reviewer
def eyes():
    try:
        import cv2
        import numpy as np
    except ImportError as e:
        stop(f"this Python has no '{e.name}'. add and exam need numpy and opencv (package opencv-python-headless). All other commands work without them.")
    return cv2, np


def halves(p, cv2, np):
    """The bad and the good half of a plate. The coloured marks are covered at the same places in both, so that they tell nothing."""
    im = cv2.imread(str(p))
    if im is None:
        return None
    h, w = im.shape[:2]
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
    strong = (hsv[..., 1] > 130) & (hsv[..., 2] > 80)
    red, green = strong & ((hsv[..., 0] < 9) | (hsv[..., 0] > 171)), strong & (hsv[..., 0] > 38) & (hsv[..., 0] < 88)
    best = None
    for (H, W), (y, x) in (((h, w // 2), (0, w - w // 2)), ((h // 2, w), (h - h // 2, 0))):       # beside each other, or one below the other
        z, marks = max(8, round(min(H, W) * .14)), []
        for right, wrong, oy, ox in ((red, green, 0, 0), (green, red, y, x)):                      # red in a corner of the first half, green in one of the second
            corners = [(cy, cx) for cy in (0, H - z) for cx in (0, W - z)]
            part = lambda m, c: m[oy + c[0]:oy + c[0] + z, ox + c[1]:ox + c[1] + z]
            c = max(corners, key=lambda c: int(part(right, c).sum()) - int(part(wrong, c).sum()))
            ys, xs = np.nonzero(part(right, c))
            marks.append((int(part(right, c).sum()) - int(part(wrong, c).sum()), (c[0] + ys.min(), c[0] + ys.max() + 1, c[1] + xs.min(), c[1] + xs.max() + 1) if len(ys) else None))
        v = min(m[0] for m in marks)
        if v > 12 and (best is None or v > best[0]):
            best = v, (H, W), (y, x), [m[1] for m in marks]
    if not best:
        return None
    _, (H, W), (y, x), places = best
    bad, good = im[:H, :W].copy(), im[y:y + H, x:x + W].copy()
    for a in (bad, good):
        for t, b, l, r in places:
            a[max(t - 3, 0):b + 3, max(l - 3, 0):r + 3] = 128
    return bad, good


def exam(args):
    pos, opt = options(args, ("group", "n", "lib", "seed"))
    if len(pos) != 1:
        stop("exam needs a new folder: faults.py exam OUTDIR [group=hands n=20 lib=DIR]")
    cv2, np = eyes()
    out, n = Path(pos[0]), number(opt, "n", 20, 2, 200)
    key = out.with_name(out.name + "-key")
    for d in (out, key):
        if d.exists() and (not d.is_dir() or any(d.iterdir())):
            stop(f"'{d}' is not empty. An exam needs a new folder.")
    g = group_named(opt["group"]) if "group" in opt else None
    rng = random.Random(opt.get("seed"))
    group = {c["id"]: c["group"] for c in cards()}
    plates, skipped = [], []
    for p in sorted((HOME / "pictures").glob("*.jpg")):
        if p.stem in group and g in (None, group[p.stem]):
            plates.append(p)
    own_bad, own_good = [], []
    for r in cases(opt["lib"]) if "lib" in opt else ():
        p = Path(opt["lib"]) / "pictures" / f"{r['id']}.jpg"
        if p.is_file() and g in (None, group.get(r["kind"], "other")) or p.is_file() and r["kind"] == "fine":
            (own_good if r["kind"] == "fine" else own_bad).append((p, r["kind"]))
    for q in (plates, own_bad, own_good):
        rng.shuffle(q)
    good, bad = [(p, "fine") for p, _ in own_good[:n // 2]], own_bad[:n // 2]
    for p in plates:                                           # one half of each plate, never both, or the reader could compare
        if len(bad) >= n - n // 2 and len(good) >= n // 2:
            break
        two = halves(p, cv2, np)
        if two is None:
            skipped.append(p.stem)
        elif len(good) < n // 2 and (len(good) <= len(bad) or len(bad) >= n - n // 2):
            good.append((two[1], p.stem))
        else:
            bad.append((two[0], p.stem))
    both = [(a, k, "yes") for a, k in bad] + [(a, k, "no") for a, k in good]
    if not bad:
        stop("there are no pictures of faults for this exam yet" + (f" in the group {g}" if g else "") + ". They come from assets/faults/pictures and from lib=DIR.")
    rng.shuffle(both)
    out.mkdir(parents=True, exist_ok=True)
    key.mkdir(parents=True, exist_ok=True)
    with open(key / "key.csv", "w", newline="") as fh, open(out / "answers.csv", "w", newline="") as fa:
        k, a = csv.writer(fh), csv.writer(fa)
        k.writerow(["number", "fault", "kind", "group"])
        a.writerow(["number", "is something wrong here? yes or no", "what"])
        for i, (im, kind, fault) in enumerate(both, 1):
            im = im if isinstance(im, np.ndarray) else cv2.imread(str(im))
            cv2.imwrite(str(out / f"{i:03d}.jpg"), im, [cv2.IMWRITE_JPEG_QUALITY, 88])
            k.writerow([i, fault, kind, group.get(kind, "other")])
            a.writerow([i, "", ""])
    rows = [f"{len(both)} pictures in {out}: {len(bad)} with a fault, {len(good)} without. The reader fills in {out / 'answers.csv'}.",
            f"The key is in {key}. Do not give it to the reader, and do not name it."]
    if len(both) < n:
        rows.append(f"You wanted {n}. There are not more pictures yet." + ("" if good else " None is faultless, so this exam cannot count false alarms."))
    if skipped:
        rows.append(f"Left out, because the red and green marks were not found: {', '.join(skipped[:4])}{' ...' if len(skipped) > 4 else ''}.")
    return say(rows, f"Afterwards: faults.py mark {out} {out / 'answers.csv'}")


def mark(args):
    pos, _ = options(args, ())
    if len(pos) != 2:
        stop("mark needs the folder of the exam and the answers: faults.py mark OUTDIR OUTDIR/answers.csv")
    key, given = Path(pos[0]).with_name(Path(pos[0]).name + "-key") / "key.csv", Path(pos[1])
    for p in (key, given):
        if not p.is_file():
            stop(f"there is no file '{p}'." + (" It is made by faults.py exam." if p == key else ""))
    with open(key, newline="") as fh:
        K = {int(r["number"]): r for r in csv.DictReader(fh)}
    said = {}
    for t in given.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        m = re.match(r"\W*(\d+)\W+(yes|no|y|n|fault|fine|ok)\b", t, re.I)
        if m and int(m[1]) in K:
            said[int(m[1])] = m[2].lower() in ("yes", "y", "fault")
    if not said:
        stop(f"no answers in '{given}'. One line for each picture: 7,yes,the thumb is on the wrong side")
    line = lambda ks: (sum(K[i]["fault"] == "yes" and said.get(i, False) for i in ks), sum(K[i]["fault"] == "yes" for i in ks), sum(K[i]["fault"] == "no" and said.get(i, False) for i in ks), sum(K[i]["fault"] == "no" for i in ks))
    a, b, c, d = line(K)
    rows = [f"Found {a} of {b} faults. {c} false alarm{'s' * (c != 1)} on {d} faultless pictures."]
    if len(said) < len(K):
        rows.append(f"{len(K) - len(said)} pictures have no answer. They count as \"nothing seen\".")
    by = {g: line([i for i in K if K[i]["group"] == g]) for g in dict.fromkeys(r["group"] for r in K.values())}
    worst = sorted(by.items(), key=lambda t: t[1][0] - t[1][1])
    rows += [f"  {g}: {v[0]} of {v[1]} found, {v[2]} false alarms on {v[3]}" for g, v in worst[:6]] if len(by) > 1 else []
    lost = [f"{i} {K[i]['kind']}" for i in K if K[i]["fault"] == "yes" and not said.get(i, False)]
    if lost:
        rows.append(f"Missed: {', '.join(lost[:8])}{f' and {len(lost) - 8} more' if len(lost) > 8 else ''}.")
    false = [str(i) for i in K if K[i]["fault"] == "no" and said.get(i, False)]
    if false:
        rows.append(f"False alarms: pictures {', '.join(false[:12])}{' ...' if len(false) > 12 else ''}.")
    return say(rows, "It counts yes and no only. Read what the reader wrote beside each yes." + (f" The question for what was missed: faults.py show {lost[0].split()[1]}" if lost and lost[0].split()[1] in {c["id"] for c in cards()} else ""))


# ------------------------------------------------------------------ a new case
@contextmanager
def alone(folder):
    """Several helpers may add at the same time. One after the other."""
    with open(folder / ".lock", "w") as fh:
        try:
            import fcntl
            fcntl.flock(fh, fcntl.LOCK_EX)
        except ImportError:
            pass
        yield


def add(args):
    pos, opt = options(args, ("lib", "by", "grade", "who", "second", "missed", "repair", "note", "box", "fps", "new"))
    if "lib" not in opt or len(pos) != 5:
        stop('add needs: lib=DIR FILM FRAMES CARD "what is wrong" "what a person would do" by=client')
    film, frames, kind, wrong, do = pos
    if "by" not in opt:
        stop("say who found it: by=client, by=reader, by=program ... Later that shows what only the client sees.")
    ids = {c["id"] for c in cards()} | {"fine"}
    for k in (kind, opt.get("second", kind)):
        if k not in ids and opt.get("new") != "yes":
            stop(f"there is no card '{k}'. The nearest: {', '.join(nearest(k))}. A faultless picture: fine. Really a new kind: add new=yes, and write a card for it.")
    m = re.fullmatch(r"(\d+)(?:-(\d+))?", frames)
    if not m or int(m[2] or m[1]) < int(m[1]):
        stop(f"FRAMES is one number or a range like 2204-2216, not '{frames}'.")
    cv2, np = eyes()
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import filmcheck as fc
    src, a, b = fc.Source(film, opt.get("fps")), int(m[1]), int(m[2] or m[1])
    want = list(dict.fromkeys(min(src.numbers, key=lambda f: abs(f - (a + (b - a) * i / 3))) if src.kind == "folder" else round(a + (b - a) * i / 3) for i in range(4)))
    if a < src.numbers[0] or b > src.numbers[-1]:
        stop(f"the film has the frames {src.numbers[0]} to {src.numbers[-1]}, not {frames}.")
    box = fc.get_box(opt)
    w = 1080 if len(want) == 1 else 540
    got = src.grab(want, w, box) if box else src.grab(want, w)
    ims = [got[f] for f in want if f in got]
    if len(ims) < len(want):
        stop(f"only {len(ims)} of {len(want)} pictures could be read.")
    im = ims[0] if len(ims) == 1 else fc.tiles(ims, 2)
    k = min(1, 1100 / im.shape[1], 800 / im.shape[0])
    im = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else im
    for q in (85, 75, 65, 50, 35, 20):
        data = cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, q])[1].tobytes()
        if len(data) <= 200_000:
            break
    lib = Path(opt["lib"])
    (lib / "pictures").mkdir(parents=True, exist_ok=True)
    with alone(lib):
        rows = cases(lib, must=False)
        head = COLUMNS
        if (lib / "cases.csv").is_file() and (lib / "cases.csv").stat().st_size:
            with open(lib / "cases.csv", newline="", encoding="utf-8-sig") as fh:
                head = next(csv.reader(fh))
        else:
            with open(lib / "cases.csv", "w", newline="", encoding="utf-8") as fh:
                csv.writer(fh).writerow(head)
        name = f"c{max([int(r['id'][1:]) for r in rows if re.fullmatch(r'c[0-9]+', r['id'])] or [0]) + 1:04d}"
        row = {"id": name, "first": a, "last": b, "frames": frames, "kind": kind, "second kind": opt.get("second", ""), "who": opt.get("who", ""), "what is wrong": wrong, "what a person would do": do, "grade": opt.get("grade", ""),
               "found by": opt["by"], "read but not named by": opt.get("missed", ""), "repair package": opt.get("repair", ""), "note": opt.get("note", "")}
        (lib / "pictures" / f"{name}.jpg").write_bytes(data)
        text = (lib / "cases.csv").read_bytes()
        with open(lib / "cases.csv", "a", newline="", encoding="utf-8") as fh:
            if not text.endswith(b"\n"):
                fh.write("\n")
            csv.DictWriter(fh, head, extrasaction="ignore").writerow(row)
    note = "" if kind in ids else f" There is no card '{kind}' yet: write {HOME / 'cards' / (kind + '.md')}."
    return say([f"Case {name} is in {lib} with a picture of {len(ims)} frame{'s' * (len(ims) > 1)}, {im.shape[1]} x {im.shape[0]}.{note}"], f"See it: faults.py show {name} lib={lib}")


def stats(args):
    pos, opt = options(args, ("lib",))
    if "lib" not in opt or pos:
        stop("stats needs the library of a project: faults.py stats lib=DIR")
    R = cases(opt["lib"])
    if not R:
        stop(f"the library in '{opt['lib']}' is empty. The first case: faults.py add lib={opt['lib']} FILM FRAMES CARD \"what is wrong\" \"what a person would do\" by=client")
    who = lambda r: (r.get("found by") or "not said").strip().lower()
    count = lambda xs: sorted({x: xs.count(x) for x in xs}.items(), key=lambda t: (-t[1], t[0]))
    faults = [r for r in R if r["kind"] != "fine"]
    by, kinds = count([who(r) for r in faults]), count([r["kind"] for r in faults])
    rows = [f"{len(faults)} cases, {len(kinds)} kinds" + (f", and {len(R) - len(faults)} faultless pictures" if len(R) > len(faults) else "") + "."]
    rows.append("Found by: " + ", ".join(f"{w[:30]} {n}" for w, n in by[:8]) + (f" and {len(by) - 8} others" if len(by) > 8 else "") + ".")
    for k, n in kinds[:12]:
        rows.append(f"  {n:4}  {k[:40]}: " + ", ".join(f"{w[:20]} {m}" for w, m in count([who(r) for r in faults if r["kind"] == k])[:4]))
    if len(kinds) > 12:
        rows.append(f"  and {len(kinds) - 12} more kinds with {sum(n for _, n in kinds[12:])} cases")
    only = [k for k, _ in kinds if all(who(r).startswith("client") for r in faults if r["kind"] == k)]
    rows.append(f"Only the client found: {', '.join(only[:8])}{f' and {len(only) - 8} more' if len(only) > 8 else ''}. No check and no reader has seen these." if only else "There is no kind that only the client found.")
    return say(rows, f"The question that would have found it: faults.py show {(only or [kinds[0][0]])[0]}")


COMMANDS = dict(before=before, find=find, show=show, list=list_, ask=ask, exam=exam, mark=mark, add=add, stats=stats)


def main(argv):
    if not argv or argv[0] in ("-h", "--help", "help"):
        return say([__doc__], "Start with before or find.")
    if argv[0] not in COMMANDS:
        stop(f"there is no command '{argv[0]}'. There are: {', '.join(COMMANDS)}.")
    return COMMANDS[argv[0]](argv[1:])


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
