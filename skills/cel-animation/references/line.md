# The studio line

A film gets good when every piece of it is looked at by somebody who did not make it, with one question at a time, and when what is wrong goes back to the place where it went wrong. The line does that by itself. Of 252 remarks of one client on two films 95 in 100 could have been found by a program, by one narrow question, or by a stranger who watches. Only 5 were taste.

## A round

```
cel line round FILM          measures what is new or changed, asks the checkers, writes the orders
cel line verdict FILM GATE KEY yes|no|small   you have looked at a claim large: is it right?
cel line hints FILM          what is only a hint, as a table: each wants a yes, no or small
cel line back FILM NAME "…"  a helper has handed in: what comes next
cel line FILM                where everything stands
cel line done FILM           may it be handed over? And the report of what was checked, by whom
```

1. `cel line round FILM`. The programs look first; they cost nothing. What they let through is cut into cards, and small checkers answer one narrow question each. What one names goes to a second one, among healthy cards, and what both name to a **judge**, a stronger reader: small checkers stumble over mirrors, wipes, twins and changes of place. Something odd is meant ("the sisters look exactly alike")? Into `about.json`, `"special"`, for the judge.
2. It writes **orders**: one page for one helper, for the first station at which a piece is stopped, with everything they need.
3. **Look at the claims large, in the running film, say `verdict` to each, then hand out:** of sixty that a judge had kept, about half were wrong. A "no" is off the list and the order until the piece changes, a "small" may stay. **Hints too:** `line done` refuses while one has no answer (necks that no ruler has measured and hands with 5 to 7 of 10 stand on sheets, one sentence for each) (page 0).
4. Give every order to a helper of its own with nothing but *"Read PAGE and do exactly what it says."* In Claude Code: the agents `drawer`, `planner`, `sound-maker` of this plugin. Elsewhere: any model with a shell; which one, says `cel mode FILM`. Alone: do the pages yourself.
5. Whoever hands in: `cel line back`. Their shots are measured, and what comes next for them is written at once. What is out with somebody is not handed out twice. They say a gate is wrong? Look, often it is.
6. When nobody is out any more, the next round. What was drawn anew opens its gates by itself, nothing else is paid for twice.

**A finished film that is repaired:** `cel line orders FILM by=kind`: one page for all faults of one kind instead of one for every shot (on a film of 202 shots 62 faults became eight jobs), and `by=drawing`: one page for all faults of one drawing, wherever it stands, if the register says what draws whom. Ask before you hand out: the pages for single shots go away.

**The last look.** Before a film goes out `cel line done` lays out three pictures of every scene at full size (`out/line/last-look`), the weakest shots first, and wants the worst fault of each scene in words. "Nothing" needs a reason.

Go on until `cel line done` says OK. An empty film works too: its first orders are the storyboards. `cel line next FILM` names the one next step, and in Claude Code hooks keep the order: `guard.md`.

**The weakest first.** The first round after a print of the whole film ranks the shots: one picture of each, in blind pairs, four looks each, and the best few of an earlier film among them as the measure (`cel rank FILM`; about 2,700 tokens a shot, out of those of the round). The weakest tenth are hints, and a place that drags all its shots down is one of its own: one badly painted room made four shots the weakest of a film while everybody was looking for faults in people. Answer them before you hand out the second round. When a third of the film is new, it is ranked again.

**What is new,** the old shot above and the new one below with the sound of the old cut, lies in `out/whats-new.mp4` after every print: for the client's phone.

## Who does what

| | Does | Never |
|---|---|---|
| **You, the conductor** | rounds, handing out, the client, what to do when two gates want opposite things | draw while others wait; tell a helper more than the page |
| **Planner** | one scene's storyboard | write a reason only to silence a check |
| **Drawer** | one chart, person, movement or place | judge the own drawing; change a limit |
| **Sound maker** | one scene's sound | claim that somebody has listened |
| **Checkers** | one page of cards with letters | know what was intended, or who made it |
| **Judge** | one page of claims with yes and no | excuse a picture because the script explains it: the audience has no script |

**How many at once?** The line says it below the orders: one drawer for each place of the drawing queue (3 GB of memory), less what draws already. With nine on five places 225 of 343 pieces stood in line. Planners and sound makers come on top.

## The stations

plan → people → pose → drawing → motion → place → shot → sound → scene. `cel line list` prints every gate of each, what it finds and who looks.

A fault goes to the earliest station that can repair it, and that station only. Never mend on top: a hand is wrong because the arm is, the arm because the pose is, the pose because the storyboard asks for something no body does.

## When a gate is wrong

It happens. `FILM/line.json`: `{"waive": {"seam 102-ann": "the white line is the edge of her apron"}}`, with the names as the line prints them and a reason that the client may read in the report. More than one waiver in twenty pieces, or `worth` says it is mostly wrong: switch the gate off with a reason, or repair it.

## When the client finds something

What they write on the screening page becomes an order by itself (gate `notes`), and it stands until they have an answer: `cel screening answer FILM NOTE done "what is different now"`, or `meant "why it stays"`.

That is the dearest check there is, so it must not be needed twice. `cel line missed FILM SHOT "what the client said"` shows what every gate had said about that shot, and keeps the remark. Then:

