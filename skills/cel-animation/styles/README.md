# A style of your own

**This folder is a scaffold.** It knows how a style is taken apart, measured and guarded. It does not know yours: you teach it, by collecting, picking and measuring. What you have at the end is a style kit, a skill in your own plugin, and the next film can begin with it.

Does your film need a look only once? Half an hour with [look-study.md](../references/look-study.md) is enough. Come here when you want to keep a style.

The way has been walked once, for an anime look. What went wrong then stands under the steps as *Lesson*, because that is the useful part. The kit that came out of it is a plugin of its own, `anime-elegant`, in `kits/` of the same repository.

## A style is a data picture

Measure forty shots and you get numbers, and with numbers one can be wrong and find out. Two styles in ordinary talk, read with the same rulers:

| | Anime for television | American cartoons, 1941 and 1942 |
|---|---|---|
| a body moves | **31 %** of the time | **84 %** |
| only a face moves | 27 % | 11 % |
| nothing moves at all | 35 % | 3 % |
| new drawings of a body | 3.8 a second | 11.0 a second |
| one movement | 4 drawings in 12 pictures | 22 drawings in 42 pictures |
| middle width of a line at 1080 lines | 4.2 pixels | 4.7 pixels |

![The two styles as a data picture](anime-and-western.svg)

Line and colour overlap; of all that was measured in both, the **time** separates them most. A drawing that is right in every line looks wrong as soon as it moves like the other style.

The same numbers are the guardrail afterwards. A range that was read off real work, with the number of shots behind it and the error of the reading, is one line in `profile.json`. If its rule is `refuse`, a film outside is not released.

| Question | Program in `scripts/stylekit` |
|---|---|
| How is the time spent: body, face, camera, nothing? | `bodyshare.py` |
| How do mouths speak? | `mouth.py` |
| How is a head built? | `heads.py` |
| How do neck, arm and hand run? | `outlines.py`, `handforms.py` |
| Which pen, which print, which colours? | `stills.py` |
| Do strangers believe it? | `blind.py` |
| What does the client want? | `votes.py` |

`stylekit.py` holds them together. `selftest_style.py` plants faults and shows that each one is found.

`template/` is an empty kit, `western-1940s/` a profile for comparison. **No picture, clip or sound of others is in here,** only the names of the works that were measured. Your own stills and clips lie in `bench/` of your kit, which `.gitignore` and `stylekit.py pack` leave out.

## The way in 14 steps

```
.cel/cel stylekit new watercolour-noir styles
.cel/cel stylekit where styles/watercolour-noir
```

`where` says which step comes next and what is missing for it. Whoever draws before step 5 draws from memory, and whoever tests before step 3 does not know what "right" is.

