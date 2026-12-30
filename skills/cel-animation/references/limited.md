# Limited animation

Has the style of the film measured its own movement (`"motion"` in its `profile.json`, as `anime-elegant`)? Then the five rules of `systems/4-movement.md` are **not** asked. Good stills are not enough: a film whose stills had all passed glided like cut-out puppets.

**Pose, hold, snap, stop.** Everybody stands. One part moves: one large step, then two or three close drawings that stand 3 pictures each. It stops dead and rests at least as long. While somebody talks only the mouth moves. One thing at a time: not two people, not camera and body.

| When | Command | Refuses |
|---|---|---|
| before drawing | `limited.py plan FILM`, also in `chart.py check` and `board.py check` | a long movement on twos, small even steps, parts that arrive one after another, no rest, two bodies at once; over 30 seconds too much movement |
| after filming a shot | `limited.py shots FILM 204` | nothing by itself. It **asks** about, in the real pictures: a clock of even twos, a long movement on twos, a body that never stops. With an exposure sheet |
| any movie | `limited.py check MOVIE FILM` | too much movement, and three or more shots of that kind that fill more than half of the time: every 30 seconds and the whole film, in a table that names the two shots to calm |
| joining, showing, sending | by itself | 30 seconds, or a film, that have not passed. `--anyway` does not help |

**One shot may move as it needs; 30 seconds may not.** Look at every shot that is ASKED about, at full speed: is it meant, or is it a puppet? In the storyboard: `"moves": "quiet"`, `talk`, `lively` or `action` (else it comes from `heat`). One shot of a scene may carry `"strong": "why"`, a shot that is an exception `"meant": {"motion": "why"}`: at least four words, printed every time. Its time still counts in the 30 seconds; only `"moves": {"is": "quiet", "meant": "why"}` takes out a whole scene. Flames, feathers, a machine: `"around": "what it is, in four words"` in the shot, then they are no body. A loud scene is `"lively"`, with calm ones around it. Nobody breathes by himself: `"lives": true` only where it is meant.

## The numbers

`limited.py rules STYLE` prints them; here `anime-elegant`. Heat asks nobody to move more in such a film.

| | quiet | talk | lively | action |
|---|---|---|---|---|
| A body moves, % of the time: aim / refused over | 19 / 31 | 31 / 42 | 42 / 49 | not measured |
| Nothing moves, %: aim / refused under | 50 / 35 | 35 / 24 | 24 / 15 | not measured |

**How much** is asked of every stretch of 30 seconds and of the whole film, by the kinds of its scenes and their length, never of one shot. Under 15 seconds, or for one shot alone under 30, it is only a hint. Of three real works with 15 seconds or more all pass as talk; two would not pass as quiet.

**A piece differs more than the whole**, so 30 seconds may lie .08 over the limit of the film, and .06 under it for stillness (talk: .50 and .18). From 29 real talking shots (97 seconds, 6 works), drawn at random to 30 seconds 20,000 times: one stretch in twenty has more than .50. The data is thin: other shots would give anything from .37 to .63. The .06 and the use of both for quiet and lively scenes are guesses.

**Surroundings** (flames, feathers, a machine, flags) are no body. The picture alone does not tell: seven places or more that change at once, the largest under .65 of it, finds 8 of 12 such shots and 2 of 26 shots of moving bodies too. So that is only a question. The storyboard says it, `"around": "feathers fall past him"` in the shot, and then only the charts count as a body; or the machine of the film has counted its own drawings. It is printed in its own column, and counts neither as a body nor as stillness.

**Shots that glide or never stop** are only asked about, one by one. Three or more of them that fill more than half of 30 seconds, or of the film, are refused. The three and the half are guesses: 2 of 29 real shots do it (one stretch of 30 seconds in a hundred has more than 29 % of them, one in a thousand more than 40 %), and all six shots of a strip that the eye refused.

| **How**, one shot, of 29 real ones in talk | Asked about | Real shots asked about |
|---|---|---|
| All steps the same two pictures | 95 % of 12 or more | 0 |
| A movement over 18 pictures or 10.5 drawings, on ones and twos | yes | 1 |
| A body without a rest | over 75 pictures | 1 |
| Few steps of 3 pictures; a long movement on threes; a body for more than 71 % of the shot; never still | no, only a note | 1; 13; 6; 1 |

Together 2 of 29. The limits were set on these same shots. Guesses: all of quiet (borrowed from talk), the 15 of lively, parts at most 3 pictures apart, two bodies at once at most 3, "no snap" in the pictures (only a look).
