"""Every kind of fault, put into the example film once on purpose, and beside it the same thing told as it should be. evals.py tries them. Each began as a fault that somebody found in a real film: when a client or a viewer finds a
new one, it is added here first, evals.py shows that it gets through, and then something is built that stops it.

    @fault("person changed", "he stands somewhere else when the view comes back")      the cell of assets/elements.json, and what one sees
    @fault(..., by="world goeson")      only if these gates name it, it counts: not one that says something else about the same shot by luck
    @allowed("person changed", ...)     the same, but the storyboard says why. Nobody may object: a check that forbids an idea is a fault too
    def name(b, h): ...                 changes the storyboard b (shots 1 to 4: both, him, her, both) and the folder h of the film

The film: she sits on a bench, he stands beside her, at a bus stop with one floor plan and three painted views (A both, B her, C him). A cup stands on the ground."""
import copy
import gzip
import json
import re
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
ALL = {}


def _add(cell, say, by, good):
    def keep(f):
        ALL[f.__name__.replace("_", "-")] = dict(cell=cell, say=say, by=by.split(), good=good, do=f)
        return f
    return keep


def fault(cell, say, by=""):
    return _add(cell, say, by, False)


def allowed(cell, say):
    return _add(cell, say, "", True)


# -------------------------------------------------------------------- the film they are put into
CUP = """import skia as sk
HEADS = {heads}
def draw(c, state):
    for p in (sk.Paint(AntiAlias=True, Color=0xff{colour}), sk.Paint(AntiAlias=True, Color=0xff2b2027, Style=sk.Paint.kStroke_Style, StrokeWidth=4)):
        c.drawRoundRect([{box}], 12, 12, p)
    c.grip(0, {grip})
"""
LETTER = """import skia as sk
HEADS = {heads}
def draw(c, state):
    c.drawRect([-75, -210, 75, 0], sk.Paint(AntiAlias=True, Color=0xfff4efdf))
    c.grip(0, -20)
    for i, w in enumerate(("NO BUS", "TODAY") if not state.get("back") else ()):
        c.drawString(w, -66, -150 + 40 * i, sk.Font(None, 32), sk.Paint(AntiAlias=True, Color=0xff2b2027))
"""
BEAM = """import skia as sk
HEADS = 7
def draw(c, state):
    q = sk.Path()
    q.moveTo(-300, -1500); q.lineTo(120, -1500); q.lineTo(420, 0); q.lineTo(-700, 0); q.close()
    c.drawPath(q, sk.Paint(AntiAlias=True, Color=0x50fff2b0))
"""
GUEST = """import skia as sk
P = lambda c: sk.Paint(AntiAlias=True, Color=0xff000000 | c)
L = sk.Paint(AntiAlias=True, Color=0xff2b2027, Style=sk.Paint.kStroke_Style, StrokeWidth=5)
def limb(c, *p):
    for w, q in ((64, 0x2b2027), (54, 0x5b7d8c)):
        for a, b in zip(p, p[1:]): c.drawLine(*a, *b, sk.Paint(AntiAlias=True, Color=0xff000000 | q, StrokeWidth=w, StrokeCap=sk.Paint.kRound_Cap))
    c.drawCircle(*p[-1], 34, P(0xd49b74))
def draw(c, state):
    c.head((0, -113), (0, 113)); c.feet((-60, 1360), (60, 1360))
    for x in (-60, 60): c.drawRect([x - 40, 700, x + 40, 1360], P(0x303848))
    for p in (P(0x5b7d8c), L): c.drawRoundRect([-190, 150, 190, 760], 60, 60, p)
    c.drawRect([-34, 80, 34, 180], P(0xd49b74))
    with c.part("face"):
        for p in (P(0xe8bd9b), L): c.drawOval([-84, -116, 84, 113], p)
    for x in (-34, 34):
        with c.part("eye"):
            c.drawOval([x - 17, -11, x + 17, 9], P(0xf7f1e6))
            with c.part("iris"): c.drawCircle(x, -1, 8, P(0x4b3226))
        with c.part("brow"): c.drawRect([x - 20, -36, x + 20, -30], P(0x2b2027))
    with c.part("mouth"): c.drawRect([-25, 62, 25, 65], P(0x2b2027))
    with c.part("hair"): c.drawOval([-90, -130, 90, -40], P(0x4a3530))
"""


def thing(h, name, heads=.42, colour="e8e2d4", box="-40, -90, 40, 0", grip=-45, text=CUP):
    (h / "things" / f"{name}.py").write_text(text.format(heads=heads, colour=colour, box=box, grip=grip) if text is not BEAM else text, encoding="utf-8")


def side_by_side(table):
    """The film table of the example, its last shot as it was when the questions were examined: both whole, side by side, from the first camera. The film itself stages that shot in depth (board.py, staging); an exam keeps its pictures, or its old numbers say nothing."""
    first, last = (next(r for r in table["shots"] if r["shot"] == n) for n in ("101", "104"))
    last["camera"] = first["camera"]
    for q in last["people"]:
        for k in ("face", "away", "in_front_of", *["changes"] * (q["who"] == "ann")):
            q.pop(k, None)
        q["stands"] = next(p["stands"] for p in first["people"] if p["who"] == q["who"])
    return table