1. **Say which style, in the client's words.** Three works or more into `references.json`, and into `called` what strangers shall think they see: "frames of hand-painted feature films of the forties". You take the way of drawing and staging, never a person, a costume, a pose or a logo.
2. **Collect stills.** A hundred or more from fifteen works or more, sorted by kind of shot: `bench/stills/close/WORK__name.jpg`. First a general shelf, everything the style can be, then a small one that suits your story. *Lesson:* a pool that only looks like your story teaches its costumes, not the style.
3. **The client picks.** `votes.py page KIT` makes a page with three keys: no, good, best. `votes.py read KIT picks.json` puts the votes into the bench. From now on "right" means these pictures and nobody's memory.
4. **Lock ONE sub-style.** Many hands live inside one style. Write one into `locked` and into the hard rules of `STYLE.md`. *Lesson:* a woman's calm eye was open twice as far in one sub-style as in the next. A film that has both has neither.
5. **Take the human process apart.** Read many step by step lessons by people who draw this for a living: what they do, in which order and why. *Lesson:* two heads drawn from memory failed, the second with more polish on the same wrong drawing. The first head after 26 lessons was recognised at once.
6. **Measure line, print and colour:** `stylekit.py measure KIT`. *Lesson:* the contour in real frames has one width, however large the head. Ours grew with it. One law for the pen cured that everywhere.
7. **Measure the heads:** `heads.py grid`, `store`, `ranges`, `check`. Twelve at least, three of them read twice, so you know the error of your eye. *Lesson:* critics looked 24 times and did not mention a forehead that one person saw at a glance. A grid over **all** heads shows what one face hides. Average only what does not change when a head turns.
8. **Measure necks, arms and hands:** `outlines.py` and `handforms.py`, on real frames and on everything your program paints.
9. **Measure the time, in ORDINARY scenes.** Three works or more, a hundred seconds or more, people who talk in rooms, in `bench/clips/WORK/`. Look at a contact sheet of what you are about to measure. *Lesson:* clips from an archive of admirers are the liveliest seconds of each series, and rules made from them are wrong for the rest. A cut from the middle of a cartoon held titles, water and machines.
10. **Measure the mouths:** `mouth.py` on ten talking shots. *Lesson:* mouths that follow the loudness of the voice close on a quarter of all m, b and p; mouths that follow the sounds of the words on nearly all.
11. **Teach the drawing kit.** Your own code in `kit/`: one pen, one construction for all heads, then hair, mouths, front and side, neck, clothes. A new person is a new list of numbers. Bodies come from the posed figure of this skill (`scripts/stage`), and what it says about joints is a barrier.
12. **Blind rounds.** Yours among real frames, in random order: `blind.py cue` (what gives the imitation away?), `place` (place and marks among six), `ab` (before and after ONE change). It says how many questions it will ask and stops when the quota is gone. Write every result into `decisions.md`, the lost ones first.
13. **Close the gate.** At least one measure gets the rule `refuse` and a limit with its reason; then `stylekit.py film KIT MOVIE --json REPORT.json` in front of every export, by the guard of your film: the line `measure` in [guard.md](../references/guard.md). It ends with 1 if a number that refuses lies outside, or more than half of all numbers. Is the film meant so? `--meant ID "why"`, and the reason stands in the report.
14. **Make it a skill of your own.** Fill in `skill/SKILL.md`; `stylekit.py check KIT` refuses pictures, private paths and numbers without a source; `stylekit.py pack KIT ../my-styles` puts the kit without its workbench into a plugin of your own and prints how to install it.

What some 4,300 blind questions taught:

- **One's own favourites lose.** Whoever has drawn it no longer sees it.
- **What has won is not improved by hand.** A winning nose, trimmed by taste, fell from 10 of 10 to 12 of 20.
- **A critic sees where it hurts, not what cures it.** Hands drawn exactly as the critics advised were judged worse.
- **Only a comparison inside one round counts,** and fewer than twelve looks at each version decide nothing. One look swings by ten marks.
- **Marks show the way, places do not.** Last stays last, however much better it got.
- **The largest gain was not a face** but the staging: people in depth, one of them dark and cut by the frame.

## How a study is done

A study begins when somebody sees a fault that no program had found, and it ends with a program that refuses. Build what measures it before you repair it.

1. **The remark, in the words it was said in.** Not in your translation.
2. **What exactly is wrong, in one sentence.** Lay the drawing beside a real one, large, and say it so that somebody could measure it. As long as you cannot, repair nothing.
3. **How do people do it who draw for a living?** Construction, order, proportions. Note which source says what, and mark guesses as guesses.
4. **Trace real frames under a grid.** A dozen or more of several works, ordinary pictures, in a unit that grows with the head. Read some twice: the difference is the error of your eye.
5. **The same numbers for your own drawings,** of the outline that is really painted, not of what was meant.
6. **Find the ONE cause, in the code that everybody shares.** A shot that is cured by hand comes back in two others.
7. **Look at the cure, large, in the difficult poses too.** Head bowed, arm raised, leaning back.
8. **Plant faults.** The ruler refuses the spoilt drawing and accepts the real ones. Ask every real one against the ranges of the others: so often you would refuse a professional. Keep the old code behind a switch: what it draws has to be refused.
9. **Put it into the gate,** and go over the whole film with it.
10. **Write down what the ruler cannot see.** The next remark comes from there. *Lesson:* a neck was measured at places, namely width, foot, corner and hump. A vase has all of them right, and such a neck was refused at one glance although every number had passed. Only then was the run of its two lines measured.

`template/study.json` is the empty form. What does not fit into it is missing: a number without its error, a sample without its size, a ruler without its proof.

## Who judges what

| Question | Judge |
|---|---|
| Can it be measured? | a ruler: it does not get tired and says the same tomorrow |
| Which of two is nearer to the style? | strangers, blind |
| Is something badly off? | a person, at one glance |
| Is it good enough? | nobody who made it |

**One style has gone this way so far.** The programs were tried on made-up styles with planted faults, and no second real style has been learned with them yet. If a step does not fit yours, that is news: write it down.
