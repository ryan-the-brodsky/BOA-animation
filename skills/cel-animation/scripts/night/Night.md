# The film machine and the person tool

One table says for every shot: which place, which drawings, where the camera is, what the faces do. The machine makes pictures, sheets, clips and the film from it. There are two kinds of people: a **held drawing**, of which only the face acts, and a **take**, a row of different drawings made from a timing chart (`systems/4-movement.md`), which the machine plays picture by picture.

**Do not write the table by hand.** `scripts/board.py film FILM` makes it from the storyboards (`systems/1-cut.md`). This page explains the fields, which are the same in both.

Contents: [try it](#try-it) · [a film is a folder](#a-film-is-a-folder) · [the table](#the-table) · [people who move](#people-who-move) · [a face](#a-face) · [draw a person](#draw-a-person) · [draw a place and a thing](#draw-a-place-and-a-thing) · [the checks](#the-checks) · [what it cannot do](#what-it-cannot-do)

## Try it

Needed: Python 3.12 or newer with `numpy` and `skia-python`, and `ffmpeg` with `ffprobe`. The cloudy paint of the drawing kit needs `opencv-python-headless` too. FILM is the folder that `start.py film` made. **The example to look at and to copy from is `assets/example-film`:** two people, one bus stop, four shots, 27 seconds. (`scripts/test-film` belongs to the self test. Its table of shots shows every field, but its two people are drawn in an old way: take nothing from their drawing.)

```
python3 scripts/night/night.py sheet FILM          one picture for each shot: the film at one glance
python3 scripts/night/night.py frame FILM 05 40    one picture, large
python3 scripts/night/night.py clip  FILM 04 06    three shots with sound, half size
python3 scripts/night/night.py check FILM          what is usually wrong, with shot and picture number: at most five unusual things first, then one line for each kind
python3 scripts/night/night.py moves FILM          every movement of the printed film: drawn or only pushed, does it come to rest
python3 scripts/night/night.py hear  FILM          the sound, measured: dead pauses, blows, distance, what one sees and does not hear
python3 scripts/night/night.py gate  FILM ann      21 faces of one drawing, and its faults
python3 scripts/night/night.py print FILM          every shot that has changed, then the film
```

Then change one number in a storyboard, for example `"smile": 0.8`, run `board.py film FILM` and print again. Only that shot is made anew. A film of seventeen seconds took about 20 seconds in full size on a free laptop, with 500 MB of memory; every shot that is printed costs about two seconds more, for the start of its own program.

**A long print.** `print FILM` looks first and says how many shots are old, then after each one why it was printed (`never printed`, `its row: camera`, `things/cup.py`) and how long the rest will take. `--why` says only what is old and prints nothing. `print FILM 03 04` or `--shots 03 04` looks at these alone. Every shot gets a program of its own, because a program gives its memory back only when it ends: two shots in one grew to 1.5 GB. `--hands 2` paints two shots at once, and the same command in a second window helps as well: whoever paints a shot has claimed it, so nobody paints it twice. With less than 1.5 GB of free disk or 0.7 GB of free memory no new shot begins (`--room`, `--memory`). It goes on by itself when there is room, and gives up after half an hour (`--patience`, in minutes). Ctrl-C finishes the shots at work, a second one ends at once, and the same command goes on where it stopped. A file that is saved while its shot is being painted has the shot painted once more. Sounds and notes are not in a picture, so they print nothing.

**The join** comes by itself after a print of the whole film, or with `join FILM`, for example after a new recording. `--sound FILE.wav` takes your own mix in place of the sound of the storyboards. It refuses a strip that is missing, half written, shorter than its shot or packed in another way, and a mix of another length. The film of before stays where it is until the new one is finished and counted. An old strip stops it, and so does a table that is older than a storyboard or a fault in the studio line, until you say why it goes on: `--anyway "the client wants to hear it tonight"`. Grey stand-ins and line tests are only named, for a film should be seen early; with `--final` they stop it. At the end it puts every cut on a sheet beside the film (`TITLE_1920-cuts.jpg`), the last picture of a shot beside the first of the next. Look at every pair: what was left behind, who jumped? It takes 40 seconds for 56 cuts. The code of both is `press.py` and `film.py`, the test `selftest_press.py`.

**The first hour of your own film:** write the storyboards of all scenes before anything is drawn. Every person, place and thing without a drawing gets a grey stand-in in the right size, every line without a recording gets a mumbling voice. Print it, watch it, move shots about. A drawing takes the place of its stand-in as soon as its file is there. The grey place is 3840 x 2160 in the usual scale (systems/5-place-and-light.md): heads 230 high, feet on 1950, and it has two ledges, `floor` and `table` (a sideboard at the wall). A `take` that is not made yet is played by a grey figure that stands, sits or lies, as the storyboard says.

## A film is a folder

```
about.json         title, voices, beds, marks: what is true for the whole film. Also mode, modes, checkers, approved, screening: for those who work on it, not for film.json
boards/            one storyboard for each scene. board.py makes film.json from them
film.json          the table. It knows from which storyboards it was made: if one of them is newer, the film machine says so
cast/ann.json      how somebody looks who moves: body, hair, clothes, colours. Or `"by"`: your own code draws this person on the same body (scripts/toon/Toon.md)
charts/            timing charts
stage/             furniture that several takes share
takes/             the drawings of a movement, made by chart.py
people/ann.py      a drawing in code, or ann.png with ann.json
places/kitchen.py  a place in layers, or kitchen.json with one PNG for each layer
things/cup.py      a thing, or cup.png with cup.json
sounds/            recordings (any format), and code.py with sounds made by code
*.py               your own helpers for the drawings, for example the head of a person that several drawings share
look.json          what the colour names of the drawing kit mean in this film, and how its line looks (assets/kit/README.md, "Change the look")
approved.json      who has said yes to which drawing. The program writes it
out/               everything that is made. Delete it whenever you like
```

The code may use the drawing kit: `from pen import *` works, because `assets/kit` is on the path. Do not give your helpers a name that a file of the kit has.

## The table

All places are **points of the painting of the place**, for example 3840 x 2160. Somebody who stands at x 1250 stands there in the wide shot and in the close-up. Only the camera is somewhere else. That is why nobody jumps at a cut.

This is a whole film:

```json
{
 "title": "Tea",
 "voices": {"ann": {"pitch": 190}},
 "marks": {"kitchen": {"ann": [1500, 820]}},
 "shots": [
  {"shot": "01", "place": "kitchen", "frames": 48, "camera": [1920, 1080, 3700], "to": [1800, 1040, 3200],
   "people": [{"who": "ann", "face": {"look": [1, 0.3]}}],
   "things": [{"thing": "cup", "on": "table", "x": 2050}]},
  {"shot": "02", "place": "kitchen", "frames": 60, "camera": {"on": "ann", "head": 0.42},
   "people": [{"who": "ann", "face": {"brow": "worried"}, "changes": [[34, {"brow": "rest", "smile": 0.7}]]}],
   "says": [{"who": "ann", "says": "Is it still warm?", "at": 6}]}
 ]
}
```

**The film** (you write this into `about.json`, `board.py film` copies it): `title`, `frame` (usual [1920, 1080]; [1280, 720] prints faster), `fps` (24), `voices` (a mumbling voice for each person: `pitch`, `speed`, `loud`), `marks` (where people stand in each place: the middle of the head), `rooms` (the tone of each place: `{"kitchen": "kitchen", "stop": "street night"}`; what is not named gets the one that its name says, or a quiet room; the close-up of a thing gets the tone of the room it lies in, with `"none"` it makes a hole in the middle of the scene), `beds` (a sound under several shots, for example a clock: `sound`, `how`, `from` and `to` as names of shots, `loud`, `pan`, `fade` in seconds), `loudness` (of the voices, or of the whole film if nobody speaks, usual -20 LUFS), `paper` (1: the tooth of a painted sheet over every finished picture, 0.5: half as strong), `shots`. `made_of` is written by `board.py film`: fingerprints of the storyboards, so that `print` notices an old table.

**A shot:**

| Field | What it says |
|---|---|
| `shot`, `place`, `frames` | needed. Names stay, also when a shot is put between two others |
| `camera` | needed. [x, y, width] in the painting, or `{"on": "ann", "head": 0.42, "x": 0.5, "y": 0.42}`: her head is 42 per cent of the height of the picture and lies there. `"on": ["ann", "ben"]` takes the middle between both |
| `to`, `ease` | where the camera ends, and between which two frames it travels. `"follow": "ann"` instead of `to`: the camera goes with Ann, as fast as she does. Near layers move more than far ones |
| `depth`, `blur` | how much the layers slide (1), how soft the background gets in a close-up (1; in gouache, and in every film with the cartoon look, 0). Softness helps where thin ink lines crowd a face, and it harms strokes of a brush: behind a drawn head they look like a photograph then |
| `state` | states of the place, for example `{"flour": true}` |
| `heat` | how warm the scene is: `"quiet"`, `"talk"`, `"tense"`, `"wild"` (`scripts/heat.py`). It says how long nothing may move. `board.py` writes it from the scene |
| `wind`, `still` | painted places live by themselves (`scripts/places/Places.md`). `"wind": 0` to 1 says how strong the gusts get, `"still": true` stops everything but rain and snow. Both also work inside `state` |
| `people`, `things`, `effects` | see below |
| `light` | changes the light of the place for this shot |
| `clip` | a real film on the drawn screen of the place: `{"clip": "clips/landing.mp4", "look": "tv", "start": 20}`, with the words of `toon/screen.py`. It is laid in whenever the shot is printed, and into every single picture of `frame` and `sheet`. What happens in the clip, and on which picture, can stand beside it, so that noises and hits come along: `references/more-sound.md` |
| `says` | `who`, `says`, `at` (frame), `file` (a recording in `sounds`; with a `words.json` beside it, as `scripts/recordings.py cut` writes it, the lips follow every single word and are still with the last one), `loud`, `pan`, `near` (true: no distance. Otherwise a speaker whose head is smaller than a sixth of the picture is softer and duller) |
| `sounds` | `sound`, `how`, `at` (the picture of the contact, or a list of them), `for` (how many pictures, if it lasts), `loud` (1 is usual), `pan` (-1 left, 1 right), `hit` (true: a blow that matters, 7 dB over the voices; `hit`, `explosion`, something heavy that falls and a window that breaks are that by themselves, false switches it off). They may run over the cut. Names and words: `soundkit.py list` |
| `music` | `music` (the mood), `at`, `for`, `hits` (counted from its own beginning; `[48, "hush"]` says what happens there), `leave` (ring, fade, stop), `how`, `loud`. It may run over cuts. For a cartoon twelve moods with an orchestra and one tune, the film's own in `sounds/theme.json`: `soundkit.py list`. A recording `sounds/music/NAME.wav` is asked for by its name, like a mood; `players.py` makes such recordings from written notes, with real instruments |
| `gone` | who or what has left: `["ben"]`. Then the checks do not miss them |
| `meant` | a warning that is meant so, with the reason: `{"still": "the silence is the joke"}` |
| `note` | for people |

**A person:** `who`, `drawing` (if the file has another name), `at` (if not on the mark), `face`, `changes` ([[frame, face], ...]), `state` (states of the drawing, for example `{"hands": "up"}`; they may change over time too), `mirror`, `blinks` (true, false or a list of frames), `in_front_of` (a layer), `away` (1 is the usual distance, 2 is twice as far and half as large), `light`. Leave out `size`: it follows from the place. That is how two people always fit together. Who lies in front of whom? The order in the table decides, not `away`: the last one lies on top. In a storyboard the people of the set-up come first, then those of the shot.

**A person who moves:** `take`, `from`, `stands` instead of `drawing` and `at`. See [people who move](#people-who-move).

**A thing:** `thing`, `name` (if there are two of a kind), then where it is:
`"on": "table", "spot": [2.6, 1.75]` stands on the table, with its shadow, in metres on the floor plan: the same spot in every painting and as large as things are there. `"spot"` with `"up": 0.5` and no `on`: so high over the floor, it hangs on a chair; behind whoever stands nearer to us. The cup before the hat, the hat before the sleeve: what covers what follows from the metres. Say it once for the scene, in `"lies"` (`scripts/lies.py`). In a painting without a plan: `"x": 2050`. (`kept` is written by the program: this row came from `"lies"`.) `"hand": "ann"` lies in her hand (from a take: `"which": "left"`, and `"turns": true` if it turns with the forearm: long things, a match, a pen, a stick, do so by themselves, `false` stops them; it follows the hand into the next take, goes behind the body with it, and lies under the fingers; `"over": true`: it lies on an open palm). What a hand holds has to look out of it: `c.grip(x, y)` in the drawing of a small thing belongs near its end. `"path": [[0, 2400, 1130, 9], [6, 2150, 1690, 0]]` flies: frame, x, y, turn.
Leave out `size` here too: the thing is as high as its file says (`HEADS`), beside the people of the place. If you need it: `size` counts in points of the finished picture (1920 wide), `at` and `x` in points of the painting, so the same number is another size in every camera. Size, foot and grip are measured once, on the drawing of the first picture. A thing that is still empty there, or that grows, gets them wrong: begin with a drawing that has its full height.
**It changes hands, or is set down:** one row, and `held` says from which frame on it is where: `"held": [[0, "rosa both"], [38, {"on": "counter"}], ["meet", "tobias right"]]`. A place is WHO and left, right or both (both hands: a tray, it tips when the hands tip), or a ledge. Without `x` it stands where the hand let it go, and a hand keeps it at the place where it took it, at the side or below. `"meet"` finds the frame on which hand and hand, or hand and thing, are nearest. Rows before `held` had to be calculated by hand: never do that again. What is held is painted in front of the counter and behind the fingers. People from takes only.
**On a head:** the same row, `"held": [[0, "rose hair"], [96, "rose right"], [112, "rose eyes"]]`, or `"worn": "ben head"` for the whole shot. Places: `eyes`, `hair` (pushed up), `head` (a hat), `left-ear`, `right-ear`, `neck`. The head turns and tilts it, a hand that reaches for it lies over it. Glasses that are right from every side: copy `assets/kit/worn-glasses.py`. Your own: `scripts/night/worn.py` says how.
A path starts and ends gently, as when a hand puts something down. Something thrown: `"begins": "thrown"`. Something that falls or hits: `"ends": "strikes"`, then it is fastest at the last moment. A blow that brakes looks like a feather. Say also on which ledge it lands (`on`): then its shadow is there before it.
Also: `because` (what moves or changes it, if no hand does), `state`, `changes`, `from` and `until` (frames in which it is there, beside `held` as well), `behind` and `in_front_of` (a person or a layer), `mirror`, `shadow`. `"covers": true` for a held sheet, list or sign: it lies over the arm that holds it, and only forearm and hand come round its edge to the front. Without it the bare hand alone is painted over the thing, or the whole arm if the program finds no bare hand: in a glove, and for everybody whom your own code draws. Each drawing is judged by itself: an arm that is behind in one drawing and in front in the next one flickers (check `flips`). Only what stands `"on"` a ledge throws a dark spot, nothing else does. For what lies flat there, paper on a desk or a drawing on a sheet: `"shadow": false`.

**Effects:** `dust` (a cloud that bursts), `sparks`, `rain`, `snow`, `leaves`, `bits` (snow brushed off a sleeve, crumbs, petals: they fall from `at` to `floor`, a y, and stay there), flat shapes on twos. `{"effect": "dust", "at": [2150, 1712], "size": 4, "from": 6, "frames": 60}`. Size counts in heads. `"because"` says where it comes from (weather needs none). Rain, snow and leaves need `"area": [x0, y0, x1, y1]`; so does `gust`: leaves that lie on this piece of the ground, run when the wind of the place blows, turn over and settle (`"like": "paper"`: sheets of paper). `"out": [x, y]`: they blow out of the door that has its threshold there, one every 7 pictures (`"every"`), whatever the wind does. `smoke`, `steam`, `flame` and `fire` burn at `at`, `birds` cross an area of the sky; `iris` is the old end of a cartoon: `{"effect": "iris", "at": [1560, 575], "size": 1.4, "from": 96, "frames": 36}`, the picture closes in a circle round the last thing one has to see, stands there for a moment, shuts and stays black (`"like": "opens"`: the other way round); snow behind a window gets `"layer"` and `"size": 0.4`. Also `layer`, `amount`, `colour`, `slant`, `alpha`. At a blow, star, glass and dust lie BEHIND the people (`"layer"`: one of the place's layers behind them; without it an effect lies in front), so that one sees who strikes what and no splinter crosses a face. What burns or smokes in a hand goes with it: `"at": "ann right"` (her hand) or `"at": "match"` (the name of a thing: its end farthest from the hand that holds it), `"off": [x, y]` beside that. A flame that stands still while the hand moves away is the first thing a stranger sees.

**In a painted film** (look.json like "cartoon") `dust`, `bits` and `gust` are painted with the brush (night/puffs.py), by themselves; `"brush": false` gives the flat shapes. They need two colours of the place: `colour` towards the lamp, `dark` away from it. Near-white looks like cut paper, in the evening most of all. `python3 scripts/night/puffs.py FILM PLACE x,y SIZE` reads them from the painting; look at them once and take them warmer or colder. `bits` with `"like": "shavings"` are curls of a pencil. Give `bits` no `frames`: what lies on the floor stays there until the cut.

## People who move

`chart.py make FILM/charts/ann-stands-up.json` draws a take. In the row of the person:

| Field | What it says |
|---|---|
| `take` | the name of the chart |
| `from` | the picture of the shot on which the take begins. Before it the first drawing is held, after it the last one. Negative: the take began before the cut, so the next shot goes on with the same movement. 9999 holds the first drawing for the whole shot, -9999 the last |
| `stands` | [x, y] in the painting: the spot on the floor where the origin of the chart lies. The same spot in every shot, also while somebody walks: the way is in the take |
| `enters`, `leaves` | frames: before and after them this person is not there. For whoever waits behind a door or a corner: else a foot sticks out. Also for two takes of one person in one shot, one after the other: two rows, `leaves` in the first and the same number as `enters` in the second. The storyboard writes both rows for `"then": [[60, "ben-nods"]]`; what is different from then on stands behind the name: `[60, "ben-nods", {"stands": [1450, 1340]}]` |
| `arms_over` | `["left"]`: this arm lies in front of people and things that otherwise cover it. Behind a counter nobody needs it: somebody who `stands` behind a ledge of a nearer layer gets each arm over the counter while the hand is over it, and behind it while the hand hangs. A ledge that is less than three quarters as far away as they are is not their table. `[]` switches that off |
| `lives` | comes by itself with `board.py film` for everybody with a take who is seen for a second or longer; `false` for somebody dead. While the take holds a drawing, the body goes on living. It breathes, thinks before a sentence, nods with the stress, answers what it hears, and drifts a little in the rests. Every line is drawn anew, nothing slides. Also for people drawn by your own code (`toon/Toon.md`), not for pictures from another program. `{"mood": "proud", "beats": [[40, "nod"]], "much": 0.8, "drift": 1, "hands": "stay"}`: all words stand at the beginning of `night/alive.py`. Write it into the row of the set-up, then it holds in every shot. When it pays and what it costs: `references/acting.md`, "Held people" |
| `only_things` | true: only the furniture of the take, without the person |
| `posture` | stands, sits or lies: the grey figure that plays as long as the take is not made. `board.py` writes it from the states. The machine itself notes the missing name as `wanted` |

The size follows from the place (`HEAD`), the perspective of the furniture from the chart. `face`, `changes`, `blinks`, `listen` and speech work on every drawing of a take. `mirror` turns the take round, and then a watch is on the other wrist.
The furniture of a chart (`things` with a `colour`) is painted with the person. A film without `cast` and `charts` works as before.

## A face

What is not named stays as it was drawn.

| Word | Values |
|---|---|
| `mouth` | rest seal teeth fv small open wide round purse tongue shout yell. A line of speech sets them by itself. **Words in CAPITALS in a sentence with "!" are shouted** (`"says": "GO, GO! Out of here."`): the mouth opens three times as far, upright, with both rows of teeth and the tongue, and the head goes back before the shout and forward with it |
| `smile` | -1 to 1. At 1 the corners stand clearly up, also in a mouth that is drawn as an arch. With `"mouth": "wide"` or `"open"` it is a laugh, with `"teeth"` a grin; `"squint": 0.4` makes it reach the eyes |
| `lids`, `squint` | 0 as drawn, 1 shut, -0.25 wide open; 0 to 1, the lower lids come up |
| `brow` | rest angry worried surprised doubt, or `["angry", 0.5]` |
| `look` | `"ben"`, `"cup"`, `"us"`: the machine works out the direction, also for somebody on a mark outside the picture. Or [right, down], each -1 to 1 |
| `turn`, `nod` | degrees: at most 10 to a side, 6 down |
| `listen` | interest against hurt glad startled: worked out from the drawn face |

Between two faces lies one drawing in between, on twos. In `changes` the frame may be `"hears"`: 5 pictures after the loudest moment of what the other one says. For a word of your choice write the number: the picture on which the line begins in this shot + 24 x the second of the word in `words.json` + 5.

## Draw a person

A drawing is a function that paints on a canvas with the calls of skia. While it paints, it says which part it is painting. Nothing else has to be registered.

```python
# people/ann.py
import skia as sk

ink = lambda w: sk.Paint(AntiAlias=True, Color=0xff2b2027, Style=sk.Paint.kStroke_Style, StrokeWidth=w)
paint = lambda colour: sk.Paint(AntiAlias=True, Color=0xff000000 | colour)


def curve(*p):
    q = sk.Path()
    q.moveTo(*p[0])
    q.quadTo(*p[1], *p[2])
    return q


def draw(c, state):
    c.head((0, -113), (0, 113))                               # crown of the skull without the hair, lowest point of the chin
    c.arm("left"), c.arm("right")                             # behind the table, one does not see them. Else: with c.arm("left", shoulder, elbow, wrist):
    c.drawRoundRect([-190, 150, 190, 1100], 90, 90, paint(0x5b7d8c))          # what has no part never moves
    c.drawRect([-34, 80, 34, 180], paint(0xd49b74))
    with c.part("face"):
        c.drawOval([-84, -116, 84, 113], paint(0xe8bd9b))
        c.drawOval([-84, -116, 84, 113], ink(2.4))
        c.drawPath(curve((2, -6), (16, 34), (-6, 34)), ink(2))
    for x in (-34, 34):
        with c.part("eye"):                                   # one block for each eye, the white first
            c.drawOval([x - 17, -11, x + 17, 9], paint(0xf7f1e6))
            with c.part("iris"):
                c.drawCircle(x, -1, 8, paint(0x4b3226))
        with c.part("face"):
            c.drawPath(curve((x - 19, 1), (x, -23), (x + 19, 1)), ink(3))     # the line of the upper lid
        with c.part("brow"):                                  # one block for each brow
            c.drawPath(curve((x - 20, -28), (x, -40), (x + 20, -28)), ink(5))
    with c.part("mouth"):                                     # the line between the shut lips, first
        c.drawPath(curve((-25, 62), (0, 67), (25, 62)), ink(3))
    with c.part("hair"):
        c.drawPath(curve((-86, -50), (0, -190), (86, -50)), paint(0x4a3530))
```

- Draw the face **at rest**: eyes open, mouth shut. The tool opens and shuts them, from your own lines.
- A tilted head: tilt the canvas (`c.rotate`), then call `c.head`.
- `with c.part("front"):` for arms that lie on a table in front of the person.
- `c.grip(x, y)` where a hand holds things. `c.feet((x, y), (x, y))` for somebody who is seen down to the floor.
- `with c.arm("left", (150, 365), (240, 480), (300, 610)):` and then draw the arm: shoulder, elbow, wrist. Only so do the checks know it. (The people of the kit say it by themselves, `p.arm`.) An arm one does not see: `c.arm("right")`. More than two get names: `c.arm("third", ...)`. Where arm and trunk lie over each other the drawing says which is in front: `lies="before"`, `"behind"`, or two words, for the upper arm and the forearm.
- `with c.neck((0, 80), (0, 200), seen="front"):` and then its skin: the middle under the skull, the pit between the shoulders, and whether one sees it from the front, the side or behind. Then the gate `ownlimbs` measures length and width, and nobody has to write a sentence about it. `c.neck(seen="covered")` under hair or a scarf.
- `with c.hand("left", "back", fingers, thumb, kind="lies flat", wrist=(x, y), joints={"index": [knuckle, middle joint, last joint, tip], ...}):` and then draw the hand: whose it is, which side we see, two directions, what it does. The gates find a thumb on the wrong side and a hand that nobody has (`references/arms-and-hands.md`).
- `c.zoom` tells how large the drawing will be seen, so lines can stay thin in a close-up.
- **Only for somebody whom the chart cannot draw:** an animal, a puppet, a very odd figure. A cartoon figure of your own, with two arms and two legs, is not among them: it moves on the body of the stage (`scripts/toon/Toon.md`). People come from `cast/NAME.json` and a chart of the kind `pose` (`systems/3-body.md`). Bodies built from curves by hand look like tubes with handles.

**A picture from another program** works too: `ann.png` with a clear background, `ann.STATE.png` for a state, `ann.front.png` (same size) for the arms on the table, and `ann.json`: `{"head": {"crown": [310, 90], "chin": [330, 410], "tilt": 4}, "feet": [[250, 1900]], "grip": [400, 900]}`. It is held as it is. Its face cannot act.

**The gate.** `gate` tries 21 faces and measures. Then look at the sheet, large, and answer `yes` or `no "why"`. The yes belongs to the files of the drawing: change one of them, and it is gone.

## Draw a place and a thing

One function for each layer, from far to near. The number behind the name is the distance: people stand at 1, a wall behind them at 1.3, a table before them at .9. HEAD is the height of a head in this painting. Everything else gets its size from it.

```python
# places/kitchen.py
import skia as sk

SIZE = 3840, 2160
HEAD = 300
LAYERS = [("wall", 1.3), ("table", .9)]
LEDGES = {"table": ["table", [100, 3740], [1620, 1760]]}      # where things can stand: layer, from x to x, from y to y
LIGHT = {"warm": "ffe9c4", "cold": "b3addb", "angle": 50, "strength": .6}      # angle: 0 the lamp is on the left, 90 above, 180 on the right
# "low": {"at": [1320, 740]}: the light comes from near the ground behind the people (an open door at night, a fire, the evening sun). at: the point on the ground from which it comes.
# Then everybody from a take throws a long shadow towards us, on every drawing. "long" 1.5 (times the height), "much" .55. One shot without it: "light": {"low": null}
paint = lambda colour: sk.Paint(AntiAlias=True, Color=0xff000000 | colour)


def wall(c, state):
    c.drawRect([0, 0, 3840, 2160], paint(0x9db0a5))
    c.drawRect([2300, 300, 3100, 1000], paint(0xdfe8ee))


def table(c, state):
    c.drawRect([0, 1580, 3840, 1800], paint(0xb98f63))
    c.drawRect([0, 1800, 3840, 2160], paint(0x7b563f))
```

```python
# things/cup.py
import skia as sk

HEADS = .42                                                   # its height. 1 is the head of a grown-up, 23 cm


def draw(c, state):
    c.drawRoundRect([-40, -90, 40, 0], 12, 12, sk.Paint(AntiAlias=True, Color=0xffe8e2d4))
```

Also possible in a place: `SINGLES = {"lamp": ["wall", x0, y0, x1, y1]}` for single things that could grow out of a head, `EYE = 600` (the line of the horizon, then `check` compares it with the takes), `EFFECTS = [{"effect": "rain", "layer": "street", ...}]`, `BLUR` (the `blur` of all its shots). **What moves inside a place** (a door, a lamp that flickers, a sign on a nail) is a function of the same file: `ACTS = {"door": door}` with `door(c, i, e)`, and a shot asks for it like for every effect: `{"effect": "door", "layer": "wall", "at": [[0, 0], [54, 0], [58, 1]]}`. An example, and what helps to draw it: the top of `night/acts.py`. The JSON for painted layers has the same names in small letters, and the pictures are called `kitchen.wall.png`, `kitchen.table.png`.

## The checks

`check` looks at the first, the middle and the last frame, and at every cut. The word in brackets says what it is:

`stops` a drawing that cannot do what is ordered (turn its head, speak): the print would stop there · `head` a face cut by the frame · `chin` a chin cut (both measured on the drawings that are really there, with their own hair) · `room` too little or too much air over the hair · `join` two takes of one person meet in a shot and the body jumps · `hand` a hand lies at the chin, the glasses or the hip for longer than two seconds, and the scene is not quiet · `body` for more than five seconds only faces move · `covered` something lies over a face · `arms` a wide thing is held before the chest and the arms lie over it (`"covers"`) · `flips` a held thing with `"covers"` lies before the arm, behind it and before it again · `grows` something seems to grow out of a head · `scale` a wrong size beside a person, or another one than before the cut · `hovers` a thing without table or hand · `grasp` a hand that does not close round what it holds, or round something of another thickness, or an empty hand that seems to lie on something in the picture · `inside` something is pulled out through the side of what it stands in, or two things are in one place (`"in": "stand"`) · `gone` somebody or something vanished at the cut · `jumps` it stands somewhere else, or somebody has turned round with the cut (in metres, also between two paintings) · `still` nothing new for more than four seconds: let something happen in the picture, do not cut · `mouth` somebody speaks for more than 3.5 seconds and only the mouth moves · `quick` under two seconds, or a scene cut too fast · `same` nearly the same picture after the cut · `unfinished` a take is cut off before it rests · `posture` somebody sat before the cut and stands after it · `rough` the take is only a line test · `horizon` a take is seen from another height than the place · `ends` a body ends inside the picture · `edge` the painting ends inside the picture · `empty` · `late` ordered for a frame that is not there · `missing` a stand-in is used · `approved` nobody has said yes · `unheard` one sees it and hears nothing (only `hear` asks this) · `living` stiff or restless beside recorded people (only `cel living` asks this)

`hear` mixes the film and measures the pauses, the blows, the distance of the voices, and the movements without a sound (`references/sound.md`).

A warning is a question. Repair it, or write the reason into `meant`.

## What it cannot do

- A held drawing does not move its hands, and its head turns 10 degrees. Everything larger is a take. Never cut round a movement because it is hard.
- The faces were made for people in front and three quarter view. A profile, a beard over the mouth, glasses with thick rims: try it at the gate, and expect to draw more yourself.
- An eye without a white (a dot) cannot look anywhere or shut.
- The mouth follows letters and loudness, not true sounds. In a wide shot that is enough. Look at every close-up.
- No titles, no dissolves, no camera that turns. Add them later in a cutting program.
- The checks do not know what a picture means. They know nothing about anatomy, and an `OK` is no praise.
- The mumbling voice is for timing. Noises, rooms and music are made by code: measured and drawn, not heard. Say so when you hand over.
