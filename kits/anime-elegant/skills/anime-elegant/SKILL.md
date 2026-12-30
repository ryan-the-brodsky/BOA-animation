---
name: anime-elegant
description: Makes films and stills in the manner of elegant adult television anime, with thin red-brown line, one hard shadow, calm narrow eyes and soft rooms in one hue. It has a film machine that turns a table of shots into a film with speaking mouths and sound, posed people in two sets of clothes, the measured numbers of the style, and a gate that refuses what no real drawing and no real movement of this style looks like. Use it when an animated scene, short or episode, a portrait, a posed person, a board or the look of a film shall be serious adult drama anime that is played straight.
---

# anime-elegant

This skill is a style kit for the `cel-animation` skill of the BOA Animation plugin. It makes films and stills. KIT is the folder of this file, SKILLS the folder `scripts/stylekit` of the `cel-animation` skill.

Before the first drawing read `STYLE.md`, then `python3 SKILLS/stylekit.py show KIT`.

## A film

1. `python3 KIT/film/start.py FILM "Title"` lays out a film of six shots that already runs. **Copy its form and change it until nothing of it is left.** From then on stand in that folder: `./cel` starts every program. [The page of the film machine](film/README.md) has a shot, a person, a place, the voices and every file of the folder.
2. Write first, draw later: the lines in `script.md`, why each of them is said in `context.json`, then the table of shots with what one sees in each. `./cel cut proof all` and `./cel reel proof out/film.mp4` show the whole film from the first day, with grey figures for whoever is not drawn and a mumble for whoever is not recorded. Is it told well? Then draw.
3. `./cel cut look 102` while you draw, `./cel cut proof 102` when you think it is right. The gate looks on while a shot is filmed and says in words what it refuses. There is no switch. Repair the cause in the drawing. If the ruler is wrong, plant its mistake in `film/test_film.py`, then repair the ruler.
4. `./cel gate film` asks the film as a whole, `./cel hand_over` puts it on the production line of the `cel-animation` skill, and `./cel line round .` lets small checkers look who have not drawn it. `./cel line_state` says at any time what is still open and what comes next.
5. `./cel reel make out/last.mp4` joins the finished film, and only when nothing is open.

**The time is the style.** The `cel-animation` skill asks for 12 new drawings a second from whoever moves and for a preparation and an aftermath of every gesture. Here that is wrong: a body moves for about a third of the time, with four drawings to a movement, and rests as long. Where the two disagree, `profile.json` wins, and `limited.py` of that skill asks it before drawing, after filming and before anything is joined, shown or sent ([how](film/README.md#does-it-move-like-this-style)). Say in each storyboard how much its bodies move: `"moves": "quiet"` for a dinner, `talk`, `lively`, `action`. A dance, a run or a leap may be the one treat of a scene: [when a body may move more](film/fluid.md).

## A still

1. Draw with the code in `kit/`; its [page](kit/README.md) has the first lines to copy. A new person is three lines: [what is different](kit/README.md#a-person-is-what-is-different). `python3 KIT/kit/demo_people.py OUT.png` shows what it can do, `python3 KIT/kit/demo.py OUT.png` its heads.
2. `python3 KIT/rulers/look.py FILE.py` for everybody who is drawn with this kit ([what it asks](rulers/README.md)), `python3 SKILLS/stylekit.py still KIT PICTURES` for finished pictures with a painted ground, `python3 SKILLS/heads.py check KIT` for a new head.
3. Then look at it yourself, large: necks, shoulders, hands.

## When a person sees what no program saw

Build what measures it before you repair it; `styles/README.md` of the `cel-animation` skill has the steps. Look into `profile.json` first: what this style wants is probably measured already.

## What it can draw, and what not

**It can:** heads in three views with speaking mouths and hair, posed people from head to foot in two sets of clothes of about 1800, one painted room as an example. **It cannot, until you teach it:** other clothes, children, crowds, animals. Rooms you paint yourself. Strangers still tell our pictures from real frames: in the last blind round they lay under the weakest tenth. Read `decisions.md` before you try to improve that, most ideas in it lost, and for whoever is seen to the waist or farther [what each step was worth](kit/standing.md).

`python3 KIT/selftest.py` says whether the drawing code is whole on this computer, `python3 KIT/film/test_film.py` whether the gate still refuses.
