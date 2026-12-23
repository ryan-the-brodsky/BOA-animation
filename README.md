# cel-animation

**A skill that lets a coding agent make hand-drawn 2D animation.** Every picture is a drawing made by a program: ink line, flat paint, held until something changes. No image generator, no video model, no puppets that are pushed around.

![Four shots from the example film](assets/example-film/out/sheet.jpg)

![She stands up: every drawing is new](assets/readme/she-stands-up.gif)

It was written while one director made two animated films with Claude Opus 5.6 and GPT-6.3 Astra. The director's notes became rules, and the rules became programs that refuse work which breaks them.

## Install

```
git clone <address of this repository> ~/.claude/skills/cel-animation
```

That is all. Start a new session and ask for a film. Other agents can use it too: point them at `SKILL.md`.

It needs Python 3.12 or newer with `numpy`, `scipy`, `skia-python` and `opencv-python-headless`, and `ffmpeg`. A C compiler makes it much faster. Your agent will sort that out.

## Try

- "Make a 30 second cel animation: two people at a bus stop, and one of them decides to walk."
- "Here is my storyboard. Check the cuts before we draw anything."
- "Look at this clip and tell me what gives it away as amateur work."

Begin with 30 seconds and two people. In a trial, an agent that had never seen the skill made such a film alone in 81 minutes.

## How it works

One chain, and each link has a form and a program that says no:

| Link | What it decides | It refuses, for example |
|---|---|---|
| Storyboard | why the picture changes, who holds what | a cut without a reason, a cup that was in the other hand |
| Timing chart | every drawing of a movement | a movement that is one drawing on its way, a trunk that takes no part |
| Grey figure | the body, in 3D, with fixed bones | joints that cannot bend like that |
| Drawn person | ink, clothes, hair, face, hands | |
| Film machine | faces that speak, camera, light, sound, print | a drawing nobody has looked at |
| Checks | what the finished file shows | stiff bodies, popping things, light that pumps |

## What was built for it

These programs exist nowhere else, which is why they are in here. Anything you can install with one command is not.

- **A posable 3D body without Blender** (`scripts/stage`): people of any age and build with fixed limbs, about twenty times faster than calling Blender for each pose, because the slow part is 150 lines of C.
- **An ink renderer** (`scripts/stage`): turns that body into one drawn figure with an even line, clothes that hang and swing, and hands with five fingers.
- **A painter for places** (`scripts/places`): a floor plan in metres becomes a room or street, seen by any camera at any hour.
- **A film machine** (`scripts/night`): storyboards become a film with sound; only what has changed is drawn again.
- **Measuring tools** for any film file: stiff bodies, popping things, pumping light, jumping grain, and 37 numbers beside seven professional films.
- **A form for hands**, with single questions (left or right? palm or back? where does the thumb point?) instead of "is this good?". In our film it found ten wrong hands in about 80 finished drawings. Eight of those had passed every check before.
- **A library of 156 kinds of faults**, 100 of them with a picture of wrong beside right. An agent looks one up instead of reading about all.

## What it cannot do

- Two people who hold each other, animals and crowds have to be drawn by hand in code.
- It has no taste. It keeps the known faults out; whether a scene is worth watching is up to whoever directs it.
- Nobody has made a five minute film with it yet. Its own example film moves less than professional films do.
- Voices are yours to bring. Without any, the figures mumble.

## Contents

`SKILL.md` is the front page for the agent, `systems/` the seven pages it works by, `references/` what it reads when needed, `scripts/` the programs, `assets/` examples and forms, `evals/` five tests. `scripts/README.md` explains every command.

After a change, run `scripts/selftest.py`, `scripts/selftest_boards.py` and `scripts/selftest_night.py`. A new kind of fault should become a test in one of the seven systems, not another entry in a list.

## Whose work is in it

See [CREDITS.md](CREDITS.md). A licence has not been chosen yet, so please ask before you pass it on.
