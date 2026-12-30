# 4 Movement

**Guarantees:** a movement is a row of different poses with weight, not one drawing on its way. **Form:** the timing chart, `charts/NAME.json`. **Programs:** `scripts/chart.py` before the drawing, `scripts/movement.py` after it.

A studio plans what lies between the good poses; we blend it.

**Has the style measured its own movement** (`"motion"` in its `profile.json`)? Then `references/limited.md` replaces the five rules.

Dance, stunt, fight, fall: `systems/8-dance-stunt-fight-fall.md`.

## The way

1. **Watch it first.** A recording (`scripts/natural.py show GESTURE`) or a film you may use. How do people do it?
2. **`chart.py new KIND ann-NAME ann FILM`** writes the usual drawings, spacing and order of parts. `chart.py kinds` lists them all; `pose` is one held drawing.
3. **Fill in** the cause, what is left behind, a sentence and a pose for each key.
4. **`chart.py check`, then `proof.py film`**: the grey body on your plan, beside fewer and more (`references/plan-proof.md`); `chart.py test` gives a rough strip. Look at every drawing. **Correct the movement HERE**, where a round costs seconds.
5. **`chart.py make`**: the same poses, dressed, in ink, 2 to 10 seconds for a drawing. What a fast stretch still needs it adds by itself. Own figures need only bones: `chart.py take`. **Every finished drawing is kept** (`takes/kept`): a stopped make goes on. Then `chart.py large`: heads and hands.
   What hangs free (arms, head, hair, skirt) swings on after the stop by itself, and the chest arrives after the hand.
6. **`line.py gate FILM SHOT station=motion`**: jumps, one speed, trembling, swivelling shoulders, sliding feet, weight beside the feet, and everybody beside recordings of real people: does the body live, or does it shimmy? **`references/living.md`.**
7. In the storyboard: `{"who": "ann", "take": "ann-NAME", "from": 12, "stands": [x, y], "then": [[96, "ann-nods"]]}`. `from`: the picture of the shot on which the take begins; until then its first drawing waits. `then`: what follows in the same shot. After the print: `night.py moves FILM`.

## The chart

`assets/example-film/charts/ann-stands-up.json` is a finished one. Times are pictures, 24 a second.

| Field | Says |
|---|---|
| `because`, `leaves` | the cause one can see; what is left behind |
| `leads`, `follows`, `stops` | which part begins; how many pictures later the others begin, and come to rest after the ARRIVAL. Never all together |
| `drawings` | one row each: `at` (picture), `is`, `name`, `share`, `pose`, `hold` |
| `is` | keys: `start`, `windup` (first the other way), `extreme`, `contact`, `over` (a little too far), `rest`, `key`. On the way: `breakdown`, `between` |
| `share` | how much of the way from key to key is done: the spacing |
| `contacts` | [{at, part, on, until}]: what touches does not move |
| `seen` | `looks`: to which side the person looks on screen (0 the viewer, 90 the right edge); `high`: the camera in metres |
| `things` | furniture: a name from `stage/`, or `{"box": [...], "at": [...], "colour": "..."}` |
| `without` | what is missing on purpose, with the reason: `{"windup": "she does not see it coming"}` |

**Say where a hand goes, not how the arm bends.** Examples: `references/chart-words.md`.

| You want | Write |
|---|---|
| a hand on a thing of the storyboard | `"right hand": {"to": "thing:tray left"}` (or `right`, `top`, `low`, nothing). Storyboard first |
| to take something from somebody | the giver's chart and `test` first, then `"to": "thing:bag"`: it finds the free side of the bag in that hand |
| a walk | `"walk": {"mood": "tired", "way": [[0, 0], [0, -4]], "stop": true}` and no drawings. A run: `"run": {"for": 72}`. If the camera goes along: `"on": 1` |
| what comes after a walk or a run | in the next chart `"begins": "ann-walks"`: the first drawing is the body as that take ended |
| two people who touch or answer each other | the second chart inside the first: `"and": [{...}]` |
| a fall | the shelf of finished movements: `chart.py new "trips and falls" leo-falls leo FILM` |
| several things in a row | `chart.py new "set_down+24+reach_take" NAME WHO FILM` |

