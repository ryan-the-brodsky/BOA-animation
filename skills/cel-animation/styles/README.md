# Acquiring a new animation style

**This folder is a scaffold.** It knows how a style is taken apart, measured and guarded. It does not know yours. Nothing in here makes an agent draw like the film you love: you have to teach it that, by collecting, picking, measuring and telling it that it is not there yet. What you have at the end is a style kit of your own, a skill in your own plugin, and the next film can begin with it.

The whole way was walked once, on 24 and 25 December 2026, when this plugin learned to draw anime for a film after the first pages of *War and Peace*. What happened to us stands under every step, the mistakes too, because they are the useful part. Our kit lies beside this page as an example: `anime-elegant`.

Does your film need a look only once? Half an hour with [look-study.md](../references/look-study.md) is enough. Come here when you want to keep a style.

Contents: [a style is a data picture](#a-style-is-a-data-picture) · [what lies here](#what-lies-here) · [the way in 14 steps](#the-way-in-14-steps) · [who judges what](#who-judges-what) · [what it cost](#what-it-cost) · [what we have not reached](#what-we-have-not-reached)

## A style is a data picture

Ask ten people what anime looks like and you get ten memories. Measure forty shots and you get numbers, and with numbers one can be wrong and find out. Two styles in ordinary talk, read with the same rulers:

| | Anime for television | American cartoons, 1941 and 1942 |
|---|---|---|
| a body moves | **31 %** of the time | **84 %** |
| only a face moves | 27 % | 11 % |
| nothing moves at all | 35 % | 3 % |
| new drawings of a body | 3.8 a second | 11.0 a second |
| one movement | 4 drawings in 12 pictures | 22 drawings in 42 pictures |
| middle width of a line at 1080 lines | 4.2 pixels | 4.7 pixels |
| width of an edge | 2.7 pixels | 2.8 pixels |

(The ruler counts the soft edges of a line too: a pen of 2.4 pixels reads as about 4. What matters is that all pictures go through the same one.)

![The two styles as a data picture](anime-and-western.svg)

Line, edge and strength of colour overlap. Of all we have measured in both, the **time** separates them most. (Eyes and heads of the cartoons are not measured yet.) A drawing that is right in every line looks wrong as soon as it moves like the other style, and nobody can say why. Ours did, until it was counted.

The same numbers are the guardrail afterwards. A range that was read off real work, with the number of shots behind it and the error of the reading, is one line in `profile.json`. If its rule is `refuse`, a film that falls out of the style is not released, in the first shot as in the thousandth. What "consistent" means is then written down.

Every style can be asked the same questions, so the rulers are the same for every kit. They lie in `scripts/style`:

| Question | What is read | Program |
|---|---|---|
| How is the time spent? | share of the time in which a body, only a face, only the camera or nothing moves; drawings a second; how long a movement lasts and how long it rests | `bodyshare.py`, `motion.py` |
| How do mouths speak? | shut, half open, open; changes a second; openings for a syllable | `mouth.py` |
| How is a head built? | a grid over real heads: eyes, nose, mouth, chin and hair as shares of the head | `heads.py` |
| How do neck and arm run? | widths, corner, hump, step, wave | `outlines.py` |
| Which pen, which print? | line, edge, grain, colour, light, black | `stills.py` |
| Do strangers believe it? | marks among real frames, in random order | `blind.py` |
| What does the client want? | no, good, best | `votes.py` |

`style.py` holds them together. `python3 scripts/selftest_style.py` plants faults and shows that each one is found.

## What lies here

| | |
|---|---|
| `template/` | an empty kit: a profile without numbers, pages with places to fill in. `style.py new NAME` copies it |
| `anime-elegant/` | the example that was walked: profile, heads, necks and arms, eight sub-styles, every change that won or lost, and a small drawing kit that draws heads |
| `western-1940s/` | a profile only, for comparison |

**No picture, clip or sound of others is in here,** only the names of the works that were measured. What we learned from stayed on our computer: numbers, words and our own code are what a kit may hand on. You collect your own stills and clips; they lie in `bench/` of your kit, which `.gitignore` and `style.py pack` leave out.

## The way in 14 steps

```
python3 scripts/style/style.py new watercolour-noir styles
python3 scripts/style/style.py where styles/watercolour-noir
```

`where` says which step comes next and what is missing for it. The numbers are the same as here. The order matters: whoever draws before step 5 draws from memory, and whoever tests before step 3 does not know what "right" is.

### 1. Say which style, in the client's words

Three works or more into `references.json`, and into `called` what strangers shall think they see: "frames of hand-painted feature films of the forties". You take the way of drawing and staging, never a person, a costume, a pose, a logo.

*Us:* "a five minute anime of the beginning of War and Peace", with JoJo and Ouran High School Host Club named for their tricks.

### 2. Collect stills: a general shelf and a project shelf

A hundred stills or more from fifteen works or more, sorted by kind of shot: `bench/stills/close/WORK__name.jpg`. First the general shelf, everything the style can be, then a small shelf of works that suit your story.

*Us:* our first pool was full of courts and uniforms, because the film plays in 1805. The client saw the danger: whoever learns from that draws high collars and thinks it is the style. The pool grew to 518 stills from 108 series, with offices, sports halls and space suits in it.

### 3. The client picks

`votes.py page KIT` makes a page with three keys: no, good, best. `votes.py read KIT picks.json` puts the votes into the bench. From now on "right" means these pictures and nobody's memory. They are what the rulers read, what helpers look at, and what the critics compare with, five or six others each time.

*Us:* 303 of 518 were kept.

### 4. Lock ONE sub-style

Many hands live inside one style. Choose one, write it into `locked` and into the hard rules of `STYLE.md`, and let nothing in the film leave it. If the client does not mind, choose yourself and say so.

*Us:* 101 heads fell into eight sub-styles. The calm eye of a woman is open for .055 to .076 of the head in the elegant one and for .108 to .189 in the romantic comedies. A film that has both has neither.

### 5. Take the human process apart

Read many step by step lessons by people who draw this for a living, and write down what they do, in which order and why. This is the step that a model wants to skip.

*Us:* our first head came from memory: realistic proportions with anime eyes stuck on, hair like a rubber cap. The second had more polish on the same wrong drawing. Then we read 26 lessons by professionals: the circle of the skull, the centre line, the marks down the face, hair in overlapping locks. Nine minutes after the first try the third head was read as manga at first sight. Every new kind of thing after that, a hand, a uniform, an old face, began with a few more.

### 6. Measure line, print and colour

`style.py measure KIT` reads the kept stills. Low and high are the tenth and the ninetieth of a hundred.

*Us:* the contour in real frames is about 2.4 pixels wide, whether the head fills four tenths of the picture or all of it. Our line grew with the head: too thin in groups, too heavy in close-ups. One law for the pen cured the whole cast. And our pictures were paler than 98 of 100 real ones.

### 7. Measure the heads

`heads.py grid`, `store`, `ranges`, `check`. Twelve heads at least, three of them read twice, so that you know the error of your own eye.

*Us:* critics looked at our portraits 24 times and did not mention the forehead. The client saw it at one glance: massive, like an egg. One number shows it: from hair to eyes against from eyes to chin, 1.15 in the kept stills and 1.47 in ours. Then the grid went over eight people, 491 values: the tip of the nose sat 45 thousandths too low in **all** of them. One face alone had never shown that.
Only average what does not change when a head turns. We moved everything to the middle at once and lost 4 of 5 looks with one of two faces; the nose alone won 10 of 10.

### 8. Measure necks and arms

`outlines.py`, the same for your own drawings, for every arm that your program paints.

*Us:* all our necks had a hump at the back. No critic had said so, the client did, and it had been measurable all along. That sentence came back so often that it is a rule now: when somebody sees a fault, build what measures it, before you repair it.

### 9. Measure the time, in ORDINARY scenes

Clips of three works or more, a hundred seconds or more, people who talk in rooms, into `bench/clips/WORK/`. Look at a contact sheet of what you are about to measure.

*Us:* three mistakes, one after the other. First we animated by the rules for western films, twelve drawings a second, preparation and aftermath for every gesture: people looked like puppets, then restless. Then we measured clips from an archive that admirers have collected. Those are the liveliest seconds of each series, and rules made from them are wrong for the other twenty minutes. Only the third count, 44 ordinary shots, told the truth: our bodies moved for 67 % of the time, those in real work for 31 %. The next cut moved for 42 %, and the client called the movement solved.
The western column above was wrong at first as well. Three minutes cut out of the middle of a cartoon hold titles, planets, water and machines, and said 54 and 76 %. People talking say 84 %.

### 10. Measure the mouths

`mouth.py` on ten talking shots.

*Us:* our mouths followed the loudness of the voice, and the lips met on 23 % of all m, b and p. With the sounds from a pronouncing dictionary it was 99 %. Real mouths change seven times a second, stay for three pictures, and are shut for a fifth of the talk.

### 11. Teach the drawing kit

Your own code in `kit/`: one pen, one construction for all heads, then hair, mouths, front and side, neck, clothes. A new person is a new list of numbers. Bodies come from the posed figure of this skill (`scripts/stage`), and what it says about joints is a barrier.

*Us:* it had printed every joint that no person can bend like that, up to 89 degrees too far, and we had filtered those lines out of the output. 348 of 673 drawings had one.

### 12. Blind rounds

Yours among real frames, in random order, before critics who do not know which are yours.

| | |
|---|---|
| `blind.py cue` | one of these is an imitation: what gives it away first? |
| `blind.py place` | place and marks among six real frames |
| `blind.py ab` | the same pictures before and after ONE change |

*Us:* some 4,300 questions, and this is what they taught us:

- **Our own favourites lost.** A new face that we liked better lost 6 to 14. A step in the light that we had called the best of the night cost four marks. Whoever has drawn it no longer sees it.
- **What has won is not improved by hand.** We trimmed a winning nose by taste: from 10 of 10 down to 12 of 20. With the winner back: 18 of 20.
- **A critic sees where it hurts, not what cures it.** Hands drawn as the critics advised, word for word, were judged worse than before.
- **Only a comparison inside one round counts.** One look swings by ten marks. Fewer than twelve looks at each version decide nothing.
- **Places bottom out.** Last stays last, however much better it got. Marks from 0 to 100 show the way.
- **The largest gain was not a face.** The same people staged in depth, one of them dark and cut by the frame: 12 marks in quality, 16 in style.

Write every result into `decisions.md`, the lost ones first.

### 13. Close the gate

Give at least one measure the rule `refuse` and a limit with its reason, and put `style.py film KIT MOVIE --json REPORT.json` in front of every export. It ends with 1 if the film falls out. There is no switch to let it pass, on purpose: whoever wants to go on has to change the drawing, or the limit, in a file that everybody reads. In Claude Code the guard of your film can call it by itself: the line `measure` in [guard.md](../references/guard.md).

*Us:* at its first full run our gate let 34 of 86 shots through. What a gate cannot ask it has to say: "nothing to look at" is not "passed".

### 14. Make it a skill of your own

Fill in `skill/SKILL.md`, then:

```
python3 scripts/style/style.py check styles/watercolour-noir
python3 scripts/style/style.py pack styles/watercolour-noir ../my-styles
```

`check` refuses pictures, private paths and numbers without a source. `pack` puts the kit without its workbench into a plugin of your own and prints how to install it. From then on "in the style watercolour-noir" is enough.

## Who judges what

| Question | Judge | Why |
|---|---|---|
| Can it be measured? | a ruler | it costs nothing, does not get tired, and says the same tomorrow |
| Which of two is nearer to the style? | strangers, blind | they do not know which one you love |
| Is something badly off? | the client | the forehead, the hump, the puppets, the restless bodies: all found by one person at one glance, none by a critic |
| Is it good enough? | nobody who made it | see step 12 |

Ask the ruler first. Models are for what a ruler cannot answer.

## What it cost

- Twenty-seven hours from the first head to the cut whose movement was accepted, with up to nine helpers at a time.
- Some 4,300 looks by critics in two days. Then the allowance was used up until the 28th, and our program had hidden that message behind a parsing error. `blind.py` says how many questions it will ask, asks 100 at most unless you allow more, and stops when the quota is gone.
- Your own evenings. The picks and about a dozen remarks of the client moved the drawings more than any number of critics.

## What we have not reached

- In the last blind round over a fixed set our drawings lay 10 marks below the middle of the real frames in quality and 15 in style. The weakest tenth of the real frames lies 7 below. So we stand just under the bottom of the professionals, not in their middle, which is the goal. The rounds go on.
- Hands and women's eyes are what gives us away first.
- `anime-elegant/kit` draws heads. The bodies, clothes and gates of our film hang on that film and are not in it; [STYLE.md](anime-elegant/STYLE.md) says what each gate measured.
- **One style has gone this way so far.** The programs were tried on made-up styles with planted faults, but no second real style has been learned with them yet. If a step does not fit yours, that is news: write it down.
