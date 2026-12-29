# 1 Cut

**Guarantees:** every cut has a reason and a clearly different picture, and a scene lives from few camera places. **Form:** the storyboard, one JSON file for each scene. **Program:** `scripts/board.py`. No shot is drawn from a board with faults.

**First `references/staging.md`:** which picture for which moment. Commonest fault: cutting because a picture stood long.

## How to board a scene

1. One sentence: what is this scene about? Then its **beats**: the moments at which something changes for somebody.
2. A floor plan: who stands left, who right, on which side the camera stays (the line).
3. The **key picture**, the one that tells the scene. Then play the scene in the wide picture, in your head, and cut only where it fails.
4. Two people, up to two minutes: 3 to 5 **set-ups**. Three people: 4 to 6. Each has a letter and comes back.
5. **No theatre.** Two people in a picture stand in depth: one near and large, cut by the edge, the one whose feeling it is, not the speaker; the other far, a third to a half as large, behind a thing. Whole people side by side: once a scene, for the place. Groups overlap in knots; two may face each other across a gap that tells.
6. Fill in the form, run `board.py check`, repair, and read `board.py plan` aloud. What drawers need (hands, poses, laps, necks, light) the line asks for, with its form.

![A stage, and the same moment in depth](pictures/1-stage-and-depth.jpg)

![The example: the whole place once, two faces, then depth](pictures/1-four-shots.jpg)

## Why we cut: the closed list

| Reason | Means | Must also be true |
|---|---|---|
| NEW | another place or time | the place differs |
| SEE | something this framing cannot show | `because` names it |
| LOOK | somebody looks, we see at what | `because` says who and what |
| REACT | the listener matters more than the speaker | `on`: whom; that person does not speak within half a second |
| TURN | the scene changes direction | a beat begins within a second |
| ACTION | a movement needs another picture | `move`: [first, last] picture of a movement that begins before the cut and ends after it |
| WHERE | people have changed places | the picture shows the whole place |
| BLOW | a cut meant to be felt | `because` says why. One a minute |

"Too long", "variety", "next speaker" and "easier to draw" are not on the list. Never cut round a hard movement: show it, or cut ON it. Nor from one alone to the same alone: follow.

![A cut on movement: begun in one picture, finished in the next](pictures/1-cut-on-movement.jpg)

## What the program tests

- **Another picture:** the main person's head 1.5 times larger or smaller, or 1.25 times and 30 degrees round; never nearly the same piece of the same painting. Films stay in one painting on 1 cut in 20: a place has a painted side for each direction (`painting`, page 5).
- **Depth:** whole people (heads under .17), none 1.35 times larger than the others: refused, but for one `master` shot in a scene or with `stage`. Elsewhere, close shots apart, the head of `near` is 1.35 times that of `far`. Whoever is seen to the feet does one clear thing (ACTION, `fluid`, `whole`), 2.5 seconds, in one shot of 8.
- **Length:** on average 5 to 8 seconds in calm talk, 4 to 7 in a quarrel or comedy, 2 to 5 in action, none under 2 except LOOK, ACTION, BLOW. They differ: a 2 second look beside a 12 second talk.
- **Homes:** over 40 seconds at least 4 of 10 cuts go back to a picture we know. No A, B, A, B, A. The whole place is seen in the first three shots.
- **Life:** something new every 2 to 4 seconds, one thing at a time (`alive`), and not only in faces.
- **Camera:** it stands. It moves to `follow`, to `reveal`, or for one `push` at the turn. At most one moving shot in 8. Close shots: one or two in a scene, at the turn.
- **A body that flows** (`fluid`: a dance, a leap): 24 to 120 pictures, once in a scene, the shots beside it calm. Longer ones become two: near and calm, then the room and the turns.

## The form

`board.py new 1-stop FILM` writes an empty one. A finished one: `assets/example-film/boards/1-stop.json`.

| Where | Fields |
|---|---|
| Scene | `scene`, `sentence`, `from the bible` (if there is one: `tone`, `drawing`, `unlike`), `kind` (talk, quarrel, comedy, action), `heat` (quiet, talk, tense, wild: how still may it be), `people` (how many), `key`, `line`, `beats` [{first, name}], `states` (page 2), `lines` [{who, first, stop, text, file, off, over}], `sounds` [{sound, how, at, for, loud, pan}], `music` [{music, from, to, hits, leave, how, loud}] (page 6); `places`, `crowds`; `meant` {words of one message: why this scene is an exception} |
| `setups`, by letter | `place`, `painting` (its painted side, a file in `places/`; without it the place itself), `what`, `angle` on the floor plan (0 to 180 is our side of the line), `heads` {who: height of the head as a share of the picture}, `camera` [x, y, width] in the painting; `master` (whole place), `close`, `aside` (cutaway), `favours`; `near`, `far`, `cut` (step 5: what cuts or covers them), `stage` (why a row is the point); the rows `people`, `things`, `light`, `effects` of the film machine; `hands`, `crowd` for all its shots |
| `shots` | `first`, `stop`, `setup`, `reason`, `because`, `alive` [[picture, what one sees]], `on`, `move`; `people` and `things`: only what differs from the set-up; `hands`, `poses`, `crowd` (also in a set-up), `fluid`, `whole` (what somebody does who is seen to the feet) |

Pictures count from the start of the scene, inside rows of `people` and `things` from the start of the shot.

A camera that moves: `"camera": {"kind": "push", "first": 200, "stop": 300, "percent": 8}`. `"kind": "follow", "who": "ann"` goes exactly as fast as Ann. For reveal add `"to": [x, y, width]` beside it, not inside.

## From board to film

`board.py film FILM` puts all boards into `film.json` and measures heads, postures and the length of lines against the form. `night.py check` and `night.py sheet` follow.

A drawn transition: `references/transitions.md`.

**Where the numbers come from:** a board supervisor, published rules and seven measured films (`references/numbers.md`); depth: blind rounds (`references/from-professionals.md`). Change them in `board.py`. Planted faults: `scripts/selftest_boards.py`.