def one_picture(b):
    """The same for its storyboard: the attempts change people, things and light of the last shot, and all of that has to lie in one picture."""
    last = b["shots"][3]
    last["setup"], last["alive"] = "A", [e for e in last["alive"] if "her face" not in e[1]]
    b["setups"].pop("D")
    b["setups"]["A"]["stage"] = "every attempt needs both of them and the ground in one picture"
    for q in last["people"]:
        q.pop("face", None)
    last["people"][0].pop("changes")
    b["states"]["start"]["ben"].pop("where")
    b["states"]["changes"] = [c for c in b["states"]["changes"] if c["what"] != "where"]
    b["sounds"] = [q for q in b["sounds"] if q["sound"] != "step"]


def film(home, example):
    """The example film with a cup in it, small and without the breathing of the bodies: so one attempt takes seconds."""
    shutil.copytree(example, home, ignore=shutil.ignore_patterns("out"))
    (home / "things").mkdir()
    thing(home, "cup")
    thing(home, "letter", 1.1, text=LETTER)
    about = json.loads((home / "about.json").read_text(encoding="utf-8"))
    (home / "about.json").write_text(json.dumps({**about, "frame": [960, 540]}), encoding="utf-8")
    b = read(home)
    one_picture(b)
    for u in b["setups"].values():
        for q in u["people"]:
            q["lives"] = False
    b["setups"]["A"]["things"] = [{"thing": "cup", "on": "ground", "x": 620, "y": 1960}]
    b["states"]["start"]["cup"] = {"is": "full", "at": "on the ground beside ann"}
    write(home, b)


def read(home):
    return json.loads((home / "boards" / "1-stop.json").read_text(encoding="utf-8"))


def write(home, b):
    (home / "boards" / "1-stop.json").write_text(json.dumps(b, ensure_ascii=False, indent=1), encoding="utf-8")


def new(b, shot=4):
    """A set-up of its own for this shot, begun as a copy: as when somebody writes a new one and forgets something."""
    b["setups"]["D"] = copy.deepcopy(b["setups"][b["shots"][shot - 1]["setup"]])
    b["shots"][shot - 1]["setup"] = "D"
    return b["setups"]["D"]


def of(b, shot, who):
    return next(q for q in b["shots"][shot - 1]["people"] if q["who"] == who)


def says(b, at, who, what, was, now, why):
    """A line in the ledger of states."""
    b["states"]["start"].setdefault(who, {})[what] = was
    b["states"]["changes"] = sorted([*b["states"]["changes"], {"at": at, "who": who, "what": what, "from": was, "to": now, "because": why}], key=lambda c: c["at"])


def happens(b, at, words, shot=4):
    s = b["shots"][shot - 1]
    s["alive"] = sorted([*s["alive"], [at, words]])


def letter(b, h=None, **more):
    b["shots"][3]["things"] = [{"thing": "letter", "hand": "ann", "which": "right", **more}]


# -------------------------------------------------------------------- somebody or something changed
@fault("person changed", "he stood beside her, and when this view comes back nobody is there", by="world goeson")
def person_gone(b, h):
    d = new(b)
    d["people"], b["shots"][3]["people"] = ([q for q in Q if q["who"] != "ben"] for Q in (d["people"], b["shots"][3]["people"]))
    d["heads"].pop("ben")


@fault("person changed", "he stands somewhere else when the view comes back", by="world")
def person_elsewhere(b, h):
    of(b, 4, "ben")["stands"] = [3250, 1905]


@allowed("person changed", "he has gone over to the window, and the ledger says why")
def person_goes(b, h):
    person_elsewhere(b, h)
    says(b, 450, "ben", "place", "at the sign", "at the window", "he makes room for her")


@fault("person changed", "somebody is there who was not there before", by="board world")
def person_new(b, h):
    d = new(b)
    d["heads"]["carl"] = .1
    d["people"].append({"who": "carl", "take": "ben-waits", "stands": [3400, 1905], "lives": False})
    shutil.copy(h / "cast/ben.json", h / "cast/carl.json")
    b["states"]["start"]["carl"] = {"posture": "stands", "left hand": "empty", "right hand": "empty", "wears": "green shirt"}


@fault("person changed", "she sits, and after the cut she stands", by="posture_cut")
def posture_jumps(b, h):
    of(b, 4, "ann")["from"] = -60
    b["shots"][2]["people"][0]["then"] = [[20, "ann-takes-it-in"]]


@fault("person changed", "the two have changed sides", by="sides world")
def sides_swapped(b, h):
    of(b, 4, "ann")["stands"], of(b, 4, "ben")["stands"] = [2633, 1905], [1207, 1905]


@fault("thing changed", "the cup is gone when the view comes back", by="goeson")
def thing_gone(b, h):
    new(b)["things"] = []


@fault("thing changed", "the cup stands two steps away, and nobody has touched it", by="world goeson")
def thing_elsewhere(b, h):
    new(b)["things"][0]["x"] = 2150


@allowed("thing changed", "he has picked the cup up and put it down beside the sign")
def thing_carried(b, h):
    thing_elsewhere(b, h)
    says(b, 300, "cup", "at", "beside ann", "beside the sign", "ben has picked it up and put it down there")


@allowed("thing changed", "the cup is written down once, in metres, and the wind has rolled it away in the last shot")
def thing_lies_once(b, h):
    b["setups"]["A"]["things"] = []
    b["lies"] = [{"thing": "cup", "on": "ground", "spot": [-0.67, 4.6]}]
    b["shots"][3]["things"] = [{"thing": "cup", "spot": [1.7, 4.6], "on": "ground", "because": "the wind has rolled it there"}]


