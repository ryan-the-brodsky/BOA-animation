# The swarm: every arm, hand and neck, by somebody who did not draw it

Hands and joints are the first thing a client sees and the last thing the maker sees. What beat them was no better drawing, but a rule: **every arm, hand and neck of every person, in every drawing that stands, is looked at by an independent checker with narrow questions, after every redraw, before printing. Never by whoever drew it, and never by one reader for the whole picture.**

We know because we forgot it. One dinner scene with four people was checked once in this way, then drawn anew, and after that only its makers looked at it, on small sheets. It went out with 30 arms that had to be drawn again: forearms stuck onto the side of a sleeve, a hand beside the end of its cuff, a cuff on the elbow. The client saw it at once.

## Three commands

```
cel swarm film  FILM            cuts out every arm, hand and neck, says what the checkers will cost
cel swarm run   FILM            starts them, prints what they used
cel swarm judge FILM            FILM/out/swarm/faults.csv, and faults-1.jpg ... with everything that was named, large
```

A film made with this skill knows its own joints, so nobody has to look for them. For any other film: `swarm.py new`, `points`, `run`, `make`, then the same (top of `scripts/swarm.py`). `new FOLDER FILM.mp4 between` chooses the pictures itself: in every shot where something comes in or goes out at the edge, and the middle of every movement.

After a repair call `film` again with the shots you have changed: `cel swarm film FILM 103 104`. Only what looks different is asked again. One kind alone, for example all necks of a finished film: add `only=neck`.

**Look where a limb comes in and where it goes out.** The poses that are held may all be right, and between two of them a hand still comes into the close-up without an arm. In a film of ours that was the worst fault of 186 people, and the checkers had answered "not in the picture", because they had only been shown the held poses. So `film` also takes, for every arm in every shot, the first and the last picture in which one sees it at the edge of the frame or before the body, and the middle of each of its movements. There it asks one question only: "Follow the arm from this hand to the shoulder. Where does it go?" Into a sleeve, out of the picture, behind something: good. It ends and nothing is there: `FAULT`. "Out of the picture" although the shoulder is in it: `FAULT` too. The hand has a red ring, and all that lies outside the picture is pink, so that a checker sees whether an arm leaves the picture or simply stops. Arms that come in or go out are asked before the poses; what the limit in tokens leaves out is named by kind. Alone: `only=follow`.

**Look where somebody holds a thing that covers their shoulder.** The arm is painted over the sheet of paper, its beginning lies behind it, and each drawing is judged by itself. In a film of ours both arms ended in the open, in the middle of the sheet, in one drawing of four pictures, and it lay between two that the checkers had been shown. So `film` also takes every second drawing in which a thing covers the shoulder or the elbow, each one that stands three pictures or longer, and the drawings on both sides of the moment when a hand takes a thing or lets it go. A fresh checker then named all 8 places and none of 15 good ones, for 24,000 tokens.

**Who else looks for an arm from nowhere.** Four programs do, each for another cause:

| Program | Asks |
|---|---|
| `chart.py`, "comes from nowhere" (`lone`) | One sees the hand, but does the body hide its forearm? In every pose of the stage, before anything is printed. People whom your own code draws have no such number |
| `chart.py`, "falls apart" (`apart`), and `toon/one_piece.py` for people whom your own code draws | Is a hand or a foot painted beside the body, with nothing between? |
| `night/night.py check`, `arms` | Somebody holds a wide thing before the chest: does the whole arm lie over it, as if it grew out of its middle? |
| `swarm.py film` | All the rest, by eye and for everybody: where an arm comes into the picture, where it goes out, what happens at a sheet that covers the shoulder |

**Large gloves hide half a forearm.** If the hands of somebody have another number of fingers than four, "half a forearm" counts only when the joints say so too. Of seven names in that shot four were such arms.

**What to do with the list.** `FAULT`: open the chart or the pose and draw the whole person anew from a true pose. Do not move single pieces: an arm that is wrong underneath stays wrong under a clean line. `look`: enlarge it and decide. `one weak sign`: nothing, unless you see it too.

**The stronger reader.** Nobody gets an order on the word of a small checker alone, because it sees one arm and nothing else. What it calls a fault goes to a large model, which sees the whole picture with a frame round the person and the place beside it: it is so, nobody will notice, the checker mistook something plain, it is not there. `judge` writes these pages, `run` asks, `judge` once more counts (in the line it happens by itself). Of 102 faults named in four films it confirmed 47, called 27 small and turned down 28: hands that push, arms that point at us, hands at the edge of the picture. It costs about 2,700 tokens for each. It is also stricter than a hurried eye: 38 names we had waved through on a small sheet, it confirmed 16 of them, and enlarged every one was worth a repair. So enlarge what you want to call good, and write down why.

