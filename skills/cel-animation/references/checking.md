# Checking animation

For your own film or for somebody else's. You cannot watch at speed. You read frames, you measure, and you ask strangers. Each of the three finds things the others miss.

Contents: [a clip is sent to you](#if-somebody-sends-you-a-clip-is-this-all-right) · [who finds what](#who-finds-what) · [two readers, two kinds of pictures](#two-readers-two-kinds-of-pictures) · [the first viewer](#the-first-viewer) · [trying a check](#trying-a-check-before-trusting-it) · [the client finds more](#when-the-client-finds-what-no-check-found) · [what has changed](#after-a-round-of-repairs-what-has-changed) · [is the note right?](#before-you-repair-is-the-note-right) · [grading](#grading) · [the form](#the-form)

## If somebody sends you a clip: "is this all right?"

1. `python scripts/filmcheck.py all FILE look`: runs every check but `focus` once and fills the folder `look` with the pictures you need and a form, `look/look.md`. (For up to 5 minutes. A longer film goes scene by scene with the single commands: `movie`, `shots`, `joins`, `sheet`, `pops`, `steps`, `slides`, `stiff`, `life`, `flicker`, `holds`. `focus` you call by itself, on the finished print: it takes about a minute for each minute of film, and a small copy hides soft places or invents them.)
2. **Fill in the form, line by line, before you write a word of the answer.** One line for every shot, every cut, every hand, every movement. This is the whole trick: in our tests the readers who only looked for "something wrong" walked past a cup that changed hands and a thumb on the wrong side, although both were on their sheets.
3. For every doubt step through it, large: `… sheet FILE a.jpg w=640 cols=4 1200-1240/2`, and crop hands and eyes with `box=`.
4. Write it down (form below). Only what you have seen large.

Four excuses that were wrong in our tests:

- "The light changes because it is a new set-up." A cut explains a new framing. It does not explain daylight in the middle of the night.
- "It is a jump of two frames, perhaps a shake." If light and dark take turns, it is flicker, and it goes on longer than the one place you noticed. Look at the frames before and after.
- "Her face is different, it is another drawing of her." A closer picture shows more lines. That is not a fault. Compare shape of head, hair, clothes and colours instead.
- "Perhaps the hand belongs to the story." Then somebody would react to it, and it would have an arm. Report it.

Do not stop when the programs are content. They find what changes too much or too little. They do not see a wrong thumb, a third arm, or a joke nobody understands.

## Who finds what

| Way of looking | Finds | Misses |
|---|---|---|
| Your own eyes on sheets | story, staging, style, half of the hands | whose hand it is (you know), things that last four drawings |
| Every second frame, large | hands that cross bodies, skips, wrong in-betweens | nothing much, but it is slow. Use it on gestures |
| The gate of the engine | frames that do not draw, holes, jumps, shimmer in held drawings | everything that is drawn cleanly and wrong |
| Reading all arms from the code | elbows outside the picture, third arms, stubs | thumbs, beauty, meaning |
| Pops, flicker | one-drawing faults, strobing, unsafe flashes | slow slides, wrong but steady things |
| Focus (`filmcheck.py focus`) | a background that turns soft for some pictures at every rest, because a near camera enlarges its finished picture | what is soft all the time, and everything that moves |
| Steps | a cup that vanishes, a pose without a drawing in between | everything that changes while the camera moves; and it names fifty meant places for every fault |
| Slides, life (`filmcheck.py slides`, `life`) | somebody pushed along like a chess piece; a listener who is one single drawing; one arm that moves on a grey body | everything while the camera moves, and whether somebody ought to move |
| Stiff (`filmcheck.py stiff`) | somebody who glides, rises, sinks or comes towards us with head, chest and arms as one piece, although the mouth talks and the legs walk; also while the camera moves | a figure smaller than about 5 per cent of the picture, a slide of fewer than three drawings or a very slow one, a figure that slides while the camera follows it exactly |
| Marks on head, shoulders and hips, from the code (`assets/kit/marks.py`; the gate of the kit runs it) | the same fault where `stiff` is blind: small figures, slow glides, a camera that goes along | a body that tips over like a board, arms, faces |
| Movement reader (`drawings`, `assets/templates/movement-reader.md`) | hands that are suddenly there, people who glide instead of walking, bodies like photographs under a talking face | what is wrong in every drawing alike |
| Two versions compared (`changed`) | what a repair moved elsewhere, and what has to be read again | whether it is better |
| Reader 1: nine drawings and the largest steps (`reading.py`) | arms, furniture, sizes, jumps without a push | small things: fingers, eyes, seams |
| Reader 2: one drawing, enlarged (`reading.py`) | grips, hands, eyes, seams, things that float | whatever is wrong in another drawing, and all movement |
| First-time viewer | where the story is lost, jokes that pass too fast, dead stretches | small drawing faults |
| Critic who knows the film | joins, continuity, where the old version was better | what everybody close to it has stopped seeing |

On our film six blind readings looked at about 9,900 pictures, many of them twice, and named about 170 places. The arm program then read 3,401 arms and named 22; four shots were redrawn because of it that every reader had passed. The last critic still found wrong thumbs that both had missed. Then five readers went through every tenth frame of the finished film and wrote 83 notes. After those were repaired, eight others read every drawing in a row and wrote 128 more. So use all of them, in this order, and repair in between.

**A still picture hides three things:** a change that takes one drawing (also a body that flips over when only the head should turn), a body that does nothing for five seconds, and somebody who moves without steps. For those you have to read the drawings in a row. `steps`, `life` and `slides` point at one of the three each. If a film is right in every picture and dead when it plays, start with these.

**In a film of held drawings (`systems/6-acting-and-voice.md`)** `life`, `holds` and the movement reader name many people who stand still on purpose. Then ask three things of each: does the pose carry the line, does the face act, does somebody who is touched answer? Three times yes is no fault. Travelling as one stiff piece always is one.

**`slides` is not enough for the third.** It finds only a drawing that travels completely unchanged; one talking mouth, and it is silent. `stiff` asks how much of the change one single shift, turn and zoom explains. People bend, cardboard does not.

- A person, an animal or a hand that travels as one stiff piece is always a fault, whether sideways, up, down or towards us. Things and the camera are not. If the red box holds nothing but a head in a close-up, look at what neck and shoulders do.
- An exception for a figure is never granted by the person who drew it, nor by the one who checks it. It goes to the client, with the picture.
- Read the line that begins with `Read:` before you believe an `OK`. It says how many pictures and shots it has really seen, and how many drawings it could measure.

## Two readers, two kinds of pictures

Every hand-in is read by two agents who did not draw it, do not know your worries and are of different make. `python scripts/reading.py CLIP.mp4 --out FOLDER --story FILE` makes all they need: the pictures of every shot and two pages to hand out, `task-strip.txt` and `task-large.txt`. Answers come back as tables with the same columns (clip, frame, person, fault, where, grade).

| Reader | Gets | Is good at |
|---|---|---|
| 1 | nine small drawings of the shot, and its three largest steps, before beside after | both arms, furniture, size, who sits where; what has moved and what pushed it |
| 2 | one drawing, whole and in two enlarged halves | hands, grips, eyes that look past each other, seams, things that touch |

**Why not the same pictures for both?** We tried it on 16 scenes with 17 known faults, with fresh readers who knew nothing:

| | Nine small | One large | One large and its halves |
|---|---|---|---|
| Known faults that one reader finds | 77 per cent | 57 | 53 |
| Further faults that two readers agree on, of 22 | 8 | 9 | 11 to 14 |
| Two readers together, of all 39 | 26 (both nine) | 22 (both one) | 25 (both halves) |

Nine for one reader and the enlarged one for the other: **31 of 39**, at the same price. One good large drawing instead of nine is worse, because faults live in different drawings of a shot. Enlarging finds other things and not more. Sixteen scenes for one reader were no worse than four.

*How far this can be trusted:* a small test, 42 chances for each way, so less than 15 points of difference is chance. Most of the known faults had once been found by readers of strips, which favours nine. The direction is safe, the size is not.

**Movement needs a question of its own.** In that test somebody shot up behind a desk like a lift, the first thing the client had seen. None of the 13 readers of that shot reported it, not even the five who had nine drawings of it. Two described both heights and did not say that there was a jump. So reader 1 answers for every pair of steps, also when all is well: *what has moved since the drawing before, how far, and what pushed it?* A body that rises, sinks or slides without a push is a fault. The first fresh reader who got the pairs and this question named the lift at once, with grade 3 and "pushed by nothing", and two hands in another shot that were swapped in one drawing. That is one reader and six scenes, a good sign and not yet a proof.
It does not replace the measuring: a glide in many small steps has no large one. Run `stiff` as well.

Rules for all readers:

- **One question each,** and only pictures. `filmcheck.py blind` makes numbered pictures for that and keeps the key apart. For a story it is another reader and another question: the first viewer, below.
- **No limit to the number of faults.** "At most three" hides the fourth.
- They do not go back after they have seen the next picture.
- Who is who is described by what one sees. A wrong description makes a right shot wrong.
- What a reader misunderstands in the story is right by definition: change the picture. What a reader says about a body is looked at first (below, "is the note right?"). When a drawing is good enough, and who may say so: `judging.md`.
- `reading.py` says where it has found cuts. A figure that jumps very far can look like a cut to it, and cuts are not shown. Look at that line, and give it your own list with `--shots` if it is wrong.

**More than two, or a fixed budget?** `reading.py critics` adds the clip and the pairs across every cut, calls several makers at the same time and lets another maker try to refute each finding: `critics.md`. The large drawing, the clip and the cuts together showed 75 of 100 faults that everybody sees; no single reader showed more than 51.

## The first viewer

*When:* as soon as a scene exists as a rough print with its voices. Now a repair costs a cut. After the inking it costs drawings.

```
captions.py FILM words.csv --shots 12 20
filmcheck.py first rough.mp4 out/set-1 words=words.csv about="scene 3 of 7 of a short cartoon" ask=mine.txt
```

The first line is for a film of the film machine. Any other film: `words=FILM.srt`, or no words. You get pages with two pictures a second and the words under them, a page of questions (`out/set-1/ask.md`), and your key (`out/KEEP-AWAY-set-1.md`).

1. **Fill in the key before anybody answers:** three or four points that must have arrived, the wrong story that would be bad, what may be missed. Afterwards one finds in every answer what one meant.
2. Your own questions stand in `mine.txt`, one in a line, at most four, about what the scene stands or falls with. Ask "What comes out of the drawers?" and not "Do you see that hitting them does not help?"
3. The reader is somebody who knows nothing: an agent started in an empty folder, a model of another maker, a person. The whole order is one sentence, "Read ask.md and do exactly what it says." An agent inside the project has read its notes; one of ours said so by itself.
4. Hold the first answer against the key. What has not arrived is a fault of the film. Change the picture, never the question.
5. After the repair ask somebody new.

*What it found:* on the last evening of a cartoon of five and a half minutes every storyboard had passed its check, and thirty helpers had looked at their own parts. Six readers, one for a scene, a minute each, retold their scenes without the script. They also named what nobody had seen: a man who floats, because his lifted foot kept its dark patch on the ground. A line about "this", spoken one shot before the thing it speaks of, so that the real clip after it seemed to come out of another film. A note, and nobody knew who had written it. Four fingers that have to be counted, and never all four in the picture.

*What it cannot tell:* movement, voices, how long a second feels. In still pictures everything that is thrown "floats". Look before you repair.

## Trying a check before trusting it

A test that has never failed is not a test. Give each one a known fault and a known good piece: a hand that skips for one drawing, a held pose, a cut. `scripts/selftest.py` does it for these tools. If you write a new check, plant the fault first. Our first sync test passed 21 of 21 cues, and also passed 42 per cent of positions that were wrong on purpose.

## When the client finds what no check found

It means that a question is missing, not a repair.

1. Write the complaint as a question that a program or a reader can answer for one picture ("can an arm do that?").
2. Build the check, plant the fault, and see it found.
3. Run it over the **whole** film. The client names two places, and there are twenty.
4. Repair all of them, run it again, and tell the client the numbers, and also that they saw it first.

A warning inside a drawing tool is not such a check. Ours was silent for two of three broken wrists, because it looked at the pose and not at the way there.

## After a round of repairs: what has changed?

`filmcheck.py changed OLD NEW shots.csv changed.csv changed.jpg` compares two versions picture by picture and names the shots that look different. Keep the old version until it has run. Three questions:

1. *Did somebody work on every shot it names?* If not, a repair in a shared part has moved something elsewhere. Look at that first.
2. *Has a stranger read the new drawings?* The artist knows what they meant, and so do you. Give exactly the changed shots, with half a second before and after, to readers who have not seen them, as drawings in a row (`filmcheck.py drawings NEW last.jpg only=changed.csv`). A repair is new drawing, and new drawing has new faults.
3. *What jumps that did not jump before?* `filmcheck.py steps NEW shots.csv new.csv new.jpg old=old.csv`, where `old.csv` is the list of the version before. On our film that left 39 places of 1,630, and one of them was a man whose shoulders appeared in the middle of a shot because of a repair.

## Before you repair: is the note right?

A reader who knows nothing sees well and understands little. One reader of ours reported aliens with "two arms too many". The order to take them off was already given when the artist looked it up: the design had four arms, and the scene with only two was the wrong one. So compare every note about a body, a costume or a thing with the model sheet or the source first. Then decide which of the two pictures has to change.

## Grading

3 = seen at once by a stranger. 2 = seen on a careful look. 1 = small.
Repair all threes. Repair twos as long as there is time, the ones at the turning points first. Write ones down and leave them.

After each repair look at the same place again, at its neighbours, and at the same kind of place elsewhere.

## The form

```
| Frames | Time | What I see | Whose or what it should be | How bad |
```

Then three lines: what was looked at and how (sheets with one picture every half second, gestures with every second frame), what was measured, and what nobody has done (not watched at speed, not listened to).

Never write "checked" for something that was only drawn, and never "no faults". Write "no faults found by" and say what looked.
