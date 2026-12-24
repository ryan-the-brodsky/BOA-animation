# A kit for hand-drawn cel animation in Python

Every picture is drawn by code: ink line, paint, paper. No image files, no 3D, no puppets. The kit draws people whose arms cannot come out of nowhere
and whose feet do not slide, checks the film for the usual faults, and prints it at full size with sound.

**This is the older way, for drawing code of your own.** A new film takes its people from `cast/` and charts (`systems/3-body.md`, `systems/4-movement.md`), and the norm for drawing is `assets/example-film`. From this kit it uses the pen, the hands and the checks. The people below are simpler: narrow shoulders, elbows that stand out. Do not copy their bodies.

![the demo](demo.jpg)

## Ten minutes to a film

You need Python 3.12 or newer and the program `ffmpeg` (with `ffprobe`).

```
pip install -r requirements.txt
python film.py                                               # the running order of the demo: four shots, 13.6 seconds
python look.py out.jpg w=640 cols=3 sprout@0:80:10           # see drawings side by side. Open out.jpg and really look
python look.py out.jpg w=1400 cols=1 arms@0 uses@0 cast@0 walk@0 poses@0 bends@0     # what arms, people, walks and poses there are
python hands.py find "she holds a glass"                      # which hand do I need, and how is it called? Five lines
python look.py one.jpg w=700 hand:stem@0                     # that hand, large, from both sides
python gate.py sprout                                        # check one shot for faults
python gate.py all                                           # check the film
python press.py print w=960                                  # print at half size (leave w= out for 1920 x 1080)
python press.py join film.mp4 w=960                          # put strips and sound together
python selftest.py                                           # do the checks themselves work? About a minute
```

Work in this order: **draw, look, change, look again, gate, print.** The gate finds mistakes. It cannot tell you whether a picture is good. Only looking can.

## What each file is

| File | What it does |
|---|---|
| `style.py` | The look, in one place: colours, thickness of the line, strength of shadow and paper. Three looks: `warm`, `noir` and `cartoon`. A film brings its own in `look.json` |
| `pen.py` | The tools: `ink` a line, `wash` a flat colour, `form` a thing with a light and a dark side, `glow`, `grade`, `at` (put something somewhere), `inside`, `camera`, `plate` (a background drawn once). The first program makes the texture of paint and paper, three seconds, and leaves it in the temporary folder for all others |
| `timing.py` | `twos`, `span`, `keys`, `hold`, `spring`, `blink`: when things move. `unroll`: tails, ropes and tentacles from pose to pose |
| `hands.py` | Twenty-one hands: free ones, and hands that hold a glass, a cup, a pen, a sheet, a telephone, a door handle, press a button, shake hands. `python hands.py find "…"` says which one you need |
| `limbs.py` | Whole arms: shoulder, sleeve, elbow, cuff, hand. All words for an arm are explained at its top |
| `legs.py` | Whole legs: hip, knee, ankle, shoe, with trousers, or socks under a skirt. Standing, sitting, crouching, a foot on a step |
| `walk.py` | Walking, stopping, turning round, footprints |
| `views.py` | Body and head from the side and from the back |
| `people.py` | The cast: two people, one drawing. All words for a face and a body are explained at its top |
| `film.py` | The list of shots |
| `shots/` | Your shots. `lantern.py` (somebody walks), `demo.py` (faces, hands, things) and `table.py` (two people at a table) are the examples to copy from, `sheets.py` the reference sheets and sixteen short examples of what hands do, `order.txt` the running order, `cues.py` every sound |
| `look.py` | Contact sheets |
| `gate.py` | Finds faults. Exit code 1 if there are any |
| `elbows.py` | Finds arms and wrists that nobody could hold like that, and says why: `python elbows.py read all sheet=out.jpg`. The gate calls it too. It also reads a table of joints from any other engine; `python elbows.py` explains how to write one |
| `marks.py` | Does a body bend, or does it travel like a piece of card? `python marks.py read all`. The gate calls it too. It also reads a table of marks from any other engine |
| `press.py` | Prints the film in strips and joins them. After a change it prints only the strips that need it |
| `sound.py` | A few noises made by code, the mix, and the check that each comes on its frame |
| `selftest.py` | Plants a fault for every check and sees whether it is found |