On its way to a thing the elbow goes first, the hand comes up close to the body and opens. Whoever changes the way of standing sets one foot after the other. The program does both. A body that hangs over the ground is refused: "nobody stands".

A `breakdown` is never the middle. Its `name` says what is ahead and what drags: "hips just off the bench, chest far forward, hands still behind".

![Grey first, corrected there, then drawn with the same poses](pictures/4-grey-then-drawn.jpg)

## The five rules

Found by measuring: 46 movements chosen by hand and 72 out of whole films, half professional, half ours. These five made the difference.

| Rule | Professional | Ours | Who sees to it |
|---|---|---|---|
| 1. Whoever moves more than a third of a head gets a **new drawing**, not a path | 7 % of steps only pushed | 25 % | `make` draws every picture anew; `chart.py` finds a pose that only travels |
| 2. After the largest step a new drawing **at least every second picture for 16 pictures**, each change smaller than the last. Only then hold. The parts arrive one after another: arm, hand, chest, hair and cloth | longest wait 1 picture | 4, in our worst fall 10 | `chart.py`: every part runs in its own time (`follows`), a free arm swings out, and up to five drawings come after the last one of the chart |
| 3. **No step holds more than a quarter** of all change | largest step 13 % | 22 % | `chart.py` |
| 4. **Twos.** Ones for a whole fast part. No single ones and threes in between | 0 % uneven | 31 % | `chart.py` |
| 5. **Before the arm is drawn, decide what the trunk does** | a stiff trunk in 3 of 23 | 10 of 23 | you; `chart.py` refuses a trunk that never turns |

**Few movements, each at full speed.** In six of seven professional films a movement crosses 21 to 28 percent of the height of the picture in a second, in ours 11 to 18: the way was the same, it took .8 instead of .5 seconds. A slow gesture is a gesture nobody means.

**It is not the number alone:** while somebody moves, both sides draw about 12 a second. The difference is where the drawings lie, and that something always lives (`references/numbers.md`).

![How much changes from drawing to drawing](pictures/4-spacing.jpg)

One level down, from the teaching of the trade, also tested by `chart.py`: a preparation, a breakdown beside the middle, parts that do not start and stop together, a fall that is fastest at the ground, feet that do not slide. All limits stand in one table, `scripts/chart-limits.csv`, each marked measured, trade or ours. A reason in `without` answers a refusal. It is a reason of the story.

## Judge the strip

- **Black shapes:** are the extremes clearly different? Does the line of the body bend one way, then the other?
- **Weight:** before a step or a stand the hips go over the foot. After a landing something gives: knees, then chest, then chin.
- **Paths** of hands and head are arcs.
- **Last:** hair, cloth and thing arrive after the body.
- **Rest:** it stands 12 pictures, a face or gesture 24.

**Quiet, but alive:** one movement that counts (15 to 25 drawings), then one to three small ones out of it: a nod, weight onto the other foot, a breath (kind `bend`, a second of work).

## After the print

`night.py moves FILM` measures every movement of the printed film and lays the strips of the doubtful ones into `out/moves` (`filmcheck.py all` does it too). One movement in any film: `python3 scripts/movement.py FILM.mp4 FIRST LAST head=PIXELS chart=charts/NAME.json from=PICTURE strip=out.jpg`: is each new drawing really new, does it lie where the chart says, does anything change after the largest step? It only finds suspects (10 of 36 professional movements got an alarm), so look at its strip.

**What it cannot do yet:** two bodies that hold each other, cloth that is pulled by a hand, animals. Draw those by hand (`references/drawn-over.md`).

**Where numbers come from:** `scripts/movement-table.csv`.