@fault("thing changed", "the same cup is another drawing in another shot", by="world")
def thing_other_look(b, h):
    thing(h, "mug", colour="7a2a2a")
    new(b)["things"][0].update(thing="mug", name="cup")


@fault("hand changed", "she holds a letter, and after the cut her hand is empty", by="goeson board")
def held_thing_gone(b, h):
    b["states"]["start"]["ann"]["right hand"] = "letter"
    b["setups"]["A"]["things"].append({"thing": "letter", "hand": "ann", "which": "right"})
    d = new(b)
    d["things"] = d["things"][:1]


@fault("hand changed", "a letter is in her hand that was not there before, and no word says where it comes from", by="itself")
def held_thing_from_nowhere(b, h):
    letter(b)


@allowed("hand changed", "she pulls a letter out of her pocket")
def held_thing_comes_out(b, h):
    letter(b)
    happens(b, 470, "she pulls a letter out of her pocket")


@fault("clothes changed", "her pullover has another colour in one shot", by="samelook drawn")
def clothes_change(b, h):
    f = h / "takes/ann-stands-up.json.gz"
    t = json.loads(gzip.open(f).read())
    gzip.open(f, "wt").write(json.dumps(t).replace(t["people"]["ann"]["look"]["top"]["colour"], "3355aa"))


@fault("light changed", "evening outside, and in the next shot noon", by="world")
def hour_jumps(b, h):
    for e in ("json", "back.png", "far.png", "ground.png", "sky.png"):
        shutil.copy(h / f"places/stop_ann.{e}", h / f"places/stop_noon.{e}")
    q = json.loads((h / "places/stop_noon.json").read_text(encoding="utf-8"))
    q["made"]["hour"] = "noon"
    (h / "places/stop_noon.json").write_text(json.dumps(q), encoding="utf-8")
    b["setups"]["B"]["painting"] = "stop_noon"


@allowed("light changed", "she remembers the noon when she came, and then it is evening again")
def hour_told(b, h):
    hour_jumps(b, h)
    says(b, 312, "stop", "light", "evening", "noon", "she remembers the noon when she came")
    says(b, 456, "stop", "hour", "noon", "evening", "the memory ends")


@fault("room changed", "one view of the place was painted by hand and does not come from its plan: door and window may be anywhere", by="world")
def room_by_hand(b, h):
    f = h / "places/stop_ann.json"
    q = json.loads(f.read_text(encoding="utf-8"))
    q.pop("made")
    f.write_text(json.dumps(q), encoding="utf-8")


@fault("effect changed", "she gets dirty, and in the next shot she is clean", by="board")
def stain_gone(b, h):
    b["states"]["marks"] = [{"what": "ann", "is": "dirty", "how": "mud on the pullover", "from": 3, "because": "a car splashes her"}]


def glasses(b, h, *held):
    shutil.copy(HERE.parent / "assets" / "kit" / "worn-glasses.py", h / "things" / "glasses.py")
    b["shots"][3]["things"] = [{"thing": "glasses", "held": [list(q) for q in held]}]
    happens(b, 460, "her glasses are pushed up into her hair")


@allowed("thing touch", "her glasses are pushed up into her hair")
def glasses_worn(b, h):
    glasses(b, h, (0, "ann hair"))


@fault("thing touch", "her glasses jump from her hair to his nose, and no hand has moved them", by="asked")
def glasses_jump(b, h):
    glasses(b, h, (0, "ann hair"), (90, "ben eyes"))


@fault("thing touch", "a hat on the head of somebody who is not there", by="board")
def hat_on_nobody(b, h):
    glasses(b, h, (0, "carl hair"))


# -------------------------------------------------------------------- without a cause
@fault("thing cause", "the cup slides across the ground, and nobody touches it", by="itself")
def thing_moves_itself(b, h):
    b["shots"][3]["things"] = [{"thing": "cup", "path": [[60, 620, 1960], [90, 1050, 1960]]}]


@fault("thing moves", "a path in the wrong form: a slip of the pen, and nobody knows what is meant", by="refused")
def path_in_wrong_form(b, h):
    b["shots"][3]["things"] = [{"thing": "cup", "path": [[60, [620, 1960]], [90, [1050, 1960]]], "because": "the wind"}]


@allowed("thing cause", "the wind pushes the cup")
def wind_takes_cup(b, h):
    thing_moves_itself(b, h)
    b["shots"][3]["things"][0]["because"] = "the wind"


@fault("room changed", "the light in the window goes out, and nobody did it", by="itself")
def window_goes_dark(b, h):
    new(b)["state"] = {"window": "dark"}


@allowed("room changed", "somebody in the house goes to bed, and the window is dark")
def window_told(b, h):
    window_goes_dark(b, h)
    says(b, 460, "window", "is", "lit", "dark", "somebody in the house goes to bed")


@fault("effect cause", "a cloud of dust bursts on her chest: nothing causes it, and she does not react", by="itself")
def dust_from_nothing(b, h):
    b["shots"][3]["effects"] = [{"effect": "dust", "at": [1300, 1000], "size": 3, "from": 120, "frames": 30}]


@allowed("effect cause", "she beats the dust out of her pullover")
def dust_told(b, h):
    dust_from_nothing(b, h)
    b["shots"][3]["effects"][0]["because"] = "she beats it out of her pullover"


# -------------------------------------------------------------------- looks and speaks to
@fault("face aim", "he answers her and looks to the other side", by="sides")
def eyes_away(b, h):
    of(b, 2, "ben")["changes"] = [[40, {"look": [1, 0]}]]