## How sharp are these eyes?

"Nothing found" is worth as much as the eyes that looked. So every round with eight new arms or more holds, under names that say nothing, one arm twice and three arms with a planted fault, made out of the film's own pictures: a sleeve painted out so that hand and cuff float, a hand pushed off its cuff. `judge` says how many were found, and warns below six of ten. The narrow questions (`cards.py`) do the same (`scripts/sharp.py`). About 3,500 tokens a round.

The report of the line names three numbers together, never one alone: **confirmed faults per 100 pieces, planted faults found, people nobody was asked about.** A shot with people and without a single question comes as a hint (gate `unasked`) and wants an answer.

**Nothing to ask is not the same as fine.** This swarm sees who could be cut out: a body with joints. Somebody drawn flat by a file in people/, from behind without a chin, never on one of the chosen pictures, or a hand of which the checker could tell nothing, gave no question, and that had counted as passed. After the swarm the line now goes through everybody (`swarm.unmeasured`): whose neck, arm or hand nobody has looked at is shown whole and large, with questions about neck, collar and arms (`unmeasured`), and stays open until somebody has answered. Every such hand is counted (`handfacts`: fingers, the side of the thumb, whose arm it is, what holds the thing in it) and gets a grade from 0 to 10 against four sound hands (`gradedhands`): 4 and less is a fault, 5 to 7 want a sentence for each hand from whoever leads the film, 8 passes. `cel line hints FILM` puts all of them on one sheet beside each other, with the names of the rows: a minute for a film. Asked "does it stay?" the same eyes let most of the weak hands go. Each page holds one hand that is plainly bad and one that is good; whoever misjudges them is not believed about the rest. `line verdict` takes one answer for each person here, no "*".

**Do not trust a checker about a neck.** It mostly calls it "fine", also when the head is shown large. So a neck that no ruler has measured (from behind, under a collar, hair or a hand, drawn flat) waits for a sentence of whoever leads the film, for each person in each shot, also when the checker says "fine" (`unruled`). The sentence belongs to that drawing: drawn anew, the neck waits again. `cel line hints FILM` shows them all on sheets. A shot of your own film whose table names nobody is shown once too (`undeclared`): somebody painted into a place, or a hand drawn as a thing, belongs under "people". And in every shot with people somebody counts the hands against the list: each hand the program knows has a ring, and one without a ring, in a mirror, at the edge, a third one, is in no list (`unringed`). All of them come by themselves and never rest. Heads smaller than a thirtieth of the picture are left out.

**Drawings of your own have a ruler too** (`ownlimbs`, no tokens). It paints neck and arms by themselves and finds an arm that jumps to the side at the elbow or the wrist, the loose end of a line, a second outline beside the first, an arm that lies on the other side of the trunk than the drawing says, a neck too long, thin or thick, also from behind (from the hair to where the shoulders begin), an arm that is there before and after and gone between, a hat or a collar that changes its colour with the head.

**What an answer is worth.** A "no" of one checker about somebody nobody has measured is never outvoted: it stays a hint until whoever leads has written a sentence. A letter that is not in the list, or two answers that cannot both be true, are no answer, and the card is asked again. A sentence, a `"meant"` and a result belong to one drawing and to the ruler that measured it: when the person is drawn anew, or the program or the words of the question change, they fall. Each program is held against planted faults of its own (`selftest_ownlimbs.py`, `evals.py try`), the checkers against those of `sharp.py`.

## What it costs, and how to choose

It is the most expensive check in this skill, so it shows its price before it starts and stops at a limit. Say the level to the client once, at the beginning, together with the other costs.

Measured on that dinner: 28 drawings, 73 people, 216 different arms and hands. Our own list, made by eye from the same enlarged pictures, had 30 arms that must be drawn anew, 70 weak ones and 46 good ones.

| Level | Checkers | Tokens | Finds, of 30 | Names, of 46 good ones | Time |
|---|---|---|---|---|---|
| `light` | 7 | 260,000 | 19 to 26 | 1 to 3 | 1.5 minutes |
| `normal` | 14 | 510,000 | 27 (both times) | 2 to 5 | 2 to 2.5 minutes |
| `full` | 21 | about 770,000 | 28, with older questions | 9, with older questions | |
| our first try, usual helpers, ten narrow pages for each person | 45 | 3,300,000 | 23 | 5 | 4 minutes |

