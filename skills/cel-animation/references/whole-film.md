# A whole film

For an episode, a short of several minutes, or a comic to adapt. You are the director. Your work is to decide, to hand out, to look, and to put together. If you draw most of it yourself, it will not be finished.

**The order of a film stands in `SKILL.md`, the systems in `systems/`.** This page is for a long film with a team: script, voices, shot list, look, readings, joining, records.

Contents: [before you start](#before-you-start) · [phases](#phases) · [the timeline](#the-timeline) · [what you keep yourself](#what-you-keep-yourself) · [why one artist for each scene lost](#why-one-artist-for-each-scene-lost) · [what it took](#what-it-took) · [folders](#folders) · [decisions for the client](#decisions-for-the-client)

## Before you start

- Read the source completely, once for pleasure and once with a pen. Write ten sentences: who wants what, where it turns, how it ends. Keep them. At the end you compare them with what a first-time viewer tells you.
- Write down what the client dislikes, in their words, and put it at the top of the house rules.
- Is it somebody else's work? Then make checksums and work in new folders (`remake.md`).
- Is material private (an unpublished comic, voices, a cast)? It stays on this machine and in this project. Say so in every brief.

## Phases

Do not start a phase before the gate of the last one, except where it says "at the same time".

**1. Script and voices.** The recorded voices set the time. Without recordings, use a rough reading (a system voice will do) with real pauses, and say that it is a placeholder. Every line gets its first and last frame in one table. When the recordings come later, `scripts/boardtime.py` moves a finished storyboard to them.
*Gate:* the film can be heard from start to end in the right length.

**2. Shot list.** `assets/templates/shots.csv`: name, scene, place, hour, who, length, what changes, what the viewer looks at, sound. Mark the five moments that carry the film. They get the most time and the best drawings.
Read it against the source once more, page by page: who is there, what hour it is, who knows what. Two wrong facts in a shot list cost more than twenty rough drawings.
Then reduce it to set-ups, movements and places: the storyboards (`systems/1-cut.md`).
Check that your tools can draw what the script needs (somebody walks towards us, a crowd, rain, stairs). What they cannot draw is staged differently now, or built first, by a named person. Leave out what the story does not need. What it needs gets a chart (`systems/4-movement.md`): never cut round a movement because it is hard.
Add what a comic leaves out: where we are, how people enter and leave, what happens between two panels, who listens. A panel is a moment and a shot is a change, so one panel often becomes two or three shots, and some panels become none.
*Gate:* each scene can be told in one sentence, and each change of scene has an idea.

**3. Look, people, places.** One artist, or you. Style sheet (`look.md`), engine or kit, then each character as front, three-quarter, back, six mouths, five faces, hands, the arm function. Each person's body once, with fixed measures (`bodies-in-3d.md`). Each place as one function, with a floor plan, the ones behind many shots built and painted once (`places.md`), and one table of light by the hour.
*Gate:* one finished shot at full size that you would be proud to show. Show it, and let the client say yes before anybody draws the next one. Bodies, clothes and hands are finished now and not later (`one-night.md`, "What must stand before").

**4. Rough film.** The whole film with voices, camera and stand-ins, in the first hour of drawing (`one-night.md`, "The order"). Where a grey shape does not tell the story, take a thumbnail. This is the cheapest version of the film and the best moment to change the story.
*Gate:* a stranger tells you your ten sentences (`filmcheck.py first`, `checking.md`). Send it to the client.

**5. Drawing.** Roles, order, gate and what one computer carries: `one-night.md`. How a helper is briefed and answered: `team.md`.
Before you start, count: key drawings, places, hours, printing time, room on the disk (as a rule of thumb 1 GB for each helper, and three times the size of the finished film). Every line of both lists has a name behind it.
*Gate per scene:* its gate passes, you have looked at the pictures, and two readers of different make have read it (`scripts/reading.py`, `checking.md`). What "good enough" means: `judging.md`.

**6. Print as you go.** The moment a shot is approved, its strip is printed at full size in the background (`printing.md`). Do not wait for the last one. Printing is the longest single job on one computer.

**7. Reading rounds.** Four kinds of reading, each by fresh eyes, each finds what the others walk past. A round of repairs follows each one, the worst first.

1. *When two thirds are printed:* hand readers for parts of the film, one first-time viewer for the whole, one critic for each third (`checking.md`).
2. *When every shot exists: the movement.* `filmcheck.py drawings` puts every new drawing once on a sheet, 36 on a page, and one reader for each three minutes reads them like a text (`assets/templates/movement-reader.md`). Ours needed 11 to 17 minutes and wrote 128 notes and 46 wishes for life. All eight said the same: single gestures, faces and things are good, but bodies and listeners take no part, heads turn round in one drawing, and people glide when they change place. Five careful readers of every tenth frame had passed most of these places earlier the same night, because on a still nothing is wrong. **We did this last. Do it before the last round of repairs**, because its answers need new drawings and not corrections. In a film of held drawings, ask it differently (`checking.md`).
3. *Then the whole film, every tenth frame, large,* one reader for each four to five minutes. Ours found 83 places, 11 of them serious, after every other check had passed. Few were wrong hands by then. Most were things that did not agree between two shots: a jacket on another chair, somebody who stands in one shot and sits in the next, cups that vanish, another wall behind the same table.
4. *After the last big round: only what changed.* `filmcheck.py changed` compares the new version with the one before and names the shots (`checking.md`). Ours had touched 119 of 365. Four readers got only those, as drawings in a row, and needed 6 to 8 minutes each. They wrote 43 notes, none of them serious. A short round took care of all but five, and those went on the list of known small faults.

Repair the serious ones, look at the repairs, then stop. Leave an hour for printing what changed, sound for what moved, joining, tests and smaller files for the phone.

**8. Join, test, hand over.** Safety copy as soon as every frame exists. Then final tests, review page, report.

## The timeline

- Shots have names, never numbers. A program works out first frames from the order. Then a new shot in the middle renumbers nothing.
- Keep a function that translates: shot and frame inside it to film frame, and back. Everybody uses it, sound included.
- When there are two countings (old and new film, or film and scene clock), always say which one you mean. One look-alike frame number costs ten minutes.
- Voices never move. Extra time comes only from new shots between old ones. Inside a line of dialogue nothing gets longer.

## What you keep yourself

These fall between two helpers, so one person holds them for the whole film: **light by the hour, scene changes, sound, continuity of clothes and things, the list of frames, printing, and the last word on every hand.** Something that appears in two scenes (a phone, a glass, a door) is one function. At every change of scene, compare the last and the first picture yourself.

For every room that more than one shot uses, keep one page: a floor plan with who sits or stands where, what lies on the table, what hangs on which chair, which wall is behind whom, and what changes at which shot. Compare the wide picture and the close pictures of the same table with it, side by side, before the first reading. It is ten minutes for a room, and it would have saved us most of the 83.

Decide the clue in plain sight, if the story has one. A double, for example, can be told from the first scene on by one colour of the clothes. Colours like that go in the house rules, with their codes.

## Why one artist for each scene lost

Our first plan gave every scene to one artist: fifteen of them, a file and an hour each, then rounds of repairs. A complete film was there in under five hours, and no two artists ever collided in a file. Still I would not do it again. **Most shots were drawn two or three times, because the shared body, the clothes and the hands were not finished when the scenes began.** Each time a shared part became better, every scene was wrong again. Meanwhile each artist had invented the shoulder anew, and at the end all bodies had to be replaced once more. The artists were not the weak point, the order of work was. Now the shared things come first, then the drawing is the unit of work, and a table turns drawings into shots: `one-night.md`.

## What it took

Records of the first night on that 21-minute film, starting from finished designs, voices and an engine. They were made with the older plan. A drawing and a printed frame cost the same with the new one, there are only fewer of them:

| What | How much |
|---|---|
| From the first line to the first complete film on the client's page | 4 hours 43 |
| From there to the seventh version, at the end of that night | 5 more hours, nearly all of it repairs after readings |
| A drawing | a quarter of a second to a second |
| A printed frame with paper and grain | about a second of one core |
| Printing on eight cores | 460 frames a minute beside other work, 1,000 to 1,300 alone: 20 minutes of film in half an hour to a little over an hour |
| Printed in all | more than four times the film, because repairs went on until the end |
| From the last new drawing to the client's page | 25 to 35 minutes. Plan an hour |

Three things that would have saved most of the second half: read the movement as soon as every shot exists once, not at the end. Count the limbs of every character in the source before the first drawing, because one had two missing through a whole scene. Print only strips in which something has changed (`printing.md`).

Starting from nothing (no designs, no voices, no engine), phases 1 to 4 come before that, and they are most of the work. Do not promise a film from an empty folder in one night. Promise the rough film.

## Folders

```
project/
  source/            the comic, script, voices. Never changed
  film/              the engine: style, pens, limbs, people, key drawings, places, the table of shots
  production/        house rules, briefs, notes for sound, critiques, lessons
  work/              pictures to look at, printed strips, temporary things
  deliverables/      only what the client gets
```

A file carries the name of its maker or its drawing in front, and never the name of a shared file. Two files with the same name in two folders once sent a tool round in circles.

## Decisions for the client

Ask before phase 3, all at once, with your proposal for each: length, language, who speaks and with which voices, whether paid services may be used and up to what amount, how close to the original drawings, music, what is private, deadline, how they want to watch (phone, computer). Then do not ask again until you have something to show.
