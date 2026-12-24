---
name: cel-animation
description: "Make, direct, repair and check hand-drawn 2D cel animation that is drawn in code (Python and Skia, or any other engine): one shot, a one-minute scene, or a whole episode with a team of agents. Use it whenever somebody wants an animated scene, short, episode, comic adaptation, cartoon, animatic or character acting; wants an existing animation improved, redrawn, extended or matched in style; complains that something looks like Flash or cut-out puppets (arms from nowhere, floating hands, sliding bodies, flicker, popping); asks for establishing shots, better transitions, light or sound for animation; or needs finished animation checked, printed or sent for review, even if they never say the word cel. Brings storyboard and timing-chart programs that refuse unmotivated cuts and amateur movement, posable people who are drawn in ink with clothes and correct hands, a film machine with faces that speak, checking tools for any movie file, a review page for a phone, and briefs for critics and blind readers."
---

# Cel animation, drawn in code

Every picture is a drawing made by a program: ink line, flat paint, held until something changes. The film goes through **one chain**, and each link has a form and a program that refuses what is not ready:

**storyboard → timing chart → grey figure → drawn person → film machine → checks**

Most faults are decided before anything is drawn, and there they cost a minute. Never skip a link.

## The seven systems

One page each. Read it when you get there.

| Page | Decides |
|---|---|
| `systems/1-cut.md` | why the picture changes, set-ups, camera |
| `systems/2-state.md` | who holds, wears, stands; what is left behind |
| `systems/3-body.md` | people: build, clothes, poses, hands |
| `systems/4-movement.md` | everything that moves more than a face |
| `systems/5-place-and-light.md` | places, scale, light |
| `systems/6-acting-and-voice.md` | what one wants, faces, voices, sound |
| `systems/7-print.md` | checks, readers, handing over |

**The measured limits on one screen,** studios beside ours: `references/numbers.md`.

**If two pages contradict each other, these seven win,** then the programs, then `references/`.

## A new film, from an empty folder

FILM is your folder, for example `film`. All programs lie in `scripts/` of this skill. Step 0 puts a short way to them into your folder: where a page says `chart.py make X`, type `FILM/cel chart make X`. What every file looks like: `assets/example-film`. **Copy its form, not its standard:** too little moves in it.

**How much is drawn.** Every movement from beginning to end: 12 new drawings a second for whoever moves, and after the fastest moment a new one at least every second picture for 16 pictures. Over the whole picture 16 to 20 a second, as in the studios: something is always alive somewhere. With 12 our client said "not fluid". Nothing moves for at most 15 % of the film. So plan, for 6 seconds of talk, one movement that counts and one to three small ones, and in every wide picture something with its own cause: wind, water, traffic, light. `scripts/filmstats.py` measures it.

| | Do | Done when |
|---|---|---|
| 0 | `python3 scripts/start.py machine setup FILM`: once, about a minute. It brings four packages from the internet (250 MB) into `FILM/.venv`; every program finds them there by itself. Then `python3 scripts/start.py film FILM "Title"` | both say OK or ready |
| 1 | **Story.** One page: who wants what, what stands in the way, what is different at the end. Few places (2 or 3), few people (2 to 4), every scene one sentence. Leave out what the story does not need | each scene changes something for somebody |
| 2 | **Voices.** Write the lines, record or make them, `sounds/`. No voices? The machine mumbles in their place | you know how long every line is |
| 3 | **People.** `cast/NAME.json`, a sheet of each (`chart.py new pose NAME-sheet NAME FILM`, `make`, `large`). Page 3. Painted cartoon: `scripts/toon/Toon.md` | seen large, the client said yes |
| 4 | **Storyboards.** One file for each scene, with cuts, states, lines. Pages 1, 2, 6 | `board.py check FILM` says OK; it also counts the drawings and the minutes they cost |
| 5 | **The whole film in grey.** `board.py film FILM`, `night.py sheet FILM`, `night.py print FILM`. Everything not yet drawn has a stand-in, so give every movement its `take` name in the storyboard already now | you have seen the film from beginning to end, and moved shots |
| 6 | **Places,** the ones for most shots first. `places.py shelf` has fifteen floor plans; one plan gives every direction of the camera. Page 5. Painted cartoon: `Toon.md` | sheet: feet on the ground, nothing grows out of heads |
| 7 | **Movements.** For each: chart, `check`, `test`, correct, two readers, then `make`. Page 4 | the rough clip convinces without colours |
| 8 | **Faces** and reactions. Page 6 | understood without sound |
| 9 | **Check, the swarm, print, readers, repair.** Page 7 | no line of `check` without an answer; `filmstats.py` lies in the range of the studios; both readers understand the story |

`start.py where FILM` tells what comes next. After every change of a storyboard run `board.py film FILM` again. Never edit `film.json` by hand.

**A film of five minutes:** 6 to 10 scenes, 45 to 70 shots, 20 to 30 set-ups, 40 to 80 movements with a chart, half of them small. If time gets short, make a shorter film; never hurry a movement. Let `make` run in the background while you write the next chart. Finished drawings are kept.

