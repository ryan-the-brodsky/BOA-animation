# One scene, 20 to 90 seconds

> **Archive.** This was an older way of working, kept for its cases and reasons. Now in force: SKILL.md. Where the two differ, the systems pages win.

From idea to finished file. The first time, one minute (26 shots, two places, three characters) took six hours: a quarter of it before anybody else had seen a moving picture, three quarters repairing what readers and tests found.
With a working engine and this page it is much less. Each step ends with a gate. Do not start the next step until it passes.

## 1. Know the film (15 minutes, no drawing)

Skip this if there is no film around your scene.

- Look at finished frames as contact sheets (`filmcheck.py sheet`). Write down frame size, frame rate, loudness, palette, line weight, paper, how often the camera moves, how long shots last.
- Find the exact frame where your scene goes in. Look at the shots on both sides.

**Gate:** you can say what the shot before ends on and what the shot after starts with.

## 2. The story on one page

- One sentence for the idea. Then: what does the main character want, what stands in the way, what does it cost, how does it end?
- **One object and one shape carry the story.** A ring and a heart, a cup and its steam. They come back in almost every beat, so the viewer always has something to follow. Draw the object with one function, everywhere the same.
- Then one row per shot: start frame, length, what changes, what the viewer looks at, sound. 20 to 25 shots a minute, or 10 to 12 for a smaller model. Three characters and two places at most.
- Plant the last joke early: one glint and one look, a few seconds before it is needed.
- The biggest moment gets a wind-up, one frame of contact and a consequence that stays on screen.

**Gate:** the table tells the story without the words "he says", and the lengths add up exactly.

## 3. The style sheet

Do this before you pose anything, or every shot copies the mistake. `look.md` has the method: three faces of the film on top, yours below, same size, ten differences written down as shapes, then removed.

**Gate:** you cannot name a difference in line, colour or paper at the size of a third of the picture.

## 4. Every shot as two or three pictures

- Draw the poses each shot is about. Look at them in order as one sheet, small, with the sound off.
- Whole arms from the first picture on.

- Where people talk: `dialogue.md`. For everything else ask the four questions of `continuity.md`: because of what, what is left behind, where is everything now, is it still the same thing?

**Gate:** the sheet reads as a story. Show it to a stranger now, before you move anything. A mistake in the story costs minutes here and an hour later.

## 5. Movement

`one-shot.md`, steps 4 and 5, for each shot. Four to sixteen drawings a round, never a whole shot. One change at a time.

- Hold still on purpose: one thing moves, then it rests (`quiet.md`). Acting changes on twos, camera and fast arcs on ones, everything else holds.
- Read the whole scene once as drawings in a row (`filmcheck.py drawings`), one line for each shot: what moves, how it starts, how it ends. Stills never show a head that flips or somebody who glides.
- Fast camera moves need several drawings averaged along the way, but only where the picture travels more than about nine pixels a frame.
- A shake goes out in two frames, is back by the fourth and has one small rebound. Longer shakes strobe.

**Gate:** no hand floats off its cuff, nothing covers a face by accident, left stays left across a cut.

## 6. A fresh reader

Two stills a second, plain numbers, neutral folder name (`filmcheck.py blind`). Ask for the story beat by beat, the objects that matter, every moment of confusion, every drawing mistake. Explain nothing.
For faults in the drawing, two others get `scripts/reading.py SCENE.mp4 --out FOLDER` (`checking.md`).

Ask which joke went by too fast. You know what is coming, so you always cut a joke too short.

**Gate:** the reader gets the main turn and the last beat without help. If not, change the picture, not the question.

## 7. Sound from the same frame numbers

`sound.md`. Picture and sound read one cue table. Give each character a tune and let the biggest gag stop the music. Make a beat a whole number of frames: 144 beats a minute at 24 frames a second is exactly 10.

**Gate:** a program finds an attack within one frame of each hit, and the loudness matches the film.

## 8. Print, test, deliver

`printing.md`. Even frames first: at half time you have a complete draft made of finished art, and something to show. Look at the first printed frame of every long job before you leave it alone.

**Gate:** every test was run on the final file, and what failed is written down.

## A plan for two hours with a working engine

| Minutes | Work |
|---|---|
| 0 to 15 | Steps 1 and 2. Send the client the one sentence |
| 15 to 30 | Style sheet, characters and place checked at full size |
| 30 to 55 | Every shot as two or three pictures, first stranger |
| 55 to 90 | Movement. After 60 minutes: ten finished seconds to the client |
| 90 to 105 | Sound, second stranger |
| 105 to 120 | Repairs, print, tests |

## What was worth its time and what was not

Worth it: the style sheet, the fresh readers, tests that were tried on a known fault first, contact sheets (about fifty of them), the last beat after each hit.

Not worth it: a camera that moves without a reason, free-floating arms, a third story line, smoothing things that nobody looks at, a fourth round of repairs. Two reader rounds and three rounds of repairs, then stop.
