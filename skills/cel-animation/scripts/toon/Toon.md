# The cartoon look: people, places and letters with a brush

Read when a film should look like a painted cartoon of 1950: large heads and three fingers, a brush line that swells, places in gouache, lettering by hand, perhaps a real clip on a drawn television. Your own code draws all this: in step 3 (people) and step 6 (places) of `SKILL.md` go by this page. Storyboards, charts, camera, speech, light, sound and checks stay as they are, and so do their pages: who holds what, `systems/2-state.md`; scale, ledges, light, `systems/5-place-and-light.md`; faces and voices, `systems/6-acting-and-voice.md`; every field of a shot, `scripts/night/Night.md`. Programs: `scripts/toon/`.

Contents: [colours](#the-colours-of-the-film) · [**people**](#people-whom-your-film-draws-itself) · [three files](#three-files) · [the code](#the-code) · [try a drawing](#try-a-drawing-before-the-film-needs-it) · [hands](#hands) · [what the code is told](#what-the-code-is-told) · [how tall](#how-tall) · [what is different](#what-is-different) · [squash](#squash-stretch-smears) · [**places**](#places-in-gouache) · [**things**](#things-and-who-holds-them) · [**letters**](#letters-and-titles) · [**clips**](#real-clips-on-a-drawn-screen) · [what it cannot do](#what-it-cannot-do)

## The colours of the film

Everything here is painted with the pen of the drawing kit (`assets/kit/pen.py`, also `toon.pen`). It knows colours by name. What the names mean you write into `look.json`, in the folder of the film:

```
{"like": "cartoon", "paint": {"skin": "f1c5a2", "Ann": {"coat": "3d4a63", "scarf": "c8412f"}, "the shop": {"counter": "a5693f"}}}
```

`cartoon` is the look to begin with: clear colours, a brush line that swells, a light plum shadow. Its 32 names (`skin`, `white`, `wool`, `wood`, `wall`, `night` ...), `ink` and `shadow` stand in `assets/kit/style.py`. Give them other values, or write down a new name and use it at once: `pen.wash(c, shape, "coat")`. All words of the file: `assets/kit/README.md`, "Change the look".

**A few colours do not come from the look:** `light`, `shade`, `halo`, `line`, `cloud` and the plants of `toon/gouache.py` have fixed ones. Give them yours in every call: `light(c, shape, "lamp")`.

`"paper": 1` in `about.json` lays the tooth of one sheet over every finished picture, 0.5 half as strong.

## People whom your film draws itself

The wardrobe of this plugin dresses true bodies. For a cartoon with a large head, three fingers and a nose like a potato the cast file says `"by": "tom"`: now the code in `people/tom.py` draws this person, with any brush, on the bones of the stage.

### Three files

1. `cast/tom.json`: who draws, on which body, and words that only your code knows (`state`).

   ```json
   {"by": "tom", "body": {"sex": "m", "age": 7, "height": 1.70, "drawn_from": 1.22}, "state": {"hat": "on"}}
   ```

   `drawn_from`: the proportions of somebody of that height, enlarged as a whole. A child of seven, 1.22 m, drawn 1.70 m high, is the body of most cartoon grown-ups. Several people may have the same `by`, with other words.
2. `people/tom.py`: the code. A whole person stands below.
3. The charts, as always: `chart.py new pose tom-stands tom FILM`, then `make`, then `large`, and look.

A storyboard changes the words of `state` like a face, in the row of the person: `"state": {"hat": "off"}` for a shot, `"changes": [[24, {"hat": "off"}]]` on a picture. A word the code does not know is refused, with the list of those it knows. A `state` beside `"setup"` belongs to the place, and what the place does not know is ignored in silence.

### The code

Begin with this person: the body in shirt and trousers comes with `toon/figure.py`, the head is yours.

```python
# people/tom.py
import math

from pen import Shape, ell, ink, inside, tone, wash
from toon import figure, hands
from toon.figure import furniture                              # paints the seats and tables of a chart
from toon.hands import grip                                    # where the drawn hand holds something

FINGERS = 3


def parts(rig, seed):
    hand = lambda c, side: hands.hand(c, rig, side, seed=seed)
    return figure.plain(rig, seed, "wool", "wool2", "wood2", hand)      # shirt, trousers, shoes


def neck(rig):
    return figure.neck(rig)


def head(c, turn, nod, s, seed, hat="on"):
    a, b, m = math.radians(turn), math.radians(nod), s["mouth"]
    x, y = 30 * math.sin(a), 24 * math.sin(b)                  # the face slides round the ball
    ball = ell(0, 0, 41, 50, 2)
    wash(c, ball, "skin")
    with inside(c, ball):
        wash(c, "-60,30! -20,40 20,30 38,-20 60,-40! 60,60! -60,60! z", tone("skin", -1))
        for side in (-1, 1):
            brow = s["near" if side * turn <= 0 else "far"]    # near: the one on our side
            e, up = x + 14 * side * math.cos(a), 10 - 10 * min(1, max(-.25, s["lids"]))      # 10 as drawn, 0 shut, 12.5 wide open
            low = up * (1 - .6 * s["squint"])                  # the lower lid comes up
            eye = ell(e, y - 8 + (low - up) / 2, 8, (low + up) / 2 + .5)
            wash(c, eye, "white")
            with inside(c, eye):
                wash(c, ell(e + 3 * s["look"][0], y - 8 + 4 * s["look"][1], 3, 4), "ink")
            ink(c, eye, 1.6, seed=seed + side)
            ink(c, Shape([(e - side * 8 + side * i * 8, y - 24 + brow[i][1] / 2.25) for i in range(3)]), 4, seed=seed + 5 + side)
        w, top, low = 17 * m["width"], y + 25 - m["up"] / 2.25, y + 25 + m["low"] / 2.25
        lips = Shape([(x - w, y + 25 - 5 * s["smile"]), (x, top), (x + w, y + 25 - 5 * s["smile"]), (x, low + 5 * s["smile"])], [1, 0, 1, 0], True)
        wash(c, lips, "5a2026")
        ink(c, lips, 2.4, seed=seed + 8)
    ink(c, ball, 3, seed=seed)
    ink(c, f"{x * 1.3 - 4},{y + 2} {x * 1.3 + 9},{y + 9} {x * 1.3 - 4},{y + 14}", 3, seed=seed + 9)
    if hat == "on":
        brim = "-50,-22! -20,-31 20,-31 52,-20! 44,-32 34,-36! 30,-74 -26,-78 -34,-38! -46,-34 z"
        wash(c, brim, "wool2")
        ink(c, brim, 3, seed=seed + 10)
```

| Function | |
|---|---|
| `parts(rig)` | needed. `[(name, draw), ...]`, the whole person from the back to the front. Names: `body`, `legL`, `legR`, `armL`, `armR`, `head`. `draw(c)` paints on a canvas with the calls of skia, in the points of the rig. The arms must be parts of their own: they are laid over tables and held things. The part `head` says where your head lies. `plain` knows it: under a hand at the face, over all other arms. Without it: right over the last `body` |
| `head(c, turn, nod)` | needed. The head alone, upright, round (0, 0), in head units: 100 from crown to chin. Painted anew for every face and every sound. `turn` and `nod` are final, the share of the body and that of the face together. Never add `s["turn"]` or `s["nod"]`: the face would count twice |
| `neck(rig)` | where the head sits: `at` (its middle), `turn`, `nod`, `tilt` in degrees, `k` points for one head unit. Without it: on the neck of the body |
| `grip(rig, side)` | where the drawn hand `"L"` or `"R"` holds something. Without it: the grip of the body |
| `furniture(c, things)` | the seats and tables of a chart, from the back to the front. Each has a `colour` and `faces`: `[x, y, x, y, ...]` and the light on it, -1 to 1. Without it: clean boxes |
| `shadow(c, spots, size, colour)` | what lies under the feet. Without it: a flat patch |
| `STANDS`, `HEAD`, `FINGERS` | numbers: how tall (see below), how much of the body the drawn head is (.245), how many fingers without the thumb, for the swarm |

**Clothes of your own:** a file in the folder of the film, for example `clothes.py`, not in `people/`: the kit has a module of that name, and Python would take that one. Its first line is `from toon.figure import *`; then copy `plain`, `Tube` and `Shirt` into it, change them, and let `parts` call your `plain`. Each garment is a `Part`: `coat` is paint, `line` the brush, `seen` a line that is cut where a nearer form hides it, `fold` a fold. The top of `figure.py` says what each tool does. A thick collar lies over the shoulder, so cut its outline out of the sleeve; but ask `crosses(limb, collar)` first, or its ribs lie across an arm that is raised before the neck. A helper must not be called like a file in `assets/kit` (`figure.py`, `hands.py`, `people.py` ...), nor lie in `people/`.

**Nothing may boil.** Every small irregularity comes from `seed` or `rig.seed`, one number for each person, never from the time or `random()`. Otherwise all lines tremble.

### Try a drawing before the film needs it

Your person in seventeen poses of the stage (standing, sitting, thinking, pointing, both hands up, four drawings of a walk), and the head with every mouth, every brow and from all sides:

```
python3 scripts/toon/toon.py sheet FILM/out/tom.png FILM tom
python3 scripts/toon/toon.py sheet FILM/out/tom-faces.png FILM tom faces hat=off
```

**Look at both after each change of your code,** and look at them large. A figure that is right in three poses is wrong in the fourth. The bones of the poses, with their names: `toon.py sheet OUT.png bench`.

A program of your own starts like this, SKILL being the folder of this skill: `PYTHONPATH=SKILL/scripts FILM/.venv/bin/python try.py`. In it `toon.rig.load()` gives all these poses, and `r.around(90)` one of them from another side. More poses, in the words of a chart: `from toon.make_bench import poses`. Many drawings on one sheet: `toon/sheet.py`. A program that loads `toon.pen` waits by itself for a place on the computer. One that paints nothing may go past: `TOON_NOW=1 python3 ...`

### Hands

`toon/hands.py` draws a large cartoon hand, three fingers and a thumb. The finger joints of the stage tell it which side we see, how far each finger is bent, and what lies in front of what. In `parts` you call it like this:

```python
def stick(c):
    with hands.in_hand(c, rig, "R"):                          # (0, 0) is the middle of the grip, 1 a head unit, up the working end of the thing
        pen.form(c, pen.box(-2, -40, 4, 80), "wood", 1.4)

hands.hand(c, rig, "L")                                       # a bare hand from the wrist on. "L": the person's own left
hands.hand(c, rig, "L", kind="glove")                         # a cotton glove with a rolled cuff
hands.hand(c, rig, "R", holds=stick)                          # the stick lies between the fingers and the thumb
```

**One skin.** Hands, throat and the head above paint `skin`. Somebody with another skin gets a colour name of their own in `look.json`, `annskin`: in `head()`, as `kind="annskin"` for the hands, and for the throat in your copy of `Shirt`. A number instead of a name gives a white hand.

`hands.wrist(rig, "R")` says where a sleeve ends, how wide, and which of the two is painted first. The words of a pose in the chart make the shapes: `"shape"`: `fist`, `point`, `spread`, `flat`, `cup`, `pinch`, or `"hold"`: how thick the thing is, in metres, best up to 0.04. All shapes on one sheet: `toon.py sheet OUT.png hands`.

### What the code is told

`parts`, `head`, `neck` and `grip` get each word of this table that they ask for. `furniture` and `shadow` get only what stands in brackets above.

| Name | |
|---|---|
| `rig` | the posed body: `rig.see(rig.P["wrist.R"])` is a joint in the picture, `rig.far(...)` how far away, `rig.turn("head")` how a bone is turned, `rig.k` points for one head unit. All of it: the top of `rig.py` |
| `s` | the face, as in `night/face.py`: `mouth` (`width` 1 is a mouth at rest; `up`, `low` how far the lips open; `jaw`, `teeth`, `below`, `tongue`), `near` and `far` (the brow on our side and the other one: inner end, middle, outer end, each towards the nose and down), `look`, `smile`, `lids` (0 as drawn, 1 shut, -0.25 wide open), `squint` (0 to 1: the lower lids come up). Lengths are millimetres of a real head: divided by 2.25 they are head units. Only `head` gets the face of the moment, `parts` always the one at rest |
| `seed`, `who` | the number of this person, the name of the cast file |
| `mirror` | for `parts` and `head`: True when a storyboard lays the person the other way round. Then turn back what can be read |
| `hat`, ... | every word of `state` |

### How tall

`height` in the cast file is the height one sees, from the floor to the drawn crown. A large head on the same neck stands higher than the real one, so the body is built smaller. `STANDS = .835, 1.08` says how high chin and crown are over the floor, in heights of the body. `chart.py make` measures it and tells you what to write if it is not true. Hair and hats come on top.

So nothing changes in the places: `HEAD` stays the head of a real grown-up, 23 cm, and tables and doors have real sizes. With `HEAD = 230` a metre is 1000 points, and the crown of this Tom lies 1700 points over his feet, his chin 1310: a hand that goes to his face or his hat needs these heights. Only in `"heads"` of a set-up and in `{"on": "tom", "head": 0.3}` the head is the one that is drawn.

### What is different

| | |
|---|---|
| `chart.py test`, `make` | the same drawing in both: there is no grey figure. A take keeps the bones and nothing painted, so a better brush shows at once in the whole film. **But it also keeps where head and hand are.** After a change of `neck`, `grip`, `STANDS` or `HEAD` in your file run `chart.py make` again for all charts, bends last. Else camera and held things go by the old ones |
| `chart.py take` | the bones alone, without strip and clip, in seconds. For the film that is a whole take: it paints every drawing itself |
| a bend | body and arms are painted once and carried along, the head nods with a drawing of its own |
| `traced.py`, quiet shade | do not run for these people: they mend the ink of the plugin |
| if your code stops | one sentence gives the file and the line. Somebody at work on that file while you print is the usual reason |

**A shirt that comes apart in one pose of two hundred** is not seen on a sheet of small pictures. `python3 scripts/toon/one_piece.py FILM tom --show OUT.png` asks every drawing of every take: is the person one piece, is there paint wherever the backbone is, does the outline run on, is there a line in the air? Run it after every change of your code, before you print.

**The stage does not know your large head.** It leads an arm close past the head of the body, and in your drawing the sleeve lies across the eyes. `chart.py test` and `make` say by themselves on which pictures, and how far the elbow or the hand must go outwards. If it is meant, say why in the chart: `"without": {"head": "..."}`. All takes at once, without painting: `one_piece.py FILM tom --bones`.

**A hand that turns over for two pictures** is seen in the film and not on the strip. `python3 scripts/toon/handcheck.py FILM` reads the bones of all takes and asks: does a palm flicker, does a hand or an elbow leap, is a wrist bent too far, does a forearm point at us, do two arms change places, does a hand lie on the nose? Each answer names the picture and what the chart says there. It is a question: look at the drawing before you change the chart.

### Squash, stretch, smears

A body on bones moves correctly and stiffly. `"rubber": 1` in the cast file makes it one of rubber. 0, or nothing, is off, and not a hair changes. `0.3` is a person whom one must still know, 7 percent at most. `1` goes from 0.8 to 1.25 times its height, and the egg of a head comes a little late.

It comes from the movement, a chart need not say it. The body is longer along its way when it is fast, pressed together when it lands or stops short, swings over once and is still. The feet stay where they are, and so does a hand that touches something (`contacts` in the chart): its arm gives way, but never gets narrower than 70 percent. A held drawing is as you drew it. A thing stays in its hand. A hand or a thing in a hand that goes further than one and a half times its own length from one drawing to the next gets a smear: dry strokes along its arc, for one picture, never on two drawings in a row.

| in a chart, if you know better | |
|---|---|
| `"rubber": {"12": 0.85, "15": 1.1}` | On the drawings that begin on these pictures the body is so many times as tall. The spring goes on from there |
| `"rubber": 0` | Not in this movement. `0.5`: half as much as the cast file says |
| `"smear": "off"` or `{"8": "R"}` | No smears, or exactly this drawing and this hand (`L`, `R`, `LR`) |

`chart.py test`, `make` and `large` show it as the film prints it. Takes that exist have it too. People whom the plugin draws itself do not.

## Places in gouache

`toon/gouache.py` paints places with opaque colour: broad flat shapes, dry edges, light as a shape. No gradient, no blur, nothing parallel.

```python
# places/station.py
from toon.gouache import *
SIZE, HEAD, EYE = (3840, 2160), 230, 600
LAYERS = [("wall", 1.6), ("floor", 1.)]
LEDGES = {"floor": ["floor", [0, 3840], [1700, 2120]]}        # where things stand: layer, from x to x, from y to y

@painted                                                      # painted once, kept in FILM/out/paint
def wall(c, state):
    flat(c, box(-40, -40, 3920, 1560), "wall2", to="roof", way=70)
    light(c, "900,1500! 1300,200! 1900,180! 2500,1500! z", a=.8)

@painted(knows={"night": 0})                                  # painted once more for each value of "night" in a shot
def floor(c, state):
    flat(c, box(-40, 1500, 3920, 700), "night2" if state["night"] else "wood2", seed=2)
```

People stand on 1950 (`"stands": [1500, 1950]`). `LIGHT`, the usual scale and what else a place may say: page 5. A place that is longer than 3840 needs `@painted(size=SIZE)`, else the rest of the layer stays empty.

| | |
|---|---|
| shapes | `flat` a coat of paint, `stroke` one pull of the brush, `line` a thin line that breaks off, `boards`, `bricks`, `plane` for slanting walls, `hole` for a window |
| over it | `drybrush`, `scumble`, `rework`, `speckle` |
| light | `light` and `shade` as painted shapes, `halo` for a lamp |
| one room in two lights | `C = paints(table)` mixes every colour for the light it lies in, `level(n)` sets it (0 shade, 2 the lamp), `lamplight` paints the room once more inside a shape, `dim` lets the lamp go out |
| outside | `sky`, `cloud`, `foliage`, `blades`, `tuft`, `palm` |
| cloth, paper, light: `from toon.cloth import *` | `drape`, `folds`, `swag` for curtains, `strip` for paper that falls and rolls, `veined` wood, `chalk`, `drips`, `glow` for a lamp on a large dark wall, `rays_in` and `dust_in` for the beam of a projector |

All of them on two sheets: `toon.py sheet OUT.png gouache`, `cloth`. A door that opens, a lamp that flickers: `ACTS`, at the top of `night/acts.py`. How a background is built, in four steps: the top of the file.
**Put everything that stands still into `@painted` layers.** A layer takes some seconds, once, and a fraction of a second after that. Outside of them every stroke is painted again for every picture of the film. A board is painted anew when its file, a helper it imports, or a colour that is named there has changed.
`DRAFT=.4` in front of a command paints small boards for a quick look. A strip that was printed like that is printed anew without it.

## Things, and who holds them

`toon/brush.py` is for what people hold, use or push. Always in this order: `coat` (paint that misses the line here and there), `grain` for wood, `dark` and `lit` (one shape with a hard edge in the second colour), then `edge`, the contour: thin towards the light, thick away from it, and it lets go for a moment. `dry` is one pull of a dry brush, `scribble` handwriting that nobody needs to read. All strokes on one sheet: `toon.py sheet OUT.png brush`.

A hat that comes off is a thing from that picture on. Move the three lines of the hat from `head()` into a helper in the folder of the film: `hats.py`, first line `from pen import ink, wash`, with `def paint_hat(c, seed)`. Then both draw the same one:

```python
# things/hat.py
from hats import paint_hat
from toon.brush import *
HEADS = .97                                                   # needed: its height in the story, 1 = 23 cm. Tom's head is 1.68 high, his hat .58 of it

def draw(c, state):
    paint_hat(c, 3)
    frame(c, -50, -78, 52, -20)                               # an invisible box, the same in every state: from it comes the size
    held(c, 0, -24)                                           # here a hand takes it
```

In the storyboard, both on picture 24: `"changes": [[24, {"hat": "off"}]]` in the row of Tom, and `{"thing": "hat", "held": [[24, "tom right"]]}` in `things`.

**Two ways to hold something.** What is taken, given or set down is a thing with `held` (page 2). It lies behind the whole arm, stands upright (`"turns": true`: it turns with the forearm), and your code is not told of it. What stays in one hand your code can draw with `holds=`, between fingers and thumb. A word of `state` tells it when.

Before you print: `python3 scripts/toon/thingsheet.py FILM --used` shows every thing in every state that the storyboards ask for. It finds a missing `HEADS`, a thing that changes its size, and a word of `state` that the drawing never reads.

## Letters and titles

`toon/letters.py` writes with the same brush. Every letter has three forms, so two of the same never stand side by side, and the white between them is measured.

```python
from toon.letters import block, fit, title, write
title(c, "The Last Tram", 960, 300, 150, align="center")           # theatrical letters with a drop side: x, base line, height of a capital
write(c, "TEA ROOM", 960, 520, 120, "paper", align="center")       # one line, as a sign painter writes it
write(c, "back at five", 300, 680, 60, hand="note")                # quick handwriting
block(c, text, 300, 800, 58, 1200)                                 # many words, broken into lines 1200 wide
h, lines = fit("Tea room. Back at five", 820, 150, lines=1)        # how large may it be on a board of 820 x 150?
```

`toon.py sheet OUT.png letters` shows every letter there is: English, figures, the usual signs. Another sign is refused.
A title card is a place with letters in it, and a shot like all others. Look at it on a phone, and hold it until you have read the words twice.

## Real clips on a drawn screen

`toon/screen.py` lays a film file into a television, a cinema, a monitor or a photograph on a wall. What stands before the screen stays before it, and the camera may move. The file of the place says where the screen is:

```
SCREEN = (620, 410, 1500, 380, 1510, 1010, 640, 1000)         # upper left, upper right, lower right, lower left, in points of the painting
SCREEN_LAYER = "wall"                                         # the layer in which it is painted
```

**Every shot that shows the screen says what runs on it:** `"clip": {"clip": "clips/landing.mp4", "look": "tv", "start": 20}` (or `projector`, `paper`, `plain`). `start` is the picture of the shot on which it begins. After a cut the clip begins anew, unless you add `"clip_from": 3.5` beside `look`: the second from which it goes on. The film machine lays it in whenever it prints the shot; `frame` and `sheet` show the painted screen.

Several clips on one screen: `"clip": {"clip": "a.mp4@20+a.mp4@92+b.mp4:36@132", "look": "tv"}` shows a on picture 20 of the shot and again on 92, then b from its own picture 36. A photograph on a wall: `"look": "paper"` with `"screen"` (its four corners) and `"layer"`; it casts a hard shadow. For a try by hand, single pictures, or a strip from another program: `screen.py --help`. What is laid in by hand is gone when the shot is printed again.

## What it cannot do

- `night.py gate` tries faces on held drawings, not on these heads. The sheet of faces above takes its place.
- A bend nods and leans. It does not turn the head to the side: for that, give the face a `turn`, or draw a movement. Hands stay as they are drawn.
- `one_piece.py` knows torn from whole, not good from bad, and its limits come from one film. A real hole of 5 units beside a collar passed there. Look at `chart.py large`, at every hand and every collar.
- `figure.py` brings a shirt, trousers and shoes. A coat, a skirt, hair: your own `Part`.
- Letters: no ä, é, ñ yet. Their strokes have to be written into the table of `letters.py`.
- Gouache is for what stands still. A tree that sways is painted in several boards that turn, or drawn as a thing.
- A clip brings only its picture. Put its sound track into `FILM/sounds` and write it into the storyboard like any other noise.
