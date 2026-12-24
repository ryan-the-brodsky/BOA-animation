# Three modes: sketch, normal, high-res

One word in the film's `about.json` says how good the film must be now: `"mode": "sketch"`. No word means `normal`. `cel mode FILM` prints the mode and what it means, `cel mode FILM sketch` sets it, and with it the level of the swarm.

| | sketch | normal | high-res |
|---|---|---|---|
| For | story, cuts, staging, timing, voices | the usual work | a second pass over an approved film, for a night |
| You see | grey figures with voices, 960 wide | everything drawn, 1920 wide | the same, 1920 wide |
| Helpers, Claude | Sonnet, medium (a guess) | Sonnet, high | Opus, high |
| Helpers, GPT | Sol, low (a guess) | Sol, medium | Sol, high |
| Swarm | off | `light` after a redraw, `normal` before a scene is printed | `full` |
| Critics | off, programs only | medium | large |
| May change | everything | what is not approved | drawings only |

Google's models were never measured: write your own choice into the table. The mode starts no helper; whoever directs does, with the model and effort it names. Print, swarm, critics and the line read it by themselves.

## What was measured

One shot of six seconds: somebody hangs up a telephone. One client judged without knowing who drew what.

| Model, effort | Minutes | Tokens | Judged |
|---|---|---|---|
| Claude Opus 5.6, high | 35 | 296,000 | good |
| Claude Opus 5.6, medium | 40 | 342,000 | good |
| Claude Sonnet 5.6, high | 39.5 | 273,000 | good |
| GPT 6.2 Sol, medium | 42 | 402,000 | good |
| Claude Fable 5.2, high | 35 | 284,000 | a little worse |
| GPT 6.3 Astra, medium | 29 | 151,000 | a little worse |
| GPT 6 Luna, medium | 2.4 | 27,000 | failed: 2.2 new drawings a second, nothing moved for 77 % of the time |
| GPT 6.2 Sol, high | 21.5 | 329,000 | like the good ones (seen by us only, on a free computer) |
| Claude Opus 5.6, xhigh | 43 | 383,000 | the worst arm (seen by us only) |

**One shot and one judge are little.** Neither Opus nor more effort drew better here, so a second pass may bring less than you hope. The comparison decides, shot by shot.

**Do the same with a hard, typical shot of your film.** Each model gets the same brief and its own copy of the folder. Name the clips by letters, let the client choose, note minutes and tokens.

## Another setting

For all films: `assets/modes.json`. For one film, in its `about.json`, only the fields that differ:

```json
"modes": {"high-res": {"swarm": "normal", "helpers": {"claude": {"effort": "medium"}}}}
```

## The second pass

1. The client has said yes: write `"approved": "DATE, by whom"` into `about.json`.
2. `cel highres begin FILM` makes `FILM-high`: real files and their checksums. It refuses a film with open faults.
3. `cel highres plan FILM-high`: which shots pay most, with hours and tokens.
4. One helper for each shot, 45 minutes: `wait_turn.py --job=FILM-03 PROGRAM ...` is the clock.
5. `cel highres pair FILM-high 03`: old and new as A and B. A reader who did not draw it answers, `judge` writes it down.
6. `cel highres keep FILM-high 03 new`, or `old`. The new one needs more than half of the answers. The loser goes into `tried/`.
7. `cel highres report FILM-high`: what was replaced, and the proof that every file of the film is unchanged. Then print and check the copy.

Shots that share a drawing are decided together, because it is one file.

## What it cannot do

- **It cannot repair the story.** Cuts, staging, timing, voices and sound are locked. `report` names what differs, it does not prevent it.
- **No 4K.** The printer was never tested above 1920.
- The hours are calculated from one shot. Nobody has taken a whole film through it.
- `pair` misses changes smaller than about 30 pixels at 1920. It calls them equal, and the old drawing stays.