@fault("face aim", "he looks at somebody who is not there: a slip of the pen", by="board")
def eyes_at_nobody(b, h):
    of(b, 2, "ben")["changes"] = [[40, {"look": "anna"}]]


@allowed("face aim", "he looks at her, by name, and then at us")
def eyes_aim(b, h):
    of(b, 2, "ben")["changes"] = [[40, {"look": "ann"}], [100, {"look": "us"}]]


@fault("face aim", "he answers her with head and body turned away", by="sides")
def turned_away(b, h):
    of(b, 2, "ben")["mirror"] = True


@fault("sound cause", "a voice of somebody who is not there", by="speakers")
def voice_of_nobody(b, h):
    b["lines"][2]["who"] = "carl"


# -------------------------------------------------------------------- does one see what the shot is about?
@fault("shot pace", "the letter that the shot is about is seen for six pictures", by="visible")
def point_too_short(b, h):
    letter(b, **{"from": 120, "until": 126})
    happens(b, 576, "she shows him a letter: no bus today")


@allowed("shot pace", "the letter is seen for two seconds and a half")
def point_long_enough(b, h):
    thing(h, "letter", 2.6, text=LETTER)
    letter(b, **{"from": 114})
    happens(b, 570, "she shows him a letter: no bus today")


@fault("thing read", "the letter that the shot is about is smaller than a coin", by="visible things_seen")
def point_too_small(b, h):
    letter(b, size=6)
    happens(b, 570, "he sees the letter")


@fault("thing read", "the bag that the shot is about stands hidden behind her", by="visible")
def point_covered(b, h):
    thing(h, "bag", .9, "7a5a2a")
    b["setups"]["A"]["things"].append({"thing": "bag", "on": "ground", "x": 1285, "y": 1800, "behind": "ann"})
    happens(b, 570, "he sees the bag")


@fault("thing read", "the bag that the shot is about stands below the edge of the picture", by="visible asked")
def point_outside(b, h):
    thing(h, "bag", .9, "7a5a2a")
    b["setups"]["A"]["things"].append({"thing": "bag", "on": "ground", "x": 900, "y": 2300})
    happens(b, 570, "he sees the bag")


@fault("writing read", "she shows him a letter that nobody can read", by="visible")
def letters_too_small(b, h):
    letter(b)
    happens(b, 570, "she shows him the letter: no bus today")


@fault("thing size", "she reads a letter, and the writing is turned to us", by="visible")
def reads_the_back(b, h):
    thing(h, "letter", 2.6, text=LETTER)
    letter(b)
    happens(b, 570, "she reads the letter")


@fault("shot pace", "three things happen within half a second", by="board")
def too_much_at_once(b, h):
    b["shots"][3]["alive"] = [[494, "she stands"], [499, "a dog barks"], [504, "he drops his hat"], [560, "he looks up"], [610, "he smiles"]]


@fault("person still", "nothing happens for five seconds", by="board alive asked")
def nothing_happens(b, h):
    b["shots"][3]["alive"] = [[494, "she stands"]]


@fault("shot cut off", "his face is cut by the edge of the picture", by="asked")
def face_cut(b, h):
    b["setups"]["C"]["camera"] = [3850, 818, 2900]


@fault("shot again", "a cut to nearly the same picture", by="board")
def same_picture_again(b, h):
    b["setups"]["D"] = {**copy.deepcopy(b["setups"]["A"]), "camera": [1900, 1050, 3400]}
    b["shots"].insert(3, {**copy.deepcopy(b["shots"][3]), "stop": 520})
    b["shots"][4].update(first=520, setup="D", reason="SEE", because="closer")
    b["shots"][4].pop("move")


def in_depth(b, near=.18, far=.09, words=("ann", "ben")):
    """The last shot staged anew: one near and large, the other far behind the wall."""
    b["setups"]["D"] = {**copy.deepcopy(b["setups"]["A"]), "master": False, "heads": {"ann": near, "ben": far}, "camera": [1700, 750, 2100], "near": words[0], "far": words[1], "cut": "the lower edge cuts one at the thighs, the wall covers the other to the knees"}
    b["setups"]["D"].pop("stage")
    b["setups"]["D"]["things"] = []                            # the cup on the ground lies below this picture
    b["setups"]["D"]["people"][1].update(stands=[1765, 1275], away=2.1, in_front_of="back")
    b["shots"][3]["setup"] = "D"
    says(b, 300, "ben", "where", "beside the sign", "on his way home over the field", "he has said what he had to say")


@fault("person still", "the whole place comes back, and once more both stand in it side by side", by="board")
def stage_again(b, h):
    b["setups"]["A"].pop("stage")
    b["setups"]["A"]["camera"] = [1920, 1090, 3800]            # another camera than the one of the finished film: it is planned again


@fault("shot again", "two rows of whole people, and under both of them the same reason", by="board")
def same_reason_twice(b, h):
    new(b).update(camera=[1920, 1090, 3800], stage="every attempt needs ann and ben and the ground in one picture")


@fault("person size", "the plan says she is near, and her head is the smaller one", by="board")
def near_is_the_smaller(b, h):
    in_depth(b, words=("ben", "ann"))


@allowed("person size", "she is near and large, he is far behind the wall, and the plan says so")
def staged_in_depth(b, h):
    in_depth(b)


