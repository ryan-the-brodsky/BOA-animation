# The film machine

It turns a table of shots into a film with sound, in the style of this kit, and lets nothing out that its gate refuses. The posable figure, the recordings of real people, the queue and the production line are those of the main plugin.

## Begin

```
python3 film/start.py MYFILM "The title"      a new film: six shots with the lady and the gentleman, to be changed until nothing of them is left
MYFILM/cel cut look 102                       one shot on a sheet, in seconds
MYFILM/cel cut proof all                      films every shot that is new or has changed; the gate looks on
MYFILM/cel reel proof out/film.mp4            joins them with their sound
```

`cel NAME` starts every program of this kit and of the main plugin with the right Python. `cel cut list` shows the shots and their times, `cel wants lady` everything that the film asks of one drawing.

**What is old.** Before anything is drawn, `names.py` looks for words that nobody defines, a line that a remark has swallowed for example: who stands on such a line is named at once and held back, all others go on. A shot is filmed again only when something has changed on which it really stands: its own lines, a function that its people are drawn with, its words, its light (`cel cut stale proof -v` says what, `depends.py` how that is known). If only a program has become another one, a few pictures are compared first, and what still looks the same is not filmed; a new light on a face is a change, however faint. `cel cut proof 104 anew` films it in any case.

## A shot

`scene1.py` to `scene9.py` hold the shots, in the order of the film. The first digit of a number is its scene.

```python
from stage import *

@cut('102', sec('A1') + .8, [('A1', .35)], '"It is ten, Mister Ashe." She does not look at the clock.')
def _(C):
    C.ground(place('salon', 'window', blur=9))
    C.figure('lady', '34', at=(1080, 440), scale=2.7, mouth=C.lips('A1'), look=(-1.2, .1), brow=(-6, 2), blink=[4])
```

Name, seconds, the lines with the second at which each begins, and what one sees. Everything is measured in a picture of 1920 x 1080 points and in pictures, 24 a second. Any value may be a function of the picture: `keys((0, 1.0), (12, .3), ease='out')`.

| Word | What it does |
|---|---|
| `C.ground(source)` | what lies behind: `place('salon', 'wall', blur=5)`, `G('burst')`, `V('river')`, `flat('#2a2030')` |
| `C.figure(who, view, at, scale, ...)` | a portrait; view: `34`, `front`, `side`. States: `mouth`, `open` (lids), `brow`, `look`, `tilt`, `blink`, `stark` (the hard light of a villain, with its reason), and whatever the drawing knows |
| `posed.shoot(C, 'door')` | posed people, written down in `posed.SHOTS`: camera, places, poses, moves (`posed.py`). The shade under their feet and the small head of whoever is far away come by themselves; `open=True` is open ground in the sun |
| `C.over(sheet)` | on top: `card('Name', 'a line')`, `lettering('LONDON', 200)`; `from medallion import portrait`: `portrait('lady')`, a miniature. A card looks for a place where it covers no face |
| `C.lips('A1')` | the mouth of that line: shut, half, open, each at least three pictures long |
| `C.word('A1', 'ten')`, `C.at('A1')` | the picture in which a word, a line begins |
| `C.camera(...)`, `C.shake(a, b)` | keys of zoom and place; a blow |
| `C.photo(glow, dark, rim, ...)` | how it is photographed. `style.json`, "mood", says it for whole scenes. By itself the machine lifts the darkest tones, puts one quiet tone behind a head, opens tired lids, lifts the chin, and behind people with their feet in the picture it makes the room sharp and leaves out the edge of light: what blind judges paid for (`../decisions.md`). `plain=True`: this shot stays as it is written |

**What moves.** Movement needs a reason, stillness needs none. A gesture has four drawings and then stands; `timesheet.py` drops the movements that are too many. Where a body may move more, and how, says [a page of its own](fluid.md). Lips and one blink carry a line.

## People, places, effects