## Add a shot

Write it in any file in `shots/`, for example `shots/evening.py`:

```python
from film import shot
from pen import *
from people import Person
from timing import *

CUES = dict(points=16, there=26)                              # the frames that matter, once. Sound reads them too


@shot("evening", 48, "Over there", "He has seen something that we have not", cues=CUES)
def evening(c, f):
    t = twos(f)                                               # a new drawing every second frame
    wash(c, box(-60, -60, W + 120, H + 120), "night")         # always paint past the edges
    glow(c, 1760, 240, 700, "glow", .6)
    go = span(t, CUES["points"], CUES["there"])               # 0 before, 1 after, eased between
    p = Person("teo", 860, 520, 1.2, turn=.1 + .25 * go, look=(.9 * span(t, 8, 12), -.3), mouth=hold(t, (0, "rest"), (20, "oh")))
    p.arm("R", "relaxed", to="point", t=go, wrist=arc(go, (1130, 960), (1420, 760), (1440, 430)), aim=lerp(170, 60, go))      # the hand swings round the shoulder
    p.draw(c)
    form(c, box(-80, 900, W + 160, 300), "wood", 6, 1, 0)     # a table edge in front of him
```

Then write `evening` into `shots/order.txt`, on the line where it belongs. Nothing is numbered, so nothing else changes. Look at it, then send it through the gate:

```
python look.py out.jpg w=640 cols=4 evening@0:48:6
python gate.py evening
```

A sound for it is one line in `shots/cues.py`: `("evening", "points", "cloth", .3),`

## Arms: the one rule

**Never draw a hand or an arm yourself.** Say what the person does with it: `p.arm("R", "point", touch=(1200, 640))`. "R" and "L" are the viewer's right and left.
The kit then draws shoulder, sleeve, elbow, cuff and hand in one piece and works out the thumb. An arm you do not mention hangs down.

- Something between the body and the hands (a table): `p.body(c)`, then the table, then `p.arms(c)`. The gate complains if you forget `p.arms(c)`.
- The elbow has to be in the picture. If it is not, bring the person into the picture, or leave the hand out.
- If the gate says a hand cannot reach: move the person, not only the hand.
- If the gate says somebody goes as one stiff piece: do not shift a person. Let them lean, push, bend, step: `rise`, `curve`, `shrug`, `feet`, `tilt`. A real lift or train: `@shot(…, carried="the lift")`.
- If the gate says an elbow flips: the hand passes too close to the shoulder. Let it travel in an arc: `wrist=arc(t, from, through, to)`.
- A wrist looks broken: give `aim=` (where the fingers point) nearer to the direction of the forearm, or place `elbow=(x, y)` by hand.

## Hands

Do not read through the hands. Ask: `python hands.py find "she holds a glass"` prints the hands that fit, with the line of code for each. Then look at the one you want: `python look.py one.jpg w=700 hand:stem@0`.
The word after `#` in the answer is a function in `shots/sheets.py`: a whole person who does it, in a natural pose, to be copied. `python look.py out.jpg w=1400 cols=1 uses@0 uses@1 uses@2` shows all eighteen.

- **The thing goes into the arm**: `held=glass` draws it between fingers and thumb. Never draw it before or after the hand. A sheet that both hands hold: `between=`, see `shows_a_page`.
- **First say what all the arms do, then draw**: `p.arm(…)` comes before `p.body(c)`. The other way round the person gets four arms, two of them hanging.
- **The upper arm hangs down, the elbow is at the waist.** If the elbows stick out like wings, turn the person to the side, or give `elbow=(x, y)` just below and outside the shoulder.
- **A hand behind an edge** (shoulder, chair, door, wall): `"over"`. First `p.draw(c)`, then the thing or the other person, then `p.ends(c)` for the ends of the fingers.
- **A button**: hold the finger 30 above it, let it touch, then `to="pressed"` with `t` from 0 to 1. The button goes down with the same `t`, never before.
- **On the way from one hand to another**: `p.arm("R", "relaxed", to="stem", t=t, …)`. Two or three drawings in between are enough.

## From head to shoes

