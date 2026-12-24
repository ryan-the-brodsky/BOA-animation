# The studio line

A film gets good when every piece of it is looked at by somebody who did not make it, with one question at a time, and when what is wrong goes back to the place where it went wrong. The line does that by itself. It was built from 252 remarks of one client on two films: of the faults in them, 95 of 100 could have been found by a program, by one narrow question, or by a stranger who watches. Only 5 of 100 were taste.

## A round

```
cel line round FILM          measures what is new or changed, asks the checkers, writes the orders
cel line back FILM NAME "…"  a helper has handed in: what comes next for these shots
cel line FILM                where everything stands
cel line done FILM           may it be handed over? And the report of what was checked, by whom
```

1. `cel line round FILM`. The programs look first; they cost nothing. A shot that a program stops is shown to no checker. The others are cut into cards, and small checkers answer one narrow question each. What one checker names goes to a second one, among healthy cards. What both name goes to a **judge**, a stronger reader who tests every claim before anybody gets an order: small checkers stumble over mirrors, wipes, twins and changes of place. Is something odd in your film and meant ("the two sisters look exactly alike")? One sentence each in `about.json`, `"special"`: the judge reads them.
2. It writes **orders**: one page for one helper, for the first station at which a piece is stopped, with the pictures of the fault, what the film wants there, what to read, and the gate to pass.
3. Give every order to a helper of its own with nothing but *"Read PAGE and do exactly what it says."* In Claude Code: the agents `drawer`, `planner`, `sound-maker` of this plugin, several at once. Elsewhere: any model with a shell; which one, says `cel mode FILM`. Alone: do the pages yourself, one after the other.
4. Whoever hands in: `cel line back FILM NAME "what they said"`. Their shots are measured, and what comes next for them is written at once. Nobody waits for the others, and what is out with somebody is not handed out twice. Hands in and says that a gate is wrong? Look, they are often right.
5. When nobody is out any more, the next round. What was drawn anew opens its gates by itself, everything else keeps its result and is not paid for twice.

**A finished film that is repaired:** `cel line orders FILM by=kind`. One page for all faults of one kind (all mouths, all jumps, all "how did they get there") instead of one for every shot. Measured on a film of 202 shots: 62 faults became eight jobs of 15 to 45 minutes. Look at the pictures of proof yourself before you hand them out.

Go on until `cel line done` says OK. An empty film works too: the first orders are then the storyboards, then the grey movements, the drawings, the places, the sound.

## Who does what

| | Does | Never |
|---|---|---|
| **You, the conductor** | rounds, handing out, the client, what to do when two gates want opposite things | draw while others wait; tell a helper more than the page |
| **Planner** | one scene's storyboard | write a reason only to silence a check |
| **Drawer** | one chart, person, movement or place | judge the own drawing; change a limit |
| **Sound maker** | one scene's sound | claim that somebody has listened |
| **Checkers** | one page of cards with letters | know what was intended, or who made it |
| **Judge** | one page of claims with yes and no | excuse a picture because the script explains it: the audience has no script |

Do not wait for a whole station to finish: a shot that has passed goes on. Six to eight helpers at once, one page each; a computer with eight processors draws for three or four of them.

## The stations

plan → people → pose → drawing → motion → place → shot → sound → scene. `cel line list` prints every gate of each, what it finds and who looks. You need not remember one of them.

A fault goes to the earliest station that can repair it, and that station only. Never mend on top: a hand is wrong because the arm is, the arm because the pose is, and the pose often because the storyboard asks for something no body does.

## When a gate is wrong

It happens. `FILM/line.json`: `{"waive": {"seam 102-ann": "the white line is the edge of her apron"}}`, with the gate and the piece as the line prints them and a reason that the client may read, because it stands in the report. More than one waiver in twenty pieces: the gate is bad. Switch it off with a reason, or repair its question.

## When the client finds something

That is the dearest check there is, so it must not be needed twice. `cel line missed FILM SHOT "what the client said"` shows what every gate had said about that shot, and keeps the remark. Then:

1. Repair the shot, like every other fault.
2. Ask: **which station should have stopped it?** Is there a gate for this kind of fault? Then it was too weak: look at the card it saw. Too small, wrong moment, a question that lets one say yes?
3. No gate: can a number find it? A program. Otherwise one question with letters. How a gate is made: below.
4. Let the new gate run over the whole film, not only over this shot. The same habit made others.

Never answer a remark with a longer list for the drawer to remember.

## A new gate

**A program:** a file `NAME.py` in `scripts/gates` with `look(material, pieces)`, and one line in `assets/stations`. The limit comes from a measurement of good films, and a comment says from which.

**A question:** `NAME.json` in `assets/forms` and `NAME.py` in `scripts/gates` with `cards(material, pieces, folder)`. One thing on a card, large. The best question is a choice between several answers of which only the program knows the right one: "Which of these six is he doing?" instead of "Is the pose clear?" Then plant faults, `planted(folder)`, and ask `cel cards exam NAME`: a question that finds fewer than eight of ten or cries wolf more than once in ten is not taken in, and one that was never examined can only make a remark. **Better still, examine it on real faults,** which a client or readers have written down, among stretches that they passed: planted ones are easier. One of our questions found 10 of 10 planted jumps, and in a real film half of what it named was wrong, until the judge saw eight pictures in a row. Another found 15 of 15 planted stiff movements and 31 of 67 real ones. Write both numbers into the form, under "measured".

## What it costs

Before every question it says how many tokens; the limit stands in `about.json`, `"checkers"`. `free` runs the programs alone. In a sketch only programs look. In `high-res` three checkers see every card.

## What it does not do

It does not find everything. Blind, on an old version of a film that nobody had opened while the gates were built, it named 7 of the client's 15 complaints by itself, and 22 of 42 on the one it was built with. It missed a face that changes slowly, a collar that does not fuse with the neck, shoulders that sway. In a film drawn with this skill most of that cannot arise, because chart and storyboard refuse it. So look yourself, once, from beginning to end, before you hand over.

**On a film that this skill has not made** it knows less: no charts, no joints, no storyboard. `cel cards list` and `cel line list` print "own films only" beside every question that needs them. What remains asks the pictures (cuts, jumps, places, cups, people behind tables), and two questions, `moves` and `cutout`, are there only for such films. Questions about one person, such as `doing` and `feeling`, wait until `who.py` has found out who is where.

It does not know whether the story is worth telling, whether a joke is funny, or whether the client likes it. Show early, and ask only that.