@allowed("person still", "the two of them stand in a row a second time, seen from farther away, and this time the row is the joke")
def row_with_its_reason(b, h):
    new(b).update(camera=[1920, 1090, 3800], stage="now they stand like two posts of the bus stop, and that is the joke")


# -------------------------------------------------------------------- in front and behind, large and small, on the ground
@fault("thing covered", "the tip of an umbrella touches his mouth by chance", by="chance")
def touches_face(b, h):
    thing(h, "umbrella", 6.85, box="-9, -1000, 9, 0", grip=-900)
    b["setups"]["A"]["things"].append({"thing": "umbrella", "on": "ground", "x": 2404, "y": 1930, "in_front_of": "ben"})


@allowed("thing covered", "the umbrella leans well beside him")
def umbrella_beside(b, h):
    touches_face(b, h)
    b["setups"]["A"]["things"][-1]["x"] = 3000


@fault("face covered", "a letter covers his face while he speaks", by="asked chance")
def covers_face(b, h):
    b["shots"][1]["things"] = [{"thing": "letter", "at": [2350, 900], "size": 210}]


@fault("person covered", "the two stand in one spot, their bodies run together", by="asked")
def bodies_in_one_spot(b, h):
    of(b, 4, "ben")["stands"] = [1330, 1905]


@allowed("light look", "a solid crate stands before his legs: nothing is seen through it, only its drawn edge is soft")
def crate_before(b, h):
    thing(h, "crate", 2.4, "9a6b3f", "-260, -300, 260, 0", -150)
    b["setups"]["A"]["things"].append({"thing": "crate", "on": "ground", "x": 2633, "y": 1990, "in_front_of": "ben"})


@allowed("thing changed", "he holds a letter and puts it into his pocket; when the first view comes back his hand is empty")
def letter_put_away(b, h):
    for shot in 1, 2:
        b["shots"][shot - 1]["things"] = [{"thing": "letter", "hand": "ben", "which": "left"}]
    b["shots"][1]["things"][0]["until"] = 100
    happens(b, 262, "he puts the letter into his pocket", 2)