**Time, honestly.** A stranger with this skill made 30 seconds (six shots, 183 drawings) alone in 81 minutes. A drawing in ink takes 3 to 4 seconds on a free computer. Five minutes are 1,500 to 2,500 drawings: two to four hours of computing and, with four or five helpers, about a day (calculated, not tried).

## What to do about each thing that moves

| What | How |
|---|---|
| eyes, mouth, brows, small turns of the head | the film machine, `changes` in the storyboard |
| a held pose | chart: `pose` |
| who talks or listens | `"lives": true` (page 6) |
| a nod, leaning in, a shrug, out of a finished drawing | chart: `bend` (`references/chart-words.md`) |
| gesture, sit, stand, walk, run, reach, fall | chart of that kind, with a take |
| a thing that is held, given, set down | one row with `held` (page 2) |
| a thing that flies | `path` of a thing (`scripts/night/Night.md`) |
| flight, a chase, a breaking wall, a shout | numbers: `references/speed-and-impact.md` |
| two people who hold each other, animals, crowds | drawn by hand: `references/drawn-over.md`, or staged so that it is not seen |

## Seven rules

1. **Look at pictures, not at code.** Open every sheet and strip. Then hands and faces, large. A tool that says OK has not looked.
2. **Cause and trace.** Every action has a cause that one sees, and leaves its end behind.
3. **Quiet, but alive.** One thing asks to be looked at, and it is drawn from beginning to end. Then it rests, while something small goes on elsewhere. Leave out what the story does not need, never the drawings in between.
4. **Another picture or no cut.** Never cut because a shot is long or a movement is hard.
5. **A row of poses, never one drawing on its way.** Trunk, preparation, breakdown, tail.
6. **One place for one truth.** Colours in the cast file, times in the chart, states in the storyboard. Nothing is typed twice.
7. **A stranger decides.** The maker no longer sees it. Every arm, hand, neck goes through `scripts/swarm.py`, after every redraw (`references/joint-swarm.md`).

## Ask the client only this

Length, deadline, whose voices, whether paid services are allowed, how much of their allowance the swarm may use (it tells the price first), what they dislike in animation, which existing drawings are the standard. Decide everything else, and say so.

## Other jobs

| The job | Open |
|---|---|
| Only a grey draft, or a finished film made better overnight, without touching it | `cel mode FILM`, `cel highres`, `references/modes.md` |
| Somebody's animation to check: "is this all right?" | `scripts/filmcheck.py all FILE OUT`, `references/checking.md` |
| A finished film to improve, extend, match | `references/remake.md` |
| "It should look like that series" | `references/look-study.md`, `references/look.md` |
| Something looks wrong and you do not know why | `scripts/faults.py find "what you see"` |
| Before a difficult action | `scripts/faults.py before "she takes the glass"`, `scripts/natural.py show GESTURE` |
| Hands and arms in your own drawing code | `references/arms-and-hands.md`, `assets/kit` |
| Draw a view by hand over the model | `references/drawn-over.md`, `references/clean-up.md` |
| Seams between hand, sleeve and collar; figures in soft paint instead of ink | `references/soft-renderer.md` (`scripts/soft`) |
| A cartoon that your own code paints with a brush | `scripts/toon/Toon.md` |
| Room, street or house for many shots, built in 3D | `scripts/places/Places.md`, `references/places.md` |
| Somebody leans, two people touch, a table is in the way | `references/bodies-in-3d.md`, `references/natural-poses.md` |
| A drawn transition between two scenes | `references/transitions.md` |
| Many shots with a team of helpers | `references/team.md`, `references/one-night.md`, `references/whole-film.md` |
| Readers and critics of several makers | `references/critics.md`, `references/judging.md` |
| Longer about acting, sound, printing | `references/acting.md`, `references/sound.md`, `references/printing.md` |
| A case study, documentary or explainer with real clips and words on the picture | the chain as usual. A line whose `who` is nobody in the scene is a narrator, and may run over cuts. Clips on a drawn screen, titles, signs: `scripts/toon/Toon.md` |
| A project of many weeks: who is who | `scripts/bible.py`, `references/project-folder.md` |

All commands: `scripts/README.md`. Texts to hand out to helpers: `assets/templates/README.md`.

## Working with helpers

Give out links of the chain, not scenes: one helper boards, one paints places, one makes charts. All work on the same FILM folder, each on their own files, and everything that draws or prints goes through the queue, `scripts/wait_turn.py`; `--job=SHOT` is their clock, 45 minutes a shot. A brief is one page: the shot, the page of the system, the files, and "look at the strip, large, before you hand it in". A reader never sees the brief.

## If something does not work

- `CANNOT RUN` and `LOOK` say what is missing. Read all of it before you change anything. Known gaps: `references/open-points.md`.
- The programs do not know a case of yours? Put the reason in `meant` (storyboard) or `without` (chart), as a sentence of the story.
- Three tries and the movement is still wrong: stage it differently. Another angle, the moment before or after, the face of the one who sees it.
- New kind of fault? Ask which of the seven systems should have stopped it, and add the test there.
- On a new computer run `scripts/selftest_boards.py draw` and `scripts/selftest_night.py` once.

## Handing over

Where to watch it; what is new; what was checked and how; what is not good yet, with the time; **what nobody has watched or heard**; what it cost. `assets/templates/report.md`.
