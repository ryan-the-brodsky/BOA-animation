# BOA Animation

**A plugin that lets a coding agent make hand-drawn 2D animation.** Every picture is a drawing made by a program: ink line, flat paint, held until something changes. No image generator, no video model, no puppets that are pushed around.

**BOA** stands for Brodsky, Opus and Astra: a director, and the two models, Claude Opus 5.6 and GPT-6.3 Astra, whose leap in ability made this possible. It was written while the three of them made two animated films. The director's notes became rules, and the rules became programs that refuse work which breaks them.

## See it

<a href="https://youtu.be/G1enB1jDewM"><img src="https://i.ytimg.com/vi/G1enB1jDewM/maxresdefault.jpg" width="640" alt="So Go Do It: a cartoon made by the plugin it is about"></a>

**[So Go Do It (round 1)](https://youtu.be/G1enB1jDewM)**, five and a half minutes: how this plugin came about, told in a cartoon that was made with it.

## Install

One line in a terminal (it downloads about 45 MB), then start a new session and ask for a film.

**Claude Code**

```
claude plugin marketplace add ryan-the-brodsky/BOA-animation && claude plugin install boa-animation@boa-animation
```

**Codex**

```
codex plugin marketplace add ryan-the-brodsky/BOA-animation && codex plugin add boa-animation@boa-animation
```

In Codex, open **Settings → Hooks** or type `/hooks` in the CLI. Review the five hooks from `boa-animation@boa-animation` and trust them if you approve. They all run the plugin’s own `hooks/guard.sh`. Open a new session in a film folder to see the guard start. If a hook changes, Codex asks you to review it again.

**Antigravity (Gemini)**

```
agy plugin install https://github.com/ryan-the-brodsky/BOA-animation
```

For the `anime-elegant` style kit as well: `agy plugin install https://github.com/ryan-the-brodsky/BOA-animation/tree/main/kits/anime-elegant`.

### Stay up to date

This plugin changes often, and marketplaces like this one do not update by themselves until you say so.

- **Claude Code, once and for all:** `/plugin`, tab Marketplaces, `boa-animation`, turn on auto-update. New versions then arrive in the background and load at the next start.
- **Claude Code, by hand:** the same menu, "Update marketplace". That brings the plugin and its kits.
- **Codex:** `codex plugin marketplace upgrade boa-animation`.

Without auto-update, Claude Code tells you once for each new version, and only while you are working on a film. For that the plugin asks GitHub for the newest commit, at most once a day, and sends nothing about you or your film. Who does not use the plugin hears nothing from it. `BOA_NEWS=off` in your environment turns it off.

Any other agent that reads skills: copy the folder `skills/cel-animation` to where it looks for them.

The films need Python 3.12 or newer with `numpy`, `scipy`, `skia-python` and `opencv-python-headless`, and `ffmpeg`. A C compiler makes everything much faster. Your agent will sort that out: the first step of the skill checks the machine and brings the packages into the folder of your film.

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
| Proof of the plan | the grey body moves only on the planned drawings, on a page where you decide | a movement that looks fine as a list and jerks on the screen |
| Grey figure | the body, in 3D, with fixed bones | joints that cannot bend like that |
| Drawn person | ink, clothes, hair, face, hands | |
| Film machine | faces that speak, camera, light, sound, print | a drawing nobody has looked at |
| Checks | what the finished file shows | stiff bodies, popping things, light that pumps |

Before anything is drawn you can decide yourself: `cel story desk FILM` opens the story as cards on your computer, one for each shot, and "Change it" goes to the planner with your words. If you do not answer, nothing waits.

## The studio line

Nobody judges their own drawing. A film goes through stations, from the storyboard to the finished sound, and at each one stand gates that look at one thing:

1. **Programs measure** first. They cost nothing: heads, joints, drawings a second, things that hang in the air, light that flickers.
2. **Small checkers** answer one narrow question about one picture, with a letter. "Which of these six is he doing?" "How did they get there?" They know neither the story nor who drew it.
3. What one of them names, a second one looks at. What both name, a **judge** tests before anybody has to repair it.
4. What stands becomes an **order**: one page for one helper, with the picture of the fault, what the film wants there, and the gate to pass. Whoever hands in gets the next one.

`cel line round FILM` does a round, `cel line back FILM NAME "..."` takes work in, `cel line done FILM` says whether a film may be handed over. When the client still finds something, `cel line missed` asks which gate should have seen it, so that the same remark is never needed twice.

It was built from 252 remarks of one client. Then two old versions of the films went through it blind: it named 22 of 42 and 7 of 15 of the client's complaints by itself. That is a lot less than all, so look at your film once yourself.

**The guard** checks the work in Claude Code and in Codex once you trust the hooks. At the end of a turn it measures what changed and asks for another pair of eyes. A helper gets back any page that fails its checks. Until every piece has been reviewed, the film is marked as a preview. See [how the guard works](skills/cel-animation/references/guard.md).

## How much is drawn

We measured seven professional films and our own beside them, movement by movement. What we found became limits in the programs:

- **Every movement is drawn from beginning to end.** Whoever moves more than a third of a head gets a new drawing. Nobody is pushed across the picture as one stiff piece, and the timing chart refuses it before anything is drawn.
- **Twelve new drawings a second for a person who moves,** more while something is fast. Preparation, the way itself, and the settling afterwards all count. The professional fall we measured has 17 drawings in less than a second.
- **A movement ends slowly.** For 16 pictures after the fastest moment there is a new drawing at least every second picture, and trunk, arm, hand, hair and cloth arrive one after another.
- **Something is always alive.** The professional films have 16 to 20 new drawings a second over the whole picture, and nothing moves for only 4 to 14 percent of the time. `filmstats.py` puts your film beside theirs.

## A style of your own

The numbers above belong to full animation as American cartoons made it. Television anime is another way of moving: there a body moves for 31 percent of the time in ordinary talk, not for 84, and one movement has four drawings, not twenty-two.

So a style is kept as measured numbers: how the time is spent, how mouths speak, how heads are built, how wide a line is. Every number is read off real work with the same rulers, and any of them can refuse a film that falls out of the style.

![Television anime and American cartoons of 1941 and 1942, measured with the same rulers](skills/cel-animation/styles/anime-and-western.svg)

[A style of your own](skills/cel-animation/styles/README.md) walks the whole way in 14 steps: collect, let the client pick, take apart how people draw it, measure, teach the drawing kit, let strangers judge it blind, close the gate, and pack it as a skill in a plugin of your own.

**It is a scaffold.** It brings rulers, empty forms and gates; you still have to teach it to draw in the style you want. The worked example is a plugin of its own in the same marketplace, [`anime-elegant`](kits/anime-elegant) (`claude plugin install anime-elegant@boa-animation`): the numbers, what won and what lost, code that draws posed people in ink, a film machine that makes films in this style, and rulers that refuse. It holds no picture or clip of others, and strangers still tell its drawings from real ones.

## What was built for it

These programs exist nowhere else, which is why they are in here. Anything you can install with one command is not.

- **A posable 3D body without Blender** (`stage`): people of any age and build with fixed limbs, about twenty times faster than calling Blender for each pose, because the slow part is 150 lines of C.
- **An ink renderer** (`stage`): turns that body into one drawn figure with an even line, clothes that hang and swing, and hands with five fingers.
- **A seam pass** (`soft`): fingers, hand and cuff, or sleeve and shoulder, drawn as separate parts come out as one shape with one outline and one shadow. It brings a second renderer with it, softer, as if painted on paper.
- **A painter for places** (`places`): a floor plan in metres becomes a room or street, seen by any camera at any hour.
- **A cartoon look** (`toon`): your own code draws the people with a brush, on the same bones, with large heads and three fingers if you like. With it come gouache for places, strokes for things, painted letters, and a way to lay a real clip into a drawn television. Storyboards, charts, camera and speech stay as they are.
- **A film machine** (`night`): storyboards become a film with sound; only what has changed is drawn again.
- **Measuring tools** for any film file: stiff bodies, popping things, pumping light, jumping grain, and 37 numbers beside seven professional films.
- **A swarm for arms, hands and necks** (`swarm`): every arm, hand and neck of every person is cut out and shown to small checkers who did not draw it. They answer narrow questions with letters (left or right? palm or back? does the hand sit at the end of the sleeve?), and a program judges. In a dinner scene with four people it found 27 of the 30 arms that had to be drawn again. Its makers had let all of them pass.
- **A library of 156 kinds of faults**, 100 of them with a picture of wrong beside right. An agent looks one up instead of reading about all.

## What it uses of your subscription

Films made by agents need many tokens, and the swarm is the part that surprises people. So it is a setting, it tells you its price before it starts, and it stops at a limit.

| Level | When | A dinner scene: 28 drawings, 73 people |
|---|---|---|
| `light`, the usual one | while you repair, and for a small subscription | 260,000 tokens, finds 19 to 26 of 30 bad arms |
| `normal` | before a scene is printed | 510,000 tokens, finds 27 |
| `full` | before a film goes out, if tokens do not matter | about 770,000 tokens |
| `off` | | nobody but the maker looks at the hands |

The table was measured with arms and hands. The necks came later, have a stronger reader and cost about 1,000 tokens each. That reader finds about 8 of 10 wrong necks (measured on 21). One light round over a film of five minutes is then about 1.2 million tokens (calculated from a film of 73 seconds). You set it in the film's `about.json`, or just tell your agent: "Use the light swarm, at most 150,000 tokens at a time."

```json
"checkers": {"level": "light", "tokens": 300000, "effort": "medium", "model": "sonnet", "neck_effort": "low", "neck_model": "opus", "at_once": 5}
```

Three modes set this and more with one word: `sketch` for a grey draft with voices, `normal`, and `high-res` for a second pass over an approved film, overnight and in a copy, so that the finished film is never drawn over. [references/modes.md](skills/cel-animation/references/modes.md) has the measured times.

## What it cannot do

- Two people who hold each other, animals and crowds have to be drawn by hand in code.
- It has no taste. It keeps the known faults out; whether a scene is worth watching is up to whoever directs it.
- One cartoon of five and a half minutes has been made with it so far, the one above. The small example inside shows what each file looks like. It is not a model for how much should move.
- Voices are yours to bring. Without any, the figures mumble.

## Contents

Everything is in `skills/cel-animation`: `SKILL.md` is the front page for the agent, `systems/` the seven pages it works by, `references/` what it reads when needed, `scripts/` the programs, `assets/` examples and forms, `styles/` whole styles and how to acquire one. [scripts/README.md](skills/cel-animation/scripts/README.md) explains every command. `evals/` holds five tests of the whole skill.

After a change, run every `selftest*.py` in `scripts/` and in `kits/`. Every push reaches people with their next update. A new kind of fault should become a test in one of the seven systems, not another entry in a list.

## Whose work is in it

See [CREDITS.md](skills/cel-animation/CREDITS.md). The plugin has the [MIT licence](LICENSE). The bodies, recorded movements and grips made by others keep their own terms; the recorded movements may not be sold as data.