`Person(who, x, None, k, view="right")`: with `None` for y, the ground decides how high the person stands. `view` is `front`, `back`, `left` or `right`. At `k=.5` a person is 715 units tall.

| | |
|---|---|
| `p.stand(ground)` | `weight="L"` or `"R"` puts the weight on one leg (front and back view) |
| `p.sit(ground, seat)` | Draw the chair first, its seat at `p.seat`. The hands lie on the lap until `p.arm()` says something else. Front and side view |
| `p.crouch(ground)`, `p.step_up(ground, up=35)` | Side view only |
| `p.rise(ground, t)` | Gets up from the chair, `t` from 0 to 1, and sits down again from 1 to 0. Side view only. 24 frames or more for a calm adult |
| `lean=20, curve=25, tilt=-15, shrug=20` | A body that works: it leans from the hips, the back is round, the head lifts again, the shoulders are up. In every view |
| `p.hip(x, y).feet(ground, first, second)` | Any other pose: first the hips, then each foot by hand as `x` or `(x, roll, height)`. The knees follow |

**Nobody slides, everybody bends.** Whoever pushes, laughs, takes fright, looks round a corner or lifts something does it with hips, back and shoulders, not with the arms alone.
`python look.py out.jpg w=1400 cols=1 bends@0` shows getting up in eight drawings and six such poses, each a function in `shots/sheets.py` to be copied.

In side view the arms are called `"near"` and `"far"` and not R and L. The far arm is drawn behind the body, and the thumbs come out right. `p.grip("near")` is the place of the thing in that hand: put the light of a lamp there.

## Two people, or one and an empty chair

Copy `shots/table.py`. It is not part of the demo film; look at it with `python look.py out.jpg w=640 cols=4 table@0:96:8`.

- Both sit in side view, one `view="right"`, one `view="left"`, with the thing between them in the middle. Turned like that, the picture says who has to do with whom before anybody moves. Somebody who faces us and glances at a chair in the corner says nothing.
- The table top is as high as the elbows (`seat - 184` for a person of size 1), and it is drawn after `p.body(c)` and before `p.arms(c)`. The far hands stay in the lap, under it.
- The place of the hand is worked out from the place of the thing (`x - 40`), so that hand and thing cannot part.
- The floor lies below the picture. Faces and hands get large, and nobody has to draw feet.

## Make somebody walk

1. Plan the walk once, outside the shot: `WAY = Walk(x=200, ground=940, k=.5).go(1200).stay(10).turn("back")`. `k` is the size of the person.
2. Ask the plan for the person, on twos: `p = WAY.person("teo", twos(f))`, then `p.draw(c)`. Legs, arms, body, head and coat are done.
3. `kind="easy"`, `"quick"` or `"old"` is the way of walking. `step=` (frames for one step) and `stride=` (its length for a person of size 1) set it by hand.
4. **Never move the person yourself**, not with `at()` and not by changing `p.x`: the feet would slide. If he has to be somewhere else, change the plan.
5. The camera may go along. Put `with camera(c, x, y):` round ground, footprints and person together. `WAY.x(f)` is where he is.
6. Something in his hand: `p.arm("near", "fist", swing=(20, 60), held=lantern)`. The two angles are those of the upper arm and the forearm, 0 hangs down, 90 points ahead. The other arm goes on swinging.
7. `WAY.steps` lists every foot that comes down, as (frame, x), for the sound. `WAY.prints(t)` lists the footprints so far. `WAY.end` is the frame on which the plan is finished.
8. To see him from the first frame in the middle of a walk, start earlier: `Walk(..., start=-26)`. A walk begins and ends with the feet together, by itself.
9. After a turn he stands with his back to us. `nod=-1` looks up, `turn=.4` shows a bit of his cheek: `WAY.person("teo", t, nod=-1, turn=.4)`.
10. Look at every drawing of two steps, one beside the other, before you go on: `python look.py out.jpg w=600 cols=6 yourshot@0:24:2`.

