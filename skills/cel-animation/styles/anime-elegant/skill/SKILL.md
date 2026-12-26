---
name: anime-elegant
description: Draws and checks animation in the manner of elegant adult television anime, with thin red-brown line, one hard shadow, calm narrow eyes, soft rooms in one hue, and people who hold a pose while only eyes, mouth and camera move. Use it when a film shall look like serious drama anime, a court or salon story, or a satire played straight.
---

# anime-elegant

This skill is a style kit for the `cel-animation` skill of the BOA Animation plugin. That skill makes the film: storyboard, timing, bodies, sound, print. This one says how it looks and moves, and refuses what falls out of the style.

SKILLS is the folder `scripts/style` of the `cel-animation` skill, KIT is the folder of this file.

1. Before the first drawing read `STYLE.md`, then `python3 SKILLS/style.py show KIT`.
2. Draw with the code in `kit/`. A new person is a new list of numbers, never a new construction. `python3 KIT/kit/demo.py OUT.png` shows what it can do.
3. After every sheet: `style.py still KIT PICTURES`, `heads.py check KIT`, `outlines.py check KIT`. Then look at it yourself, large.
4. Before anything is shown: `style.py film KIT MOVIE --json REPORT.json`. It ends with 1 if the film falls out of the style. Then change the film, not the number.
5. When the client says something that no program had found: write it into `decisions.md`, and build what measures it.

**The time comes first.** The `cel-animation` skill asks for 12 new drawings a second from whoever moves, for 16 to 20 over the whole picture (8 in calm talk), and for a preparation and an aftermath of every gesture. In this style that is wrong: a body moves for about a third of the time, with four drawings to a movement, and rests as long. Take the numbers of `profile.json` wherever the two disagree.

**What it can draw today:** heads in three views with speaking mouths and hair, and two gentlemen down to the chest. **What it cannot:** bodies, hands and clothes; build them on the posed figure of the main skill. Strangers still tell our pictures from real frames: in the last blind round they lay under the weakest tenth. Read `decisions.md` before you try to improve that, most ideas in it lost.