@fault("clothes changed", "on one drawing of her way up the blouse has no colour: one looks through her at the wall", by="cloth")
def shirt_gone(b, h):
    f = h / "takes/ann-stands-up.json.gz"
    t = json.loads(gzip.open(f).read())
    p = t["people"]["ann"]
    d = p["drawings"][len(p["drawings"]) // 2]
    for o in d["ops"]:                                         # what the cutting library once handed back: a shred at the collar
        if o[0] == "body" and o[1] == "fill" and o[2] is None and o[4] == p["look"]["top"]["colour"]:
            x, y = map(float, re.findall(r"-?[\d.]+", d["paths"][o[3]])[:2])
            d["paths"].append(f"EM{x} {y}L{x + 9} {y}L{x} {y + 9}Z")
            o[3] = len(d["paths"]) - 1
    with gzip.open(f, "wt") as g:
        g.write(json.dumps(t))


def chart(h, name, do):
    f = h / "charts" / f"{name}.json"
    c = json.loads(f.read_text(encoding="utf-8"))
    do(c)
    f.write_text(json.dumps(c, ensure_ascii=False, indent=1), encoding="utf-8")


def _wing(c):
    [r for r in c["drawings"] if r.get("pose")][-1]["pose"]["left hand"] = {"to": ["own", .1, .3, 1.05], "shape": "relaxed", "elbow": "out out up"}


@fault("arm size", "he holds his hand before his chest, and the elbow stands out like a wing: every joint allows it, nobody does it", by="body")
def elbow_like_a_wing(b, h):
    chart(h, "ben-reads-watch", _wing)


@allowed("arm size", "the same elbow, and the chart says why")
def elbow_with_a_reason(b, h):
    chart(h, "ben-reads-watch", lambda c: (_wing(c), c.update(without={**(c.get("without") or {}), "elbow": "he plays a chicken for her"})))


@fault("hand size", "on the way of his hand the forearm points at us, and in the picture the wrist looks broken", by="body")
def hand_hooks_back(b, h):
    f = h / "takes/ben-reads-watch.json.gz"
    t = json.loads(gzip.open(f).read())
    for d in t["people"]["ben"]["drawings"][3:6]:              # the elbow lies on the other side of the wrist, as it does when an arm swings through the way we look
        e, w = d["joints"]["left elbow"], d["joints"]["left wrist"]
        d["joints"]["left elbow"] = [2 * w[0] - e[0], 2 * w[1] - e[1]]
    t.get("notes", {}).pop("seen", None)
    with gzip.open(f, "wt") as g:
        g.write(json.dumps(t))


@fault("face covered", "a sheet drifts past and is before his face for a second, between the first, the middle and the last picture", by="asked")
def sheet_before_face(b, h):
    new(b, 2)["things"] = [{"thing": "letter", "path": [[0, 1150, 900], [96, 3550, 900]], "until": 96, "because": "the wind has it"}]


@fault("light look", "a beam of light lies on him like a piece of foil, with a hard edge across face and shirt", by="patches")
def foil_of_light(b, h):
    thing(h, "beam", text=BEAM)
    b["setups"]["A"]["things"].append({"thing": "beam", "on": "ground", "x": 2600, "y": 1950, "in_front_of": "ben", "shadow": False})


@allowed("light look", "the same beam behind him")
def beam_behind(b, h):
    foil_of_light(b, h)
    q = b["setups"]["A"]["things"][-1]
    q.pop("in_front_of")
    q["behind"] = "ben"


@fault("person size", "he is half as large as before", by="asked")
def person_too_small(b, h):
    of(b, 4, "ben")["away"] = 2.


@fault("thing size", "the cup is as large as her head", by="goeson asked")
def thing_too_large(b, h):
    new(b)["things"][0]["size"] = 130


@fault("person count", "she is in the picture twice", by="visible posture_cut")
def person_twice(b, h):
    b["shots"][3]["people"].append({"who": "ann", "take": "ann-turns", "stands": [3300, 1905], "from": 9999, "lives": False})


@fault("thing touch", "the cup hangs in the air", by="asked")
def thing_in_air(b, h):
    b["shots"][3]["things"] = [{"thing": "cup", "at": [2050, 1300]}]


@fault("person moves", "he slides across the ground like a card", by="refused")
def person_pushed(b, h):
    of(b, 4, "ben")["path"] = [[60, 2633, 1905], [120, 3000, 1905]]


# -------------------------------------------------------------------- what three strangers found in a film of half a minute on 26 December 2026, and no check had
def stand(b, h, **where):
    """An umbrella stand and an umbrella, on one spot of the floor plan."""
    thing(h, "stand", 2.1, "9a7440", "-60, -240, 60, 0", -120)
    thing(h, "umbrella", 3.7, "c23a2c", "-9, -425, 9, 0", -345)
    b["lies"] = [{"thing": "stand", "spot": [.55, 4.6]}, {"thing": "umbrella", **where}]


@fault("thing covered", "an umbrella and its stand are in one place: the umbrella goes through the wall of the stand", by="asked")
def umbrella_through_stand(b, h):
    stand(b, h, spot=[.55, 4.6], up=.02)


@allowed("thing covered", "the umbrella stands in the stand: one sees what looks out of it")
def umbrella_in_stand(b, h):
    stand(b, h, **{"in": "stand"})


@fault("hand touch", "his empty hand hangs for seconds where an umbrella stands: in the picture he holds it", by="asked")
def seems_to_hold(b, h):
    thing(h, "umbrella", 3.7, "3a3a44", "-9, -425, 9, 0", -345)
    b["setups"]["A"]["things"].append({"thing": "umbrella", "on": "ground", "x": 2421, "y": 1900, "behind": "ben"})


@allowed("hand touch", "the same umbrella, with clear air between it and his hand")
def beside_his_hand(b, h):
    seems_to_hold(b, h)
    b["setups"]["A"]["things"][-1]["x"] = 2421 - 330


@fault("person changed", "she faces the other way after the cut to another view, and nobody has seen her turn", by="goeson")
def turned_with_the_cut(b, h):
    of(b, 4, "ann")["mirror"] = True


# -------------------------------------------------------------------- drawn by code of the film
def guest(b, h, arms=(), more=""):
    """Somebody whom the stage does not know. arms: (name, shoulder, elbow, wrist, are they told?). more: further lines of the drawing"""
    (h / "people").mkdir(exist_ok=True)
    say = lambda a: ", ".join(str(q) for q in a)
    rows = [(f'with c.arm("{n}", {say(p)}): ' if told else "") + f"limb(c, {say(p)})" for n, *p, told in arms]
    (h / "people/guest.py").write_text(GUEST + "".join(f"    {r}\n" for r in rows) + more, encoding="utf-8")
    (h / "cast/guest.json").write_text('{"body": {"who": "man"}}', encoding="utf-8")
    b["setups"]["A"]["people"].append({"who": "guest", "at": [3300, 700]})
    b["setups"]["A"]["heads"]["guest"] = .1
    b["people"], b["states"]["start"]["guest"] = 3, {"posture": "stands", "left hand": "empty", "right hand": "empty", "wears": "blue"}


LEFT, RIGHT = ("left", (170, 210), (270, 420), (330, 640)), ("right", (-170, 210), (-270, 420), (-330, 640))


@fault("arm loose", "an own drawing, the arm grows out of the chest, and nothing says where the arms are", by="limbs")
def own_arm_untold(b, h):
    guest(b, h, [("left", (0, 365), (170, 365), (330, 365), False)])


@fault("arm loose", "an own drawing that says where its arms are, and one begins in the middle of the chest", by="limbs")
def own_arm_from_chest(b, h):
    guest(b, h, [("left", (0, 365), (170, 365), (330, 365), True), (*RIGHT, True)])


@fault("arm size", "an own drawing with an upper arm like a stump", by="limbs")
def own_arm_stump(b, h):
    guest(b, h, [("left", (170, 210), (220, 270), (330, 640), True), (*RIGHT, True)])


@fault("arm loose", "an own drawing that names an arm and draws nothing under that name", by="limbs")
def own_arm_undrawn(b, h):
    guest(b, h, [(*LEFT, False), (*RIGHT, True)])
    f = h / "people/guest.py"
    f.write_text(f.read_text(encoding="utf-8") + f"    c.arm({', '.join(map(repr, LEFT))})\n", encoding="utf-8")


@fault("arm loose", "an own drawing that says where its arm is, and paints only the hand: the sleeve is missing", by="limbs")
def own_arm_sleeve_lost(b, h):
    guest(b, h, [(*RIGHT, True)], f"    with c.arm({', '.join(map(repr, LEFT))}): c.drawCircle(330, 640, 34, P(0xd49b74))\n")


@fault("arm loose", "an own drawing whose forearm sits beside the end of the upper arm: a step at the elbow", by="ownlimbs")
def own_arm_step(b, h):
    guest(b, h, [(*RIGHT, True)], f"    with c.arm({', '.join(map(repr, LEFT))}):\n        limb(c, (170, 210), (270, 420)); limb(c, (312, 404), (372, 624))\n")


ACROSS = ("left", (170, 210), (230, 400), (-20, 460))


@fault("arm covered", "an own drawing with a forearm across the belly, and nobody says which lies in front", by="ownlimbs")
def own_arm_across(b, h):
    guest(b, h, [(*ACROSS, True), (*RIGHT, True)])


@fault("arm covered", "an arm that is said to lie behind the back, and is painted over the belly", by="ownlimbs")
def own_arm_wrong_side(b, h):
    guest(b, h, [(*RIGHT, True)], f"    with c.arm({', '.join(map(repr, ACROSS))}, lies='behind'): limb(c, {', '.join(map(repr, ACROSS[1:]))})\n")


@allowed("arm loose", "a forearm across the belly, and the drawing says that it lies before the body")
def own_arm_before(b, h):
    guest(b, h, [(*RIGHT, True)], f"    with c.arm({', '.join(map(repr, ACROSS))}, lies='before'): limb(c, {', '.join(map(repr, ACROSS[1:]))})\n")


def own_neck(b, h, long):
    """The guest with a neck that is named: so many points of skin under the chin (a head has 226)"""
    guest(b, h, [(*LEFT, True), (*RIGHT, True)], f"    with c.neck((0, 80), (0, {113 + long})): c.drawRect([-45, 113, 45, {113 + long}], P(0xd49b74))\n")


@fault("neck size", "an own drawing with a neck nearly as long as its head", by="ownlimbs")
def own_neck_long(b, h):
    own_neck(b, h, 200)


@allowed("neck size", "the same neck, a third of a head long")
def own_neck_right(b, h):
    own_neck(b, h, 70)


@fault("arm count", "an own drawing with three arms, and nothing says so", by="limbs")
def own_three_arms(b, h):
    guest(b, h, [(*LEFT, False), (*RIGHT, False), ("third", (170, 420), (300, 500), (420, 520), False)])


@allowed("arm loose", "an own drawing, both arms at the shoulders")
def own_drawing(b, h):
    guest(b, h, [(*LEFT, True), (*RIGHT, True)])


@allowed("arm count", "a creature with four arms, each with its name")
def own_creature(b, h):
    guest(b, h, [(*LEFT, True), (*RIGHT, True), ("third", (170, 420), (300, 560), (420, 700), True), ("fourth", (-170, 420), (-300, 560), (-420, 700), True)])


# -------------------------------------------------------------------- a hand of one's own drawing, in a film whose style knows hands
def own_hand(b, h, kind="lies flat", told=True, **how):
    """The guest with a left hand drawn line by line (stylekit/handproof.py) that says what it is, and a style that says what hands of this style are like."""
    from night import gate
    from stylekit import handproof as H
    S, wrist, J = H.hand(**how)
    at = lambda p: [round(330 - .85 * float(p[0]), 1), round(655 - .85 * float(p[1]), 1)]
    colour = {255: "0xd49b74", 200: "0xa9775a", 120: "0x2b2027", 60: "0xfffaf0", 30: "0x3f6a9c"}
    shapes = [f"        c.drawPath(sk.Path.Polygon({[tuple(at(p)) for p in P]}, True), P({colour[w]}))\n" for w, P in S]
    says = f'c.hand("left", "back", (0, 1), (1, .2), kind={kind!r}, wrist={tuple(at(wrist))}, joints={ {f: [tuple(at(p)) for p in P] for f, P in J.items()} })' if told else 'c.hand("left", "back", (0, 1), (1, .2))'
    guest(b, h, [(*LEFT, True)], f"    c.arm('right')\n    {'with ' + says + ':' if told else says + chr(10) + '    if True:'}\n" + "".join(shapes))
    (h / "look").mkdir(exist_ok=True)
    (h / "look" / "hands.json").write_text(json.dumps(H.RANGES), encoding="utf-8")
    about = json.loads((h / "about.json").read_text(encoding="utf-8"))
    (h / "about.json").write_text(json.dumps({**about, "style": "look"}), encoding="utf-8")
    gate.answer(h, "guest", True, "it is what the attempt is about")


@fault("hand size", "an own drawing: the fingers are nearly twice as long as the back of the hand, close but alien", by="handform")
def own_hand_long_fingers(b, h):
    own_hand(b, h, "holds another hand", long=1.9)


@fault("hand size", "an own drawing: four sausages, no finger gets narrower", by="handform")
def own_hand_sausages(b, h):
    own_hand(b, h, narrow=1.)


@fault("hand size", "an own drawing: the fingers hang side by side like a comb", by="handform")
def own_hand_comb(b, h):
    own_hand(b, h, "rests on an edge", comb=True)


@allowed("hand size", "the same hand with fingers as long as its back, one of them apart")
def own_hand_right(b, h):
    own_hand(b, h)


@allowed("hand size", "a creature with fingers twice as long, and the shot says why")
def own_hand_of_a_ghost(b, h):
    own_hand(b, h, long=1.9)
    b["shots"][3].setdefault("meant", {})["hand guest"] = "she is a ghost, and her fingers are the first thing one sees"
    b["shots"][0].setdefault("meant", {})["hand guest"] = "she is a ghost, and her fingers are the first thing one sees"


@fault("hand look", "an own drawing: white patches of light on the knuckles", by="handform")
def own_hand_shines(b, h):
    own_hand(b, h, shine=4)


@allowed("hand look", "an own drawing: three short lines on the back of the hand")
def own_hand_lines(b, h):
    own_hand(b, h, sinews=3)


@fault("hand touch", "an own drawing: the hand is said to hold a cup, and the cup hangs beside it in the air", by="handform")
def own_hand_holds_nothing(b, h):
    from stylekit import handproof as H
    own_hand(b, h, "holds a thin thing", thing=H.CUP(115, -120))


@allowed("hand touch", "an own drawing: the cup lies between its fingers")
def own_hand_holds(b, h):
    from stylekit import handproof as H
    own_hand(b, h, "holds a thin thing", thing=H.CUP(2, -165))


@fault("hand size", "an own drawing names its hand and draws nothing under that name: nobody can measure it", by="handform")
def own_hand_undrawn(b, h):
    own_hand(b, h, told=False)

# -------------------------------------------------------------------- what the storyboard owes to whoever draws (owed.py). Asked only as long as nobody has drawn it
def undrawn(h, *takes):
    for n in takes:
        (h / "takes" / f"{n}.json.gz").unlink()


@fault("hand read", "he looks at his watch, and nobody has said what the hand does and which side of it one sees", by="handlines")
def hand_unsaid(b, h):
    undrawn(h, "ben-reads-watch")
    b["shots"][1].pop("hands")
    b["setups"]["C"].pop("hands")


@fault("hand read", "a palm that faces where the fingers point", by="handlines")
def hand_impossible(b, h):
    undrawn(h, "ben-reads-watch")
    b["shots"][1]["hands"]["ben"]["left"].update(palm="front", points="front")


@fault("person moves", "she gets up, and nobody has said where her weight is", by="keyposes")
def pose_unsaid(b, h):
    undrawn(h, "ann-stands-up")
    b["shots"][3].pop("poses")


@fault("person moves", "she sits there, seen from head to foot, and nobody has said what covers her lap", by="keyposes")
def lap_unsaid(b, h):
    undrawn(h, "ann-turns")
    b["shots"][0]["poses"]["ann"][0].pop("lap")


@fault("person moves", "he stands there, seen from head to foot, and nobody has said what his body does", by="keyposes")
def stander_unsaid(b, h):
    undrawn(h, "ben-waits")
    b["setups"]["A"].pop("poses")


@fault("clothes look", "his shirt has a collar, and nobody has said whether it stands open or is shut", by="necklines")
def neck_unsaid(b, h):
    undrawn(h, "ben-waits")
    b["states"]["start"]["ben"].pop("neck")


@fault("face look", "a new face with grey whiskers, and no picture of the time from which they are taken", by="models")
def whiskers_plain(b, h):
    undrawn(h, "ben-waits", "ben-reads-watch", "ben-looks-up")
    b["states"]["start"]["ben"].update(wears="green shirt, grey whiskers", model="plain")


@fault("light look", "a room that is still to be painted, and nobody has said where its light comes from", by="lightline")
def light_unsaid(b, h):
    for f in (h / "places").glob("stop_ben*"):
        f.unlink()
    b.pop("places")


@fault("room changed", "four shots in one place, and no plan from above", by="floorplan")
def no_floor_plan(b, h):
    for f in [*(h / "places").glob("stop_ben*"), h / "places/stop.plan.json"]:
        f.unlink()


@fault("light look", "nobody has said which head stands light before dark, and what one sees first", by="pictureplan")
def picture_unsaid(b, h):
    undrawn(h, "ben-waits", "ben-reads-watch")
    b["setups"]["C"].pop("picture")


@fault("person touch", "she embraces him, and nobody has said how firmly and who gives way", by="specials")
def embrace_unsaid(b, h):
    undrawn(h, "ben-waits")
    b["shots"][0]["because"] = "where we are: evening, and ann embraces ben"


@fault("clothes look", "he wears a straw hat, and nobody has said where its brim throws a shadow", by="garments")
def hat_unsaid(b, h):
    undrawn(h, "ben-waits", "ben-reads-watch", "ben-looks-up")
    b["states"]["start"]["ben"].update(wears="green shirt, a wide straw hat")


@fault("person look", "a crowd waits for the bus, and nobody knows who they are", by="crowd")
def crowd_unsaid(b, h):
    undrawn(h, "ben-waits")
    b["shots"][0]["because"] = "where we are: evening, a crowd waits for the bus"


@fault("person moves", "her face changes on picture 90 and after that on picture 40", by="clocks")
def clock_backwards(b, h):
    of(b, 1, "ann")["changes"] = [[90, {"brow": "worried"}], [40, {"look": [1, 0]}]]


@fault("thing moves", "the cup is on the other side of the picture after two drawings", by="clocks")
def glide_of_two(b, h):
    b["setups"]["A"]["things"][0].update(path=[[20, 620, 1960, 0], [22, 1900, 1960, 0]], because="the wind")


@allowed("thing moves", "somebody has thrown it")
def cup_thrown(b, h):
    glide_of_two(b, h)
    b["setups"]["A"]["things"][0].update(begins="thrown", because="a boy behind the wall has thrown it")


@fault("writing read", "a title that is there for half a second", by="clocks")
def title_flash(b, h):
    thing(h, "title-card", 1.1, text=LETTER)
    b["shots"][3]["things"] = [{"thing": "title-card", "x": 1900, "y": 900, "from": 20, "until": 32, "because": "the title of the film"}]