- **It is for drawings that are new.** On a film that had been through many hands it named 27 places in one round, about ten of them plain, and in the next, on 109 shots with 238 people, 38 places and not one real fault, for 1.3 million tokens. Of 17 arms in which viewers had stumbled there it named 3. The question `wholearms` of the line, which looks at the whole person, named 7 of them (4 of the 9 that its words had not been tried on) for a quarter of the tokens. On such a film leave the swarm out, or take `only=follow` for what moves.
- **The table and the next line are for arms and hands.** The neck costs about 1,000 tokens more for each person in each drawing and round (measured, below). Every level asks for it, `light` too.
- **As a rule:** 3,500 tokens for each person in each drawing with `light`, 7,000 with `normal`. A film of 73 seconds with one to three people in a shot has 63 of them: 211,000 tokens. Five minutes of the same kind: about 0.9 million for one round over the whole film, 1.7 million for `normal` (calculated, not tried). Somebody with a small subscription will notice that. The questions were written on the dinner itself, so expect a little less from a new scene.
- **Small subscription:** `light`, only for shots with new drawings, `tokens=150000` at a time. The most doubtful arms and the drawings that stand longest come first, the rest waits for the next call. Then one `normal` round for the two or three scenes with most hands.
- **Large subscription:** `light` after every redraw, `normal` before a scene is printed.
- **No tokens to spare:** `off`. Then enlarge every arm yourself (`chart.py large`), an hour after you have drawn it, and answer the questions in `assets/swarm-form.json` one by one. Say in the report that nobody else has looked.
- **Effort and model.** `effort=medium` with the middle model is the best buy: with `low` it finds two fewer and names two more good ones, for a tenth less. The large model with `low` cost twice as much, found 20 and named 5 good ones. For arms and hands more rounds are worth more than a larger model, because two rounds overlook different things. For necks it is the other way round.

The usual words for a film stand in its `about.json`:

```json
"checkers": {"level": "light", "tokens": 300000, "effort": "medium", "model": "sonnet", "neck_effort": "low", "neck_model": "opus", "at_once": 5}
```

## Necks: measured, and still less sure than the arms

A head that floats over an open collar passed all checkers, because nobody had asked them about necks. First we asked eight questions about each neck. That was not reliable: 15 of 15 faulty ones in one round, 0 of 5 hard ones in the next. Now the necks have a page of their own, a stronger reader (`neck_model=opus neck_effort=low`), and eight small drawings of right and wrong necks (`assets/neck-examples.jpg`). The reader says which of them this neck is put together like, and whether the edge of the collar is torn.

We split the pictures in two halves, one to find the words, the other to judge them. Faulty: necks of one man in one costume, collars like a ring from a second film, faults we planted. Good: thirteen people of the film, repaired necks, right necks from all sides. The numbers are one round each, on the half where the words were found:

| Way | Faulty necks named, of 16 | Good necks named |
|---|---|---|
| a program alone, reads the skin in the picture (faulty and good of the other half) | 5 to 10 of 14 | 17 to 26 of 62 |
| sheets of nine necks, middle model, medium | 6 | 6 of 42 |
| sheets of nine necks, large model, low | 12 | 11 of 42 |
| beside a right neck: "is A or B wrong?", middle model | 3 | 3 of 20 |
| one large picture, two questions, middle model | 13 | 5 of 20 |
| the same, large model, low | 12 | 3 of 20 |
| the same, cut closer round the neck, middle and large model | 10 and 12 | 5 of 19 and 5 of 20 |
| **one large picture and the six examples, large model, low (today there are eight)** | **13** | **0 of 20** |
| the same, middle model, medium | 9 | 0 of 20 |

Today's way, three rounds in a row on the other half, 21 faulty necks and 45 good ones: **17, 16 and 16 faulty ones named (about 8 of 10), and 3, 2 and 3 good ones.** We wanted 9 of 10. The same four or five necks are missed in every round: the neck looks almost whole, and the collar stands off only a little, with the cape close behind it. The planted faults and the rings were found every time (7 of 7), the man in the costume 9 or 10 times of 14. Two of the good ones that were named have a torn neckline.

**Two more drawings since then.** With six drawings, 9 of 21 sound necks of a cartoon with a loose roll collar were named, because one looks into the collar as in W1, and loose paint on a chin was only a weak sign. R4 (a loose collar round a whole neck), W4 (a collar like a lid on a body that is too narrow) and a few words about paint repaired that. On 48 necks that nobody had used before, one round each: 19 of 19 faulty ones and 1 of 21 sound ones named; with six drawings 15 of 19 and 9 of 21. (The other 8 can be argued about. Nine of the faults were real, ten were planted.) The pictures of the table were not at hand, so nobody knows whether R4 costs a find among the necks that look almost whole.