```python
from film import shot
from pen import *
from timing import *
from walk import Walk

WAY = Walk(x=260, ground=940, k=.55).go(1300, kind="quick").stay(8).turn("back")


@shot("passing", WAY.end + 24, "Is anybody there?", "She hurries past, then she stops and looks", cues=dict(stops=WAY.steps[-3][0]))
def passing(c, f):
    t = twos(f)
    with camera(c, lerp(900, 1100, span(f, 0, WAY.end)), H / 2):
        wash(c, box(-200, -60, W + 700, H + 120), "wall")
        form(c, box(1430, 110, 330, 820), "wood", 6, 1, 20)   # a door
        wash(c, box(-200, 925, W + 700, 300), "stone")
        up = span(t, WAY.end + 2, WAY.end + 12)
        p = WAY.person("mara", t, nod=-up, **(dict(turn=.4 * up) if t >= WAY.end else {}))
        p.draw(c)
```

## Change the look

Colours have names (`wool`, `lamp`, `wall`), and shots use only the names. The look decides what a name means. `style.py` has three: `warm`, `noir` and `cartoon`.

**The colours of your film stand in your film,** in a file `look.json` beside your shots or in the folder of the film. It says only what is different, and it may add names of its own:

```
{"like": "cartoon",
 "second": 0.2,
 "paint": {"wool": "dfa63a",
           "Ann": {"coat": "3d4a63", "scarf": "c8412f"}}}
```

`like` is the look it begins with. `second` is one of the words in `style.py`, here the strength of the second line. Colours may stand in groups, like Ann's; the name of a group is only for people. A word that does not exist, a colour that is none, and a name that stands there twice are told at once.
Two words are for the pen of a cartoon. `"lean": 1` makes every outline heavy on the side away from the light and thin where the light falls, .5 half as much. `"fine": 2` is a hand that draws half as large: for small figures that are printed large.
The pen finds the file by itself, in the kit, in the film machine and in programs of your own. Strips that were printed before a change are printed again.

To see the film in another look without changing anything: `KIT_LOOK=noir python look.py out.jpg sprout@66`, or `KIT_LOOK=other.json`.

## Add a person

Open `people.py` and copy an entry of `CAST`. Change skin, hair, jaw, nose, width and clothes. Tops: `cardigan`, `apron`, `jumper`, `coat` (long, over everything; for one shot: `wear=dict(top="coat", …)`, see `lantern.py`). Legs: `skirt` or `trousers`, `socks`, `shoe` are colours. Hair: `bun`, `cap`.
Sleeves: `cuff` is `knit`, `shirt` or `coat`; `sleeve` is 2 (long), 1.35 (rolled up), .6 (short) or 0 (none).
Anything else (a hat, a scarf) is a new branch beside those in `_torso`, `_collar` or the hair functions, and once more in `views.py` for the side and the back. Then look at the person large, from all four sides, before writing a shot.

## What the kit cannot do yet

- People walk from side to side, not towards us or away from us, and not up a stair or a slope. There is no running and no jumping.
- Nobody can sit with their back to us.
- Sitting down, getting up and crouching down are poses, not movements: cut between them, or hide the change.
- In the middle of a turn the body is a narrower front or back, not a true half-side drawing. In 8 to 16 frames the eye accepts that. Do not hold it, and do not make it slower.
- `turn=1` is a strong three-quarter view. Up to .7 is safe; for more, use `view="left"` or `"right"`.
- The gate does not look for wobbling lines on somebody who has a foot in the air, nor in frames in which the camera moves. Look at those yourself.
- The gate does not know what a gesture means, whether a thing floats above the table, or whether two people touch in the right place.

## What makes the demo work, and is worth copying

- Each shot has one thing to say. It stands in the last text of `@shot(...)`. If you cannot write it, do not draw the shot.
- In the first shot one plan (`COMING`) moves feet, footprints, light and sound. Change where he stops, and everything follows.
- Eyes move first, then the head, then the body, then the arm.
- A hand travels in a curve and changes its shape on the way, not at the end.
- The last pose is held: 26 frames of one drawing. `hold=[(34, 59)]` tells the gate to insist on it.
- The round window at the end of the second shot stands exactly where the round lamp stands in the third. Something should carry over a cut.
- Wobble in a line comes from its `seed`. A seed made from the frame number makes the line boil.
- Keep the frames that matter in one table (`SPROUT` in `demo.py`), and let picture and sound read it.
