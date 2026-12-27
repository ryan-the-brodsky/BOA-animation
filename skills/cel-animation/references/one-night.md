# A film from held key drawings: the plan

Read when script, voices and the look are settled and many shots have to be made at once. What comes before and after: `whole-film.md`.

Contents: [the idea](#the-idea) · [what must stand before](#what-must-stand-before) · [roles](#roles) · [the order](#the-order) · [the gate](#the-gate) · [one computer](#one-computer) · [how far this is proven](#how-far-this-is-proven)

## The idea

**The unit of work is the drawing, not the shot.** 234 shots stand on 75 key drawings and 18 places. A shot is then a dozen numbers in a table: which drawing, which place, where the camera starts and ends, what the face does. While every shot was drawn by itself we made two an hour. As lines in a table it was sixty.

## What must stand before

In the film before, fifteen artists drew scenes while body, clothes and hands were still changing, and most shots were drawn two or three times. So these come first, made by five or six toolmakers at most:

1. True bodies with fixed measures, one clothed figure, the hands, the book of natural positions.
2. A face that can act on a held drawing.
3. The drawing pass for places, and the program that turns the table into film.
4. Automatic checks.
5. **One** figure in two or three poses, accepted by the client. The answer to the first one changes all the others.

## Roles

| Role | Makes | Never does |
|---|---|---|
| Director (you) | staging, both lists, order of work, last word | draws |
| Figure artist | key drawings, in the order of the list | places, layouts |
| Place artist | builds each place once, then draws over every view that is used | figures |
| Layout | one line of numbers for each shot | drawing |
| Film program | turns the table into pictures, with voices | decides |
| Gate | measures and looks at each finished drawing: yes, no, what is missing | repairs |
| Sound | cuts the voices, music, noises | |
| Critics | attack what is finished (`critics.md`) | see the plan |

Split the work by what it needs, not by scenes. Then nobody waits for a finished film, and nobody learns three trades in one night.

## The order

1. **Voices first.** Listen to what is there before you ask for money: chosen auditions held a third of the main lines already.
2. **Reduce the film** to storyboards, and out of them the lists of poses, movements and places (`systems/1-cut.md`). Sort by how many shots each one carries.
3. **The first hour: the whole film stands,** with the voices, a camera and grey stand-ins for everything that is missing. Everybody can see at any time what is there and what is not.
4. **Drawings and places at the same time,** the ones for most shots first. Each file is handed over the moment it is finished, and takes the place of its stand-in by itself.
5. **Layouts** in the order of the film, with stand-ins too. A layout does not wait for its drawing.
6. **Quiet:** what is held, what moves (`systems/6-acting-and-voice.md`).
7. **Clean-up,** then critics, then repairs (`clean-up.md`, `critics.md`).
8. **Print in between,** a strip for each shot whose line, drawing or place has changed, and nothing else (`printing.md`).

If time runs out, the most used drawings are done and the rest is known. Fewer good drawings beat a complete set of rough ones, because each of them stands on the screen for seconds.

**The film machine** reads the table (`film.json`) and does steps 3, 5 and 8:

```
python3 scripts/night/night.py sheet FILM     one picture for each shot. Also: frame, clip
python3 scripts/night/night.py check FILM     heads cut, wrong sizes, things that hover or vanish at a cut
python3 scripts/night/night.py print FILM     the shots that have changed, then the film with sound
```

**It can:** stand-ins, layers that slide with the camera, faces that act and speak, light, shadows, things that fall, dust, sparks, rain. People walk and move their hands in takes, which are made from charts (`systems/4-movement.md`). **It cannot** turn the camera, set titles, or judge a drawing. All fields: `scripts/night/Night.md`. Begin with `start.py film`, and look at `assets/example-film`: four shots, 27 seconds.

## The gate

One helper does nothing else. For each finished drawing they answer:

- **Can the face act?** `night.py gate FILM NAME` puts 18 faces on one sheet and measures them.
- **Does it stand being looked at?** Head and hands enlarged twice (`systems/3-body.md`).
- **yes** or **no, and what is missing:** `night.py yes FILM NAME`, `night.py no FILM NAME "why"`. If the drawing changes after a yes, the yes is gone, and `check` says so.

Why a person and not only a program: ours measured well before anybody had looked, and measured is not good.

## One computer

Memory is the limit, not the processor. Measured on a machine with 16 GB and eight cores:

| What we did | What happened | So |
|---|---|---|
| 20 print programs | they got 2 cores together, the system spent 3 on moving memory | |
| 10 print programs | 4.7 cores, three times as many strips a minute | add programs only while the count of finished strips goes up |
| a posed 3D figure | .7 to 1.8 GB while it is drawn, an old flat scene .1 | two or three of the big ones at a time, never more |
| handing over from one list to the next while both ran | twice the load for five minutes | the new list starts when the old one has ended |
| more helpers | slower: 72 per cent of their time was waiting, in a queue for one program | measure where the time goes, widen the narrowest door, measure again |

- System time above 15 per cent, or a load far above the number of cores, means too many programs.
- A program that grows above 1 GB and draws no posed figure probably has a leak. Look before you start the next.
- Start long tests with `wait_turn.py --nap`: they sleep while a print or a drawing wants their place, and go on afterwards.
- A pause by hand (`kill -STOP`, later `-CONT`) helps in seconds and loses nothing. Only for programs that you started, and tell the others, or somebody wakes them.
- **At the same time:** one figure, one place, layouts, sound, writing. **One after the other:** 3D pictures, printing, self tests.
- Helpers from another company have an allowance. Agree with the client how much of it the night may use, and read it before each job, not when it is empty.

## How far this is proven

The table, the lists and the numbers above are from the first hours of the first film made like this. It was not finished when I wrote this page. What it looks like as a whole, and what a client says to twenty minutes of held drawings, is open.
