# Anime, elegant

A style kit for [BOA Animation](https://github.com/ryan-the-brodsky/BOA-animation): elegant adult drama in the manner of Japanese television anime. It says how this style looks and moves, in numbers that were read off real work, draws people in it, and refuses what falls out of it.

**It draws stills.** Portraits, posed people, boards, a look for a film. Its people cannot be taken into the film machine of the main plugin yet, so nobody can make a film with it today. What it knows about movement is there as numbers.

It is a plugin of its own because its rules are wrong for other films. A body that rests two thirds of the time is right here and stiff in a western cartoon. Whoever does not want anime never loads it.

## Install

```
claude plugin marketplace add ryan-the-brodsky/BOA-animation
claude plugin install boa-animation@boa-animation
claude plugin install anime-elegant@boa-animation
```

Then ask for a picture "in the style anime-elegant". The kit needs the first plugin: its posable figure, its recorded people and its measuring programs stand behind everything that is drawn here. It takes the copy that Claude Code has installed and says its version (`python3 skills/anime-elegant/kit/where.py`), or the one that `BOA_SKILL` names, the path of a folder `skills/cel-animation`. Python and its packages are those of the main plugin.

`python3 skills/anime-elegant/selftest.py` says whether everything is whole on your computer: it plants faults, sees that each is refused, draws the demo sheets small and lets the rulers go over them. One to two minutes.

## What it can draw

- **Heads** in three views, with speaking mouths, brows, lids and hair: a lady and a gentleman with nobody's face, and as many people as you make lists of numbers.
- **Posed people** from head to foot, in any pose that the figure of the main plugin can take: standing, turned, from behind, sitting on a chair, with a hand that offers, holds a fan or rests.
- **Two sets of clothes of about 1800, as an example:** a high-waisted gown with bare or gloved arms, and a tail coat with waistcoat, neckcloth and breeches.

```
python3 skills/anime-elegant/kit/demo_people.py people.png
```

shows eight of them.

## What it refuses

Nine questions about every picture that is painted with it, answered by programs that carry the numbers of real frames: joints, necks, how the lines of a neck run, arms, shoulders, hands, gestures that nobody makes, arms before faces, seams. `python3 skills/anime-elegant/rulers/look.py FILE.py` ends with 1 if one of them says no. Its [page](skills/anime-elegant/rulers/README.md) says what each of them cannot see.

## What it cannot

- **Films.** See above. A finished film can be laid beside the numbers of the style, and only one of them can refuse it there: a body moves for more than 42 % of the time.
- **Other clothes.** No trousers, no modern dress, no armour. A new garment is drawn over the same rings of the body: `kit/coats.py` and `kit/wear.py` show how, and it takes days, not minutes.
- **Children, animals, crowds, rooms.** Nobody has tried a child with these heads. Rooms come from the main plugin.
- **Three-quarter view is the strong one.** Front and side heads rest on fewer stills. Posed bodies carry a three-quarter head or the back of a head.
- **The ranges rest on few frames:** 17 necks, 9 arms, 28 shoulders. A ruler refuses what lies far outside and only notes what lies near.
- **Heads in three views, necks in one.** The rulers for a bare neck know three-quarter views. From the side, from the front on a posed body and from behind nobody asks it.
- **The drawn hands** (`kit/handwork.py`, `kit/grasp.py`): their proportions were read off fourteen hands in television anime under a grid. They are to be drawn anew before this is offered to others.
- **Codex** does not list this kit yet, only the main plugin. Copy the folder `skills/anime-elegant` to where your agent looks for skills and set `BOA_SKILL`.
- **Tried on two computers only,** both of them Macs.
- **Strangers still tell it from real frames.** In the last blind round our drawings lay just under the weakest tenth of the professionals.

## What lies here

Everything is in `skills/anime-elegant`: [SKILL.md](skills/anime-elegant/SKILL.md) is the page for the agent, [STYLE.md](skills/anime-elegant/STYLE.md) the style in words, [decisions.md](skills/anime-elegant/decisions.md) every change that won or lost, [kit](skills/anime-elegant/kit/README.md) the code that draws, and [rulers](skills/anime-elegant/rulers/README.md) the programs that refuse. `profile.json` says for each number what it was read from, how many there were, and how far a reading may be off.

How you acquire a style of your own: [Acquiring a new animation style](https://github.com/ryan-the-brodsky/BOA-animation/blob/main/skills/cel-animation/styles/README.md).

No picture, clip or sound of others is in here, only the names of the works that were measured (`references.json`).
