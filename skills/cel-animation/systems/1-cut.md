# 1 Cut

**Guarantees:** every cut has a reason and a clearly different picture, and a scene lives from few camera places. **Form:** the storyboard, one JSON file for each scene. **Program:** `scripts/board.py`. No shot is drawn from a board with faults.

The commonest fault: to cut because a picture has stood long. A picture that is too long is staged too thin: let something happen in it.

## How to board a scene

1. One sentence: what is this scene about? Then its **beats**: the moments at which something changes for somebody.
2. A floor plan: who stands left, who right, on which side the camera stays (the line).
3. The **key picture**, the one that tells the scene. Then play the scene in the wide picture, in your head, and cut only where it fails.
4. Two people, up to two minutes: 3 to 5 **set-ups**. Three people: 4 to 6. Each has a letter and comes back as the same picture.
5. Fill in the form, run `board.py check`, repair, and read `board.py plan` aloud.

![The four shots of the example: three set-ups, the first one comes back](pictures/1-four-shots.jpg)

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

"Too long", "variety", "next speaker" and "easier to draw" are not on the list. Never cut round a movement because it is hard: show it, or cut ON it.

![A cut on movement: she begins in the near picture and finishes in the wide one](pictures/1-cut-on-movement.jpg)

## What the program tests

- **Another picture:** same main person means a head 1.5 times larger or smaller, or 1.25 times and 30 degrees round. Never nearly the same piece of the same painting, whoever stands in it.
- **Another painting:** professional films stay in the same painting on 1 cut in 20, we did on up to 4 in 10. That is what a client means by "the cut does not change the composition". A place has a painted side for each direction (`painting`, page 5). To go nearer in the same one is for ACTION.
- **Feet:** whole shoes with ground under them, or a cut above the knee.
- **Hair:** over a whole person 6 to 12 percent of the picture stays free; a close head is free or clearly cut. Hair that touches the edge is neither (`night.py check`, [room]).
- **Length:** on average 5 to 8 seconds in calm talk, 4 to 7 in a quarrel or comedy, 2 to 5 in action. None under 2 except LOOK, ACTION, BLOW. Longer is no fault while something new comes in it. In a scene over a minute one of 8 or more. And they differ: a 2 second look beside a 12 second talk.
- **Homes:** over 40 seconds at least 4 of 10 cuts go back to a picture we know. No A, B, A, B, A. The whole place is seen in the first three shots.
- **Life:** something new every 2 to 4 seconds, one thing at a time (`alive`), and not only in faces: a body changes too (`bend`, page 4). `check` adds up how long nothing moves: aim at 15 %, it speaks up at 30.
- **Camera:** it stands. It moves to `follow`, to `reveal`, or for one `push` at the turn: 3 seconds or more, 15 percent or less, still at both ends. At most one moving shot in 8, never two in a row.
- **Close shots:** one or two in a scene, at the turn.

## The form

`board.py new 1-stop FILM` writes an empty one. A finished one: `assets/example-film/boards/1-stop.json`.

| Where | Fields |
|---|---|
| Scene | `scene`, `sentence`, `from the bible` (if there is one: `tone`, `drawing`, `unlike`), `kind` (talk, quarrel, comedy, action), `heat` (quiet, talk, tense, wild: how still may it be), `people` (how many), `key`, `line`, `beats` [{first, name}], `states` (page 2), `lines` [{who, first, stop, text, file, off, over}], `sounds` [{sound, how, at, for, loud, pan}], `music` [{music, from, to, hits, leave, how, loud}] (page 6); `meant` {words of one message: why this scene is an exception} |
| `setups`, by letter | `place`, `painting` (its painted side, a file in `places/`; without it the place itself), `what`, `angle` on the floor plan (0 to 180 is our side of the line), `heads` {who: height of the head as a share of the picture}, `camera` [x, y, width] in the painting; `master` (whole place), `close`, `aside` (cutaway), `favours`; and the rows `people`, `things`, `light`, `effects` of the film machine |
| `shots` | `first`, `stop`, `setup`, `reason`, `because`, `alive` [[picture, what one sees]], `on`, `move`; `people` and `things`: only what differs from the set-up |

Pictures count from the start of the scene, inside rows of `people` and `things` from the start of the shot.

A camera that moves: `"camera": {"kind": "push", "first": 200, "stop": 300, "percent": 8}`. `"kind": "follow", "who": "ann"` goes exactly as fast as Ann. For reveal add `"to": [x, y, width]` beside it, not inside.

## From board to film

`board.py film FILM` puts all boards together to `film.json` and measures: are the heads as large as in the form, do people sit and stand as `states` says, are the lines as long as planned? `night.py check` and `night.py sheet` follow.

A change of place that needs more than a cut (a drawn transition): `references/transitions.md`.

**Where the numbers come from:** head ratio, lengths and shares are starting values by a board supervisor, built on published rules and on seven professional films measured with one program. Theirs beside ours: `references/numbers.md`. They move the camera more, mostly in pans over a journey; for talk we stay below on purpose. Change them in `board.py`. Planted faults: `scripts/selftest_boards.py`.
