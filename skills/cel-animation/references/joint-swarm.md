# The swarm: every arm, hand and neck, by somebody who did not draw it

Hands and joints are the first thing a client sees and the last thing the maker sees. What beat them was no better drawing, but a rule: **every arm, hand and neck of every person, in every drawing that stands, is looked at by an independent checker with narrow questions, after every redraw, before printing. Never by whoever drew it, and never by one reader for the whole picture.**

We know because we forgot it. One dinner scene with four people was checked once in this way, then drawn anew, and after that only its makers looked at it, on small sheets. It went out with 30 arms that had to be drawn again: forearms stuck onto the side of a sleeve, a hand beside the end of its cuff, a cuff on the elbow. The client saw it at once.

## Three commands

```
cel swarm film  FILM            cuts out every arm, hand and neck, says what the checkers will cost
cel swarm run   FILM            starts them, prints what they used
cel swarm judge FILM            FILM/out/swarm/faults.csv, and faults-1.jpg ... with everything that was named, large
```

A film made with this skill knows its own joints, so nobody has to look for them. For any other film: `swarm.py new`, `points`, `run`, `make`, then the same (top of `scripts/swarm.py`).

After a repair call `film` again with the shots you have changed: `cel swarm film FILM 103 104`. Only what looks different is asked again. One kind alone, for example all necks of a finished film: add `only=neck`; several people then share a page.

**What to do with the list.** `FAULT`: open the chart or the pose and draw the whole person anew from a true pose. Do not move single pieces: an arm that is wrong underneath stays wrong under a clean line. `look`: enlarge it and decide. `one weak sign`: nothing, unless you see it too. About one name in ten is a good drawing. If you call a named arm good, enlarge it first and write down why. We once overruled five in a row out of habit, and the scene failed.

## What it costs, and how to choose

It is the most expensive check in this skill, so it shows its price before it starts and stops at a limit. Say the level to the client once, at the beginning, together with the other costs.

Measured on that dinner: 28 drawings, 73 people, 216 different arms and hands. Our own list, made by eye from the same enlarged pictures, had 30 arms that must be drawn anew, 70 weak ones and 46 good ones.

| Level | Checkers | Tokens | Finds, of 30 | Names, of 46 good ones | Time |
|---|---|---|---|---|---|
| `light` | 7 | 260,000 | 19 to 26 | 1 to 3 | 1.5 minutes |
| `normal` | 14 | 510,000 | 27 (both times) | 2 to 5 | 2 to 2.5 minutes |
| `full` | 21 | about 770,000 | 28, with older questions | 9, with older questions | |
| our first try, usual helpers, ten narrow pages for each person | 45 | 3,300,000 | 23 | 5 | 4 minutes |

- **The table and the next line are for arms and hands.** The neck costs about 1,000 tokens more for each person in each drawing and round, a quarter to a third (calculated from the pages below). Every level asks for it.
- **As a rule:** 3,500 tokens for each person in each drawing with `light`, 7,000 with `normal`. A film of 73 seconds with one to three people in a shot has 63 of them: 211,000 tokens. Five minutes of the same kind: about 0.9 million for one round over the whole film, 1.7 million for `normal` (calculated, not tried). Somebody with a small subscription will notice that. The questions were written on the dinner itself, so expect a little less from a new scene.
- **Small subscription:** `light`, only for shots with new drawings, `tokens=150000` at a time. The most doubtful arms and the drawings that stand longest come first, the rest waits for the next call. Then one `normal` round for the two or three scenes with most hands.
- **Large subscription:** `light` after every redraw, `normal` before a scene is printed.
- **No tokens to spare:** `off`. Then enlarge every arm yourself (`chart.py large`), an hour after you have drawn it, and answer the questions in `assets/swarm-form.json` one by one. Say in the report that nobody else has looked.
- **Effort and model.** `effort=medium` with the middle model is the best buy: with `low` it finds two fewer and names two more good ones, for a tenth less. The large model with `low` cost twice as much, found 20 and named 5 good ones. More rounds are worth more than a larger model, because two rounds overlook different things.

The usual words for a film stand in its `about.json`:

```json
"checkers": {"level": "light", "tokens": 300000, "effort": "medium", "model": "sonnet", "at_once": 5}
```

## Necks: measured, and less sure than the arms

The checkers let a head pass that floated over an open collar, because nobody had asked them about necks. Now each person has one picture from the hair to the chest and eight questions. The one that finds most: *go straight down from the ear; do you stay on the neck?*

Tried on 34 pictures of another film: 15 faulty necks of one man, 40 good ones of thirteen people, `light`, `only=neck`. The questions were written while looking at the same pictures.

| Round | Faulty necks named, of 15 | Good necks named, of 40 |
|---|---|---|
| first words | 11 | 1 |
| second words | 14 | 6 |
| the words of today | 15 (12 before we gave the collar more weight, after this round) | 2, and one not answered |
| the words of today, again, only ten of the hardest pictures | **0 of 5** | 0 of 5 |

So one round can miss necks that another round names. What follows from it:

- A faulty neck comes from the body or the costume, so it is in every drawing of that person. One is named: look at all of them.
- Before a scene is printed, ask all necks once more (`cel swarm film FILM only=neck again`, then `run` and `judge`: what any round names counts; tried only in the self test), and look at each person once yourself, large.
- Seven of eight faults that we planted were named (long as a pipe, beside the collar, sunk into the chest, a loose patch), with the second words. The question about the shoulder line never found a real fault, the one about the chin only signs.
- We have not measured the neck questions on a page together with arms and hands, as `film` asks them.

## Why it is cheap now

The first version cost twelve times as much for about the same faults. What made the difference, also for swarms of your own:

1. **A checker with nothing in it.** A usual helper reads about 49,000 tokens of setup before it opens the first picture. The small one has two tools, no skills and no settings, and starts at 5,000. `run` starts it through the command line of Claude Code; inside a session it is the agent type `drawing-checker` of this plugin.
2. **One arm, one picture.** Cut out tightly from the chin to the finger tips, so that the whole shoulder is in it. Ten checkers who each open the whole person pay ten times for the same pixels.
3. **All pictures in one turn, answers as letters.** Prose costs, and nobody can count it.
4. **The checker describes, a program judges.** "Which side of the hand do we see, where does it point, where is the thumb?" Left or right hand follows from the three answers. Asked directly, readers say what would make sense.
5. **Nothing twice.** The same drawing in ten shots is asked once.

With another assistant: give each page in `FILM/out/swarm/tasks/` to one helper with nothing but "Read PAGE and do exactly what it says."

## What it does not see

- The movement between two drawings, and whether the gesture says anything (`movement-reader.md`, page 4).
- People who come from another program and have no joints, and grey stand-ins: `film` names them.
- A forearm that points at the camera is named every time, even if it is anatomically true, because nobody can read it. `chart.py test` says it before anything is drawn (`short` in `scripts/chart-limits.csv`): turn the person a little, or bring the hand across. People behind a table or a counter need this most.
- One in ten bad arms is still overlooked with `normal`. So look at the sheet of the scene yourself, person by person.
