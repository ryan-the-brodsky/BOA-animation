# 2 State

**Guarantees:** nothing appears, vanishes or moves without a cause, and every action leaves its end behind. **Form:** the ledger `states` in the storyboard. **Program:** `board.py check` and `film`, then `night.py check`.

**At every cut ask: how did they get there?** Somebody is elsewhere, a wall is open, a thing is new: has the viewer SEEN how? If not: one more shot, a line, a sound.

Each picture is right, so nobody who looks at one sees these faults: a ball is thrown, and after the cut the thrower still holds it.

## The ledger

```json
"states": {
 "start": {"ann": {"posture": "sits", "left hand": "empty", "right hand": "cup", "wears": "red jumper"},
           "ben": {"posture": "stands", "left hand": "empty", "right hand": "empty", "wears": "green shirt", "marks": "plaster on the left cheek"}},
 "changes": [
  {"at": 494, "who": "ann", "what": "posture", "from": "sits", "to": "stands", "because": "no bus will come"},
  {"at": 530, "who": "ann", "what": "right hand", "from": "cup", "to": "empty", "because": "she gives him the cup"},
  {"at": 530, "who": "ben", "what": "left hand", "from": "empty", "to": "cup", "because": "he takes it"}]}
```

- **Everybody and every important thing** gets a start: `posture` (stands, sits, kneels, crouches, lies), both hands, `wears`, `marks` (wounds, dirt: on the person's own left or right), and whatever your story needs. A thing too: `"door": {"is": "shut"}`.
- **Every change** says from what to what, on which picture of the scene, and because of what. A cause is something the viewer sees or hears.
- Once for everybody: `neck` (shut, lies, open or none, and how) and `model` (the real picture from which hair, beard and headdress of another time are taken, or `plain`).
- `meanwhile`: what happened between two scenes, if somebody begins differently from how the last scene ended.

**What breaks stays broken.** A window is smashed, and four shots later it is whole again. Everything that breaks, vanishes, is moved, gets wet, torn, dirty, burnt, or bleeds gets a mark, with the shot from which it holds:

```json
"marks": [{"what": "window", "is": "broken", "from": 5, "because": "the ball"},
          {"what": "ann", "is": "bleeding", "how": "lip", "from": 7, "because": "she falls"}]
```

It holds in every later shot of this place, on a person everywhere, also in the next scenes, until a mark says `"is": "whole"`. A scene that goes back in time says `"before": "1-ball"` in `states`. `board.py check` prints what each shot must show, and names one that shows the old drawing or painting, or a thing that is gone. What it cannot know it asks. Then **`board.py marks FILM`**: all shots of one place side by side, the marks under each. Give them to a stranger with one question: "What is whole again that was broken, or back again that was gone?"

![Both sides of a cut, and what has changed since](pictures/2-both-sides-of-a-cut.jpg)

**Where a thing lies is said once**, at the top of the storyboard, in metres on the floor plan. Every shot whose painting shows the spot gets it, in the right place and size:

```json
"lies": [{"thing": "stand", "spot": [3.1, 3.7]}, {"thing": "umbrella", "in": "stand"}, {"thing": "bag", "spot": [2.0, 2.8], "up": 0.5}, {"thing": "hat", "held": [[0, "otto head"]]}]
```

A shot says only what changes: `"things": [{"thing": "bag", "held": [["meet", "rosa left"], [96, "tobias right"], [140, {"on": "counter", "spot": [3.4, 3.7]}]]}]`. What it leaves behind holds for every later shot. What covers what follows from the metres. `"meet"`: the picture on which hand and thing are nearest. A tray: `"rosa both"`. Glasses, a hat: `"rosa hair"`, `"rosa eyes"`, `"rosa head"`. Fields: `scripts/lies.py`, `scripts/night/Night.md`.

## Hands, and where the drawing goes

Not a state, but the plan of every shot, before anybody draws. `cel line round` refuses a new film without it:

```json
"detail": "the hand: the letter shakes in it", "folds": {"elbow": "the arm is bent"}, "bare": "his coat and the wall",
"hands": {"ann": {"left": {"does": "...", "for": "ben: he has asked for the letter"}, "right": "arms down"}}
```

- **One address.** One place gets the lines: the eyes, a hand, gathered cloth. The rest stays empty on purpose (`scripts/detail.py`).
- **Quiet acting.** A hand does something for somebody in the scene, because of something in the scene. "arms down" and "hands not seen" are full answers, and mostly the better ones. Arms that fly about without a reason come as a hint.

## What the programs compare

All of this: `board.py check` and `film` before the drawing, `night.py check` and the gates of `cel line list` after it. Somebody really stands on another floor? `posture` "stands on the stairs".

`board.py plan FILE` prints the state at the end of every shot. Give that line to whoever draws or reads the shot.

## What is left behind

The chart of a movement has the field `leaves` (page 4). It is the first thing the next drawing shows: she lies, the ball rolls away, the door hangs open. The end of a blow, a fall or a throw is a drawing of its own, and it stands at least half a second.

![First and last picture of the scene: the ledger says sits, then stands](pictures/2-first-and-last.jpg)

## Only an eye sees this

No program knows whether the plaster is on the same cheek in every drawing. Once for the finished film:

1. Last and first picture of every cut side by side: `filmcheck.py joins`. Read them like a comic strip and ask: because of what? What is left behind? Is it still the same thing?
2. `board.py marks FILM`, above. The head of one person cut out of every shot, in one row. What comes and goes is seen in half a minute.
3. A mirrored drawing changes the side of a wound, a parting, a watch.

Longer, with examples: `references/archive/continuity.md`.