1. Repair the shot. **Which station should have stopped it?** There is a gate for this? Then it was too weak: look at the card it saw. Too small, wrong moment, a question that lets one say yes?
2. No gate: write an attempt for it in `scripts/attempts.py` and see it get through (`cel evals try`, `systems/0-elements.md`). Can a tool make it impossible? Can a number find it? A program. Otherwise one question with letters.
3. Let the new gate run over the whole film: the same habit made others. And over every earlier film that is not out yet: `line missed` names them. One that is out says so in its `about.json`, `"out"`.
4. **Films begun before a question came are only told.** `"begun"` in `about.json` is written by `start.py`; a gate asks `material.newer(M, DAY)` and gives an older film a hint, never a refusal.

Never answer a remark with a longer list for the drawer to remember.

## A new gate

It has a cell in `assets/elements.json`: what it looks at, and what can be wrong with that. **A program:** a file `NAME.py` in `scripts/gates` with `look(material, pieces)`, and one line in `assets/stations`. What is in a shot it asks `register.rows(material, shot)` and does not search the picture. The limit comes from a measurement of good films, and a comment says from which.

**A question:** `NAME.json` in `assets/forms` and `NAME.py` in `scripts/gates` with `cards(material, pieces, folder)`. One thing on a card, large. The best question is a choice between several answers of which only the program knows the right one: "Which of these six is he doing?" instead of "Is the pose clear?" Then plant faults, `planted(folder)`, and ask `cel cards exam NAME`: a question that finds fewer than eight of ten or cries wolf more than once in ten is not taken in, and one that was never examined can only make a remark. **Then examine it on real faults:** planted ones are easier. Keep what a client or reader has named as `NAME_old.png` and the same place after the repair as `NAME_new.png`, and ask `cel cards exam NAME pairs=FOLDER`. One question found 13 of 13 planted seams and 2 of 62 real cuffs. It asked whether something is good. The next one asked what is drawn there, and found 52. Both numbers belong into the form.

## What a check is worth

`cel line worth FILM [FILM2 …]` prints one row for each gate, best first: pieces looked at, named by the first checker, kept by the second and the judge, your verdicts, and the tokens for each true fault. Without verdicts it has to believe the judge. Keep `FILM/accounts.json`, the sums, when you put a film away.

**First a sample.** A question with more than 90 new cards shows the 60 that stand longest. If the judge keeps two of them, or you say yes to one, the others follow. If not, the question rests for this film and holds up nobody. `cel line round FILM only=NAME all` asks everything all the same.

What a round may cost stands in `about.json`, `"checkers"`; what stands longest goes first, the rest waits. `free`: only programs, and what checkers have answered already, also if somebody started them by hand. In `high-res` three checkers see every card.

## Viewers without a list

Every gate asks what somebody has thought of before. The last look before a film goes to the client, and the first at somebody else's, asks nothing: `cel viewers make FILM`, `run FILM`, `list FILM`. Each viewer sees two to three minutes on contact sheets with the words and says what threw them out of the story. On a film of 344 shots nine of them made 87 claims for 1.6 million tokens, about 180,000 each; of the 74 that were new about 60 were right, and half were of a kind that no gate asks for: a plan told backwards, a last line said to the wrong person. The round never calls them, you do.
Look at each claim large, then `cel line verdict FILM viewers KEY yes|no|small`. Until then it is a remark; after a yes a fault with an order. The report says who has watched, when, and what has changed since. `make FILM again` sends other viewers: how much both find says how much is still unseen.

**Faces, one person at a time.** Viewers name again and again a face that does not fit the moment. `cel viewers make FILM faces`, then `run` and `list`, gives one reader one person: nothing but this face, shot after shot, with the words beside it. On a film of 22 minutes 18 were named, 8 right, 6 small, 4 wrong, for 121,000 tokens: half the price of a viewer. The verdict: `cel line verdict FILM oneface KEY yes|no|small`. Of a film of which there is only the file, `cel who` must first read where everybody is, and `cel who names FILM` asks on one page who is who.

## What it does not do

It does not find everything. Blind, on an old version of a film that nobody had opened while the gates were built, it named 7 of the client's 15 complaints by itself, and 22 of 42 on the one it was built with. It missed a face that changes slowly, a collar that does not fuse with the neck, shoulders that sway. In a film drawn with this skill most of that cannot arise, because chart and storyboard refuse it. So look yourself, once, from beginning to end, before you hand over.

**On a film that this skill has not made** it knows less: no charts, no joints, no storyboard. `cel cards list` and `cel line list` print "own films only" beside every question that needs them. What remains asks the pictures (cuts, jumps, places, cups, people behind tables), and four questions are there only for such films: `moves`, `cutout`, `stillthere` (it lays every shot beside an earlier one of the same place: what is gone, new or elsewhere though nobody has touched it?) and `silentlips` (whose lips talk where the column `says` of `shots.csv` has no words? Listen before you repair: the list may have forgotten a line). Questions about one person, such as `staging` and `feeling`, wait until `who.py` has found out who is where. Without a storyboard `feeling` knows only what the column `what` says somebody feels; for the rest there are the readers of faces.

**A film with a machine of its own** can say more than its file: a program of yours writes `shots.csv`, `register/SHOT.json` (`scripts/register.py`) and `joints.json` (`scripts/swarm.py`) out of what that machine knows. Then the gates of the register run, and the checkers look at arms, hands and necks. Take the names from the drawing, not from the picture: a portrait knows its chin, a kit that draws hands can report each one. **Nothing to ask is not passed:** what the register leaves out stays open with the sentence that is missing, and `unfound` names whoever is in the picture and is shown to nobody. A question that such a film cannot answer goes off with a reason, in `line.json`.

It does not know whether the story is worth telling, whether a joke is funny, or whether the client likes it. Show early, and ask only that.