- **A person:** three lines in `cast/NAME.py` say [what is different](../kit/README.md#a-person-is-what-is-different) from the lady or the gentleman. In whatever way it is drawn, the file holds `draw()`, the portrait, `M`, its measures, `BASE`, its colours, and `posed(c, b, P)`, the whole figure; [its clothes lie in layers](../kit/README.md#clothes-lie-in-layers). Without `M` no ruler can ask its neck, and the gate says so. The collar of a coat wants a colour of its own in `BASE`, `collar`: painted in that of the coat, nobody can tell it from the sleeve beside it.
- **A place:** `places/NAME.py` with a function `NAME(view, blur)` that returns a picture (BGR, 0 to 1). It is painted once and kept until something changes on which it stands. Until somebody has painted it a grey stand-in is shown. Nothing to show at all yet? `C.ground(label(fade('#8f97a6', '#23262e'), 'her face in the dark window'))` is a card that says what one has to see. It holds the place in a rough cut, and the gate counts it as not drawn.
- **A world that moves, an effect:** a function `NAME(t, w, h, ...)` in a module that `style.json` names under "worlds" or "graphic".
- **Something the kit draws otherwise:** `own.py` is loaded before everything else.

No file of a film may have the name of a program of this kit (`fan.py`, `hands.py`): the kit's would be taken.

## What lies in a film's folder

- **`style.json`**: how this film differs from others. "voices" (letter of a line -> who speaks), "acting" (`{"1": "overacted", "2": 1.0}`: a scene in which everybody overacts has to ask for it by name; a number: whoever speaks nods once on the strongest word, and the head stands; a scene without a row: nobody nods) and "temper" (who overacts how, `acting.py`), "mood", "air" and "back" (light by scene), "moves" (`{"1": "quiet"}`: how much the bodies of a scene move: `quiet`, `talk`, `lively`, `action`), "limits" (a battle may move more than a talk).
  Also "folders" (a cast that several films share), "same" (one person under two names), "looks" (what a checker is told about somebody), "portraits" (`"guests": "several"`, `"daughter": "child"`), "broad" (`"uncle": 1.12`: somebody stout may have arms and shoulders so much wider), "plain" (shots in which nobody overacts), "stand_in" (the colour of the figure that stands for somebody who is not drawn yet).
- **`meant.json`**: what looks like a fault and is meant, with its reason. The gate lets it pass and writes the reason into its answer.
  `"motion 103"`: how this shot moves is meant (see "Does it move like this style?"). `"105>106"` a cut that jumps, `"207"` somebody who slides, `"theatre 104"`, `"walks 301"`, `"beat 109"` (it is meant to tick), `"fluid 510"` (the treat of this scene), `"faces 104 lady"` (also `cards`, `hands`, `handform`, `gestures`, `seams`, `speaks`, `traced`, `collars`, `facelight`, `few`), `"holes 104"` (glass, or a feather that stands free), `"gone 103>104 guest"`, `"crossed 105>106"`, `"style film.body"`, `"loud 101"`, `"asked handform"`.
- **`cast/who_is_in.json`**: who is in a drawing that is neither a portrait nor a posed body: `{"a_crowd": {"guest": ["face", "left hand"]}}`.
  Without a row its skin belongs to nobody, and the gate refuses. A row only gives a name: somebody still has to look (`cel gate eye 104 "guest left hand" "what was seen"`).
- **`cast/arms.json`**: where the arms of such a drawing begin, bend and end, in its own units, so that the line can ask about them, and `handform` whether the right hand sits on the right arm: `{"a_crowd": {"guest": {"right": [[-180, 60], [-240, 150], [-205, 230]], "left": null}}}`, or a word instead of a point: `"outside"`, `"covered"`. `cel hand_over grid OUT.jpg 104_020` lays the units over a picture of the film.
- **`known.json`**: `{"104": "her hand is being drawn anew"}`: a fault that somebody has seen and no program knows. It stands on the picture of every rough cut until the row is taken out.
- **`context.json`**: for every line what causes it and what comes of it, for every person who introduces them and why one should care (`context.py`).
- **`script.md`**: the lines, `| A1 | It is ten, Mister Ashe. |`. A word in capitals carries the sentence. **`sounds/`**: see below. **`about.json`, `line.json`**: the main plugin's page `references/line.md`.
- **`out/`**: everything that is made. It may be deleted.

## Voices and sound

A line that stands only in `script.md` has a guessed length and is mumbled, so a film has a sound from the first minute. Recorded lines: `sounds/voice/A1.wav` and `lines.json` with the time of every word, then `cel speech align` (it says which dictionary it needs). After that the lips follow the sounds: shut on m, b and p.

`sounds/effects/effects.json` puts noises, rooms and recordings at their places (`mix.py`), `sounds/music/cues.json` the music, `sounds/rooms.json` says where a voice has an echo (`sound.py`). Every noise says what it is for the ear: `"kind": "act"`, something that happens in the picture (left out: this), `"main"`, the one thing that the shot is about, or `"far"`. The mix brings it to its place under the voices, and `cel heard` names what nobody can hear all the same. `cel sound OUT.wav` prints how loud each part is; music goes down when somebody speaks. No program hears whether it sounds good.

## The gate

`cel cut proof` and `cel cut make` ask while they paint, and there is no switch. (`BOA_JOIN=1` lays one shadow over ear, jaw, neck and collar of everybody, `oneshade.py`: off, because judges saw no gain, and nothing asks for it.) The answers lie in `out/gate/104.json`.

| Question | Refused is |
|---|---|
| `joints` `limbs` `shoulders` `necks` `neckform` `hands` | what no body can do, and what no real drawing of this style looks like ([rulers](../rulers/README.md)) |
| `gestures` | an arm that nobody of 55,000 recorded moments holds like that |
| `handform` | a hand that nobody has: fingers too long for its back, like sausages, like a comb, light on the knuckles. Measured against `../hands.json`. A left hand on the right arm, a thumb thinner than the fingers |
| `portraits` | a neck behind the chin, too thin, too wide, like a vase; hair with a blurred edge, eyes and outline that do not turn with the head, a front view like a mirror; miniatures, too |
| `faces` `cards` | an arm, a card, a title across a face |
| `seams` | lines across a limb, paint that does not reach its line, a step where two parts meet |
| `movement` | a body that moves for more than half of a shot, or again and again after the same pause, like a clock. A dance, a run, a leap may ask to be [fluid](fluid.md), once in a scene: then a shot that has become a western film, or only hops, is refused |
| `traced` | a body that moves like somebody who was filmed: no pose stands, every step is as long as the one before. And a whole figure that acts and has no posed body under the drawing |
| `cut` | a cut that jumps; a bust that goes up like a lift |
| `speaks` | somebody who speaks, and one sees no mouth move; an open mouth that stands for longer than 14 pictures while the voice goes on |
| `holes` | bare skin where a dress should be, down from the neck over the breast. The room shows through somebody: a sleeve that does not meet its shoulder, a skirt that begins below its cape, a head that floats above its collar. And a lock of hair that lies on a hat. A hole under 400 points is a hint |
| `twice` | a drawing that is another one when it is drawn a second time. It remembers something, and the person jumps whenever a state comes back |
| `collars` | a collar that stands off round like a pillow, or farther than any real one. Asked of **every head in the finished picture**, whoever drew it, also of two people at a table in one drawing |
| `facelight` | a face like a mask: a hard edge of shadow runs down from the temple before the ear. Asked of the finished picture, of every head and in every light. A villain who is staged may have it: `stark='he threatens them all, alone before the fire'` |
| `few` | a row: seven strokes and more that are alike and evenly spaced, in hair or in cloth. What is a row says so: `with pen.repeats('pleats')`. Numbers of folds, of strokes in the hair, of shapes of shade are hints |
| `address` | a shot whose plan does not say which ONE place gets the drawing, and what pulls each group of folds: `@cut(..., detail='the hand: the letter shakes in it', folds={'elbow': 'the arm is bent'})`. Shots older than this question (`simple.json`) get a hint |
| `drawn` | a stand-in, a brown plate, an empty card with a wish on it (`label`), a state that a drawing does not know |
| `coverage` | skin that nobody has named, and every arm, hand and neck that no question has really **measured** |

**Nothing to ask is not passed.** Every question says whom it has measured. They look wherever a drawing changes (`moments.py`), not at three fixed pictures. Whatever is painted and was measured by nobody is "not looked at yet", and the shot is open: draw it so that it can be measured, or let somebody who has not drawn it look, large.

`cel gate film` asks the film as a whole: `manner.py` (is it still this style: how much stands still, line, colour, loud moments at least 30 seconds apart), `company.py` (whoever stood here a moment ago is still here), `context.py` (no line without a cause), `heard.py` (no noise that nobody hears), the cuts, and `asked.py` (in how many shots was each question really put? One that found its ruler blind in most of the shots that show its thing has guarded nothing). `cel asked` prints the numbers. `cel collars 104` and `cel facelight 104` print the numbers of every head, `cel facelight sheet out/faces.jpg 104` shows the heads as they were filmed, upright, worst first. `cel gate hints` lists what lies near a limit: look, then `cel gate answer 104 "what you saw"`.

`python3 film/test_film.py` examines the gate itself, in two to three minutes: one planted fault for each question must be refused. Found a fault that it let through? Plant it there first, then repair the ruler.

**A sharper ruler asks again.** Whoever teaches a ruler to see more counts up `RULER` in its file. What the duller one has passed counts as never asked from then on, and `cel cut proof all` puts this one question again, by itself. Hardly anything is filmed for it.

## Does it move like this style?

`cel limited shots .` prints an exposure sheet of every filmed piece and says what glides, what never rests and what to take out. `cel reel` asks it by itself, and so does the hook before a movie of the film is opened, sent or uploaded. A loud ground counts as movement there: say so in `meant.json`, `{"motion 103": "why"}`, or `"motion 1"` for the whole scene 1. Flames, feathers, a machine: `{"around 103": "what it is, in four words"}`; where the gate has counted the drawings of the bodies, it is known by itself. How lively a scene is: `"moves": {"1": "lively"}` in `style.json`. It refuses 30 seconds or a film, never one shot: a shot that glides is named, look at it. The limits, and which of them are guesses: `cel limited rules anime-elegant`.

## The line, and handing over

```
cel hand_over            joins the newest pieces of film and tells the main plugin who stands where, joint by joint, with a small picture of every hand (register/, joints.json, shots.csv)
cel line round . free    its programs look at the finished film; without `free` its checkers, too (that costs tokens)
cel line_state           what still holds the film back, and the next step
cel reel make out/last.mp4      1920 x 1080 after `cel cut make all`; joins nothing as long as one shot or one question is open
```

The checkers see every arm, hand and neck once for each drawing, where it is largest: a hand that does two things in a shot is asked about twice, also when it is there for one second only, and the neck of a portrait once for all its shots. What they have looked at and found right counts at once for the gate of this kit, for as long as the drawing stays the same.

`start.py` has switched the guard on (`line.json`): in Claude Code the hooks of the main plugin name every changed shot that nobody has filmed or looked at, and stop `reel make`. In a rough cut (`reel proof`) a refused shot stays, and a few plain words on the picture say why: "104 not finished: fingers too short". The numbers stand in `out/film-open.json`, for whoever repairs it.

Some questions of the line are off, each with its reason in `line.json`: they know films that move fully, or another one asks the same and finds more.

## What it cannot

- Nobody has judged a film that was made with nothing but this kit, except the example. It has one room, two people and one loud ground.
- `seams`, `limbs` and `necks` ask only what is painted with the shared functions of `../kit`. A body drawn by hand is open until somebody has looked.
- `handform` cannot measure a gloved hand or a closed one: fingers that are folded away are no short fingers. It is open until somebody has looked. About a hand that is inked over the bones of a posed body it only gives hints.
- `collars` and `facelight` find a head by its two eyes. Of one from the side `facelight` asks only a portrait whose drawing has an `M`; how its collar sits nobody can measure, so it is open until somebody has looked. Nobody asks a head from behind, or one behind a fan.
- `fluid` needs a Mac, and it measures time, not drawing: that a body stretches like rubber only an eye sees.
- Lines without a recording have no accents: `acting.py` needs the sounds.
- A complex movement (a dance, a fight) wants the posed figure and few, clear poses: `systems/8-dance-stunt-fight-fall.md` of the main skill. `traced` reads joints and time, no line and no shadow.
- It has run on Macs only.
