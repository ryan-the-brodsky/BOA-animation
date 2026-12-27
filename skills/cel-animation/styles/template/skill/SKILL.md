---
name: STYLE-NAME
description: <Draws and checks animation in this style. Say what it looks like and when to use it, in words a client would use>
---

# STYLE-NAME

This skill is a style kit for the `cel-animation` skill of the BOA Animation plugin. That skill makes the film: storyboard, timing, bodies, sound, print. This one says how it looks and moves, and refuses what falls out of the style.

SKILLS is the folder `scripts/stylekit` of the `cel-animation` skill, KIT is the folder of this file.

1. Before the first drawing read `STYLE.md`, then `python3 SKILLS/stylekit.py show KIT`.
2. Draw with the code in `kit/`. A new person is a new list of numbers, never a new construction.
3. After every sheet: `stylekit.py still KIT PICTURES`, `heads.py check KIT`, `outlines.py check KIT`. Then look at it yourself, large.
4. Before anything is shown: `stylekit.py film KIT MOVIE --json REPORT.json`. It ends with 1 if the film falls out of the style. Then change the film, not the number; is it meant so, `--meant ID "why"`.
5. When the client says something that no program had found, that is a study: `styles/README.md` of the `cel-animation` skill has the ten steps, `study.json` is the empty form. Write the remark into `decisions.md`, too.

<Two or three sentences: what this kit can draw today, and what it cannot>