**Too long or too thick is measured, not asked.** In a film of ours one man's neck was too long for 87 seconds, and no reader of 147 necks had said so, because the question is how the collar sits. Asked in one word, "normal, too long, too thick?", a strong reader said "normal" to all 17. So `points` also reads where the skin ends below the chin, how wide the neck is, and which neckline it is, and `judge` prints `NECK of ...` as a finding of its own. Skin between chin and cloth, at most: .18 of a head above a closed collar, .45 above a round neckline or an open shirt; wider than .70 of a head is too thick. A head bent by more than 25 degrees passes. In a film of this skill nobody reads these places: `film` measures them on the painted skin of every drawing and takes the neckline from the cast file. What hair, jaw or collar hides stays unknown, in profile mostly both. Of people whom a file of the film draws (Toon.md) only chin and crown are known, so nobody measures their necks.

Tried on those 147 necks: 13 of the 17 pictures of that man, 13 of 16 that looked weak to the eye, and 11 of 70 good ones (most by a wide neckline or a raised head). In the other necks the end of the skin cannot be seen. The limits were set on the same pictures and the kind of neckline was told by hand, so expect less from a new film. Profiles pass although they are wrong: seen from the side the skin below the chin is short. With the page of `points` itself, on eight people: 4 of 4 bad ones, no good one, two could not be measured. The width found nothing and named one good neck: his neck looked thick, but it was as wide as good ones, .45 to .53. The places of `points` alone, without the chin and the end of the skin, are too rough for it: the height of the chin over the shoulders is the same in good and bad necks.

What follows from it:

- **One neck is named: look at all necks of that person in these clothes.** A wrong neck comes from the body or the costume, so it is in every drawing. `judge` says so. This closes most of the gap.
- **A neck nobody could see is skipped, not passed.** `judge` says how many were looked at, and which ones are covered or not in the picture. Nobody asks about a person who has not entered yet or has left.
- **Asking again brings little** (one neck more in three rounds). Look at one large picture of each person in each costume yourself.
- It costs 900 to 1,100 tokens for each neck and round, setup included (measured: 58,500 for 66 necks, 21,500 for 19).
- Never measured: a neck in a style far from ours (paint, few lines), long hair over a wrong neck, animals. The faulty necks of the table come from two films, and most of them from one costume.
- A patch on the chest or a second sleeve is no longer asked about here. The arms' pages ask for leftover pieces at the arm.

## Why it is cheap now

The first version cost twelve times as much for about the same faults. What made the difference, also for swarms of your own:

1. **A checker with nothing in it.** A usual helper reads about 49,000 tokens of setup before it opens the first picture. The small one has two tools, no skills and no settings, and starts at 5,000. `run` starts it through the command line of Claude Code; inside a session it is the agent type `drawing-checker` of this plugin.
2. **One arm, one picture.** Cut out tightly from the chin to the finger tips, so that the whole shoulder is in it. Ten checkers who each open the whole person pay ten times for the same pixels.
3. **All pictures in one turn, answers as letters.** Prose costs, and nobody can count it.
4. **The checker describes, a program judges.** "Which side of the hand do we see, where does it point, where is the thumb?" Left or right hand follows from the three answers. Asked directly, readers say what would make sense.
5. **Nothing twice.** The same drawing in ten shots is asked once.

With another assistant: give each page in `FILM/out/swarm/tasks/` to one helper with nothing but "Read PAGE and do exactly what it says."

## What it does not see

- An arm that grows out of the chest or whose upper arm is a stump: a cut-out of one arm cannot show it. The question `armsseen` (`cel cards make FILM only=armsseen`) shows whole pictures of every shot, large, without anybody having to be found first: 10 to 11 of 13 real ones at one look, and no sound arm named. `wholearms` looks at one person and also knows missing arms and a hand too many. The line asks both by itself.
- **A shot in which nobody was found is not checked.** In a finished film the finder had known nobody in 123 of 347 shots; they counted as done, and the director stumbled over an arm in one of them. `who.py read` names such shots. Look at them yourself, large.
- **A hint is followed to its end.** The day before, a checker had written "short upper arm" about that very arm, as one of 116 weak remarks, and nobody had looked.
- The question where an arm goes was tested with planted faults and answers from a program. One real checker then read two pictures: the planted arm was found, and the healthy arm beside it was not blamed. That is a first try, not a measured rate.
- The movement between two drawings, and whether the gesture says anything (`movement-reader.md`, page 4).
- People who come from another program and have no joints, and grey stand-ins: `film` names them.
- A forearm that points at the camera is named every time, even if it is anatomically true, because nobody can read it. `chart.py test` says it before anything is drawn (`short` in `scripts/chart-limits.csv`): turn the person a little, or bring the hand across. People behind a table or a counter need this most.
- One in ten bad arms is still overlooked with `normal`. So look at the sheet of the scene yourself, person by person.
