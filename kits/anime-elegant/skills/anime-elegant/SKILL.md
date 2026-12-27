---
name: anime-elegant
description: Draws and checks stills in the manner of elegant adult television anime, with thin red-brown line, one hard shadow, calm narrow eyes and soft rooms in one hue. It has the measured numbers of the style, heads with speaking mouths, posed people in two sets of clothes, and rulers that refuse. Use it when a portrait, a posed person, a board or the look of a film shall be serious adult drama anime that is played straight. It draws stills only, it cannot make a film yet.
---

# anime-elegant

This skill is a style kit for the `cel-animation` skill of the BOA Animation plugin. **It draws stills.** Its people cannot be loaded into the film machine of that skill yet. If somebody asks for a film in this style, say so before you begin, and offer portraits, boards and the numbers.

SKILLS is the folder `scripts/stylekit` of the `cel-animation` skill, KIT is the folder of this file.

1. Before the first drawing read `STYLE.md`, then `python3 SKILLS/stylekit.py show KIT`.
2. Draw with the code in `kit/`; its [README](kit/README.md) has the first lines to copy. A new person is a new list of numbers, never a new construction. `python3 KIT/kit/demo_people.py OUT.png` shows what it can do, `python3 KIT/kit/demo.py OUT.png` its heads. `python3 KIT/selftest.py` says whether everything is whole on this computer.
3. After every sheet: `python3 KIT/rulers/look.py FILE.py` for everybody who is drawn with this kit ([what it asks](rulers/README.md)), `python3 SKILLS/stylekit.py still KIT PICTURES`, and `python3 SKILLS/heads.py check KIT` for a new head. `still` is for a finished picture with a painted ground: before an empty wall it always finds too much flat paint. Hands lie in `hands.json`, from 57 real ones: a film with `"style": "anime-elegant"` in its `about.json` has every hand that a drawing names held against them. Then look at it yourself, large: necks, shoulders, hands.
4. When a person sees a fault that no program had found, build what measures it before you repair it: `styles/README.md` of the `cel-animation` skill has the steps. Look into `profile.json` first, what this style wants is probably measured already.

**If this style ever moves, the time comes first.** The `cel-animation` skill asks for 12 new drawings a second from whoever moves, for 16 to 20 over the whole picture (8 in calm talk), and for a preparation and an aftermath of every gesture. In this style that is wrong: a body moves for about a third of the time, with four drawings to a movement, and rests as long. Take the numbers of `profile.json` wherever the two disagree. `python3 SKILLS/stylekit.py film KIT MOVIE` lays a finished film beside them.

**What it can draw today:** heads in three views with speaking mouths and hair, and posed people from head to foot in two sets of clothes of about 1800. **What it cannot:** films, any other clothes, children, crowds, rooms. Strangers still tell our pictures from real frames: in the last blind round they lay under the weakest tenth. Read `decisions.md` before you try to improve that, most ideas in it lost.
