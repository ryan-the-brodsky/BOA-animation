# What a chart can say

Page 4 (`systems/4-movement.md`) has the way and the rules. Here are the longer explanations of its words.

## Hands

**Hands find things by name.** `"right hand": {"to": "thing:tray left"}`: the program looks where the storyboard puts the tray and where this person stands, for a short woman and a tall man alike. Also `right`, `top`, or nothing for its handle or middle. A point of the painting: `"spots": {"door handle": [2210, 960]}` in the chart, then `"to": "spot:door handle"`. So write the storyboard first. On a place that was painted from a floor plan the program also knows how far away the counter is, and the hand goes over it to the thing. `"to": "plan:5.2, 1.9, 1.05"` is a point of that plan in metres (along, across, up), good to about 10 cm: the wall she leans on, a door. `["own", left, forward, up]` counts from the person, forward is where the FEET point, not the eyes. The goal is the PALM; the fingertips hang 9 cm lower. For the tip: `"at": "tip"`, for a grip round something: `"hold": 0.04`, how thick it is there, and `"along": "up"`, where its upper end points. The film lays the thing into the line of that fist, fingers before it, palm behind it, and turns it with the hand.

**A hand on its way to a thing** needs no drawing from you between start and `contact`: the elbow goes back and up first, the hand hangs from the wrist and comes up close to the body, the fingers open on the way, the last drawings are slow. It never swings through the table.

**From hand to hand.** First the giver's chart and `test`, then the taker's with `"to": "thing:bag"`: the program knows in whose hand the bag is at that moment and gives the free side of it, lower than the first hand. Two hands never hold the same spot. In the storyboard the bag changes its owner two pictures after the taker's `contact`; the giver's hand stays there two to six pictures more, opens, and goes (his `rest` later than that). `night.py check` says when both hands lie over each other or when the giver is gone too early.

![From hand to hand: four moments](../systems/pictures/4-from-hand-to-hand.jpg)

**Feet.** Whoever changes the way of standing steps with one foot after the other; the program does that. If all of a body is more than 1.5 cm over the ground and nothing says that it jumps or falls, the chart is refused: "nobody stands".

## Walks

**Walks** are one line, and no drawings: `"walk": {"mood": "tired", "way": [[0, 0], [0, -4]], "stop": true}`. Steps, weight, late arms, drawings and contacts follow from it, for every body. `way`: metres on the floor, along -y; `seen.looks` 80 lets it go to the right on screen, 0 towards us. `stop`: true (arrives at the end of the way), a picture, or false (walks through). Moods: calm, brisk, tired, sad, angry, hurried, old, proud, heavy, or `["calm", "angry", 0.4]`. How fast: a grown-up calm 1.1 to 1.2 metres a second, brisk 1.5 to 1.6, hurried 1.7 to 1.8. So who hurries behind somebody calm gains a metre in two seconds. `"changes": [[40, "hurried"]]`: another mood from picture 40 on. `"holds": {"left": 0.035}`: this hand is closed round something so many metres thick. Two people never walk in step: give the second another `at` and another mood. Starting from a standstill: `chart.py new "walk from standing"`; it goes straight on, so let a person turn first (kind `turn_round`) and begin the walk in the new direction.

Somebody looks around while walking: `"more": {"hyaw": [[0, 0], [20, 0], [32, 45], [60, 45], [72, 0]]}` turns the head to the left (minus: right) between these pictures. `hnod` lowers it, `twist` turns the chest.

Who comes in walking and then does something else: let the walk stop (`"stop": true`), and write `"begins": "ann-walks"` into the next chart, with `{"pose": "stand"}` as its first pose. Then the first drawing is the body as the walk has left it, bone by bone, and the feet stay where they were set. The other way round too: `"begins": "ann-takes-it"` in the chart of a walk, and trunk, head and arms go over into the walk from there.

**A run** is one line too: `chart.py new run otto-runs otto FILM`, `"run": {"for": 72, "on": 2, "phase": 0}`: so many pictures, for every body, one round of two steps out of a recording again and again. A grown-up makes about 2.9 metres a second. `phase` 0 to 1 is where in the round it begins; two runners never have the same. `start`: metres before (minus) or behind the mark. What this moment needs otherwise stands beside it: `"curves": {"hyaw": 40}` looks over the left shoulder.

**A camera that goes along** has a new place on every picture. Then walk and run are drawn on ones too, `"on": 1`, or the figure trembles in the frame; `board.py film` says so. That is dear: two people for eight seconds are 384 drawings, about twenty minutes in ink. Give the camera short journeys.

## Several movements in a row

`chart.py new "set_down+24+reach_take" ann-serves ann FILM` makes one chart of three things: she sets down, waits 24 pictures, reaches and takes. Every `rest` ends one movement, its `hold` is the pause. Each part is judged by its own numbers. Only one in three seconds winds up.

## Two people

**Two people in one chart**, because one touches or answers the other: the second is a whole chart of its own under `"and": [{...}]`. A hand goes to `["ann", "left shoulder"]`, also when Ann has a take of her own in the same shot (hers first). The second one answers later: its first drawing has a later `at`.

## Going to a chair and sitting down

In 0.7 seconds a man jumps from beside the chair to in front of it. It wants about 1.6 seconds, 19 drawings on twos, in this order (from one finished shot):

1. Eyes and head go to the seat; the weight goes back once.
2. The chest falls forward BEFORE the foot leaves, the hips follow, the foot lands.
3. Second step. During it the far hand already goes out for the armrest and lies on it 2 pictures after the foot has landed.
4. The body comes up and round with its back to the seat; the head turns behind closed lids. Both feet stand: a stop. The other hand lies down.
5. Only now down: chest and head first, the hips last. The drawing of the contact is LOWER than the resting one, for the cushion gives; a third back up, then rest.

The test for every change of place: put a point on each foot that stands. **Did the body change its place, and no foot was lifted in between? Then drawings are missing.**

## Taking a thing just before a cut

Otherwise it is simply in the hand in the next shot. Eight pictures are enough: the hand closes; the near end lifts while the far end still lies; the far end comes off and hangs after the hand; the thing turns, the back begins to straighten. Cut in the middle of that. The arm that was stretched opens slowly (elbow 6, 24, 50, 76 degrees), or the elbow jumps on the first drawing. In the next shot the heap has one thing less.

## Falls, throws, runs

**Falls, throws, runs, anything copied from a recording:** poses are too coarse there. Look first whether it is on the shelf of finished movements (`chart.py kinds`, at the end): `chart.py new "trips and falls" leo-falls leo FILM` fits it to Leo's legs, and a tall person falls longer. Else give `curves` instead of poses: for every joint its own keys, [[picture, value], ...]. The words and signs stand in `scripts/stage/doll.py`. `"air": [10, 16]`: between these pictures the body flies, and gravity makes the height. A good one goes onto the shelf, `scripts/stage/movements/`, with its source.

## A small movement out of a finished drawing

A held pose may stand as long as nothing happens to the person. Somebody who talks gets `"lives": true` in the storyboard (page 6) and needs no chart: a breath before the words, a nod with the strong one. For one movement that counts, a nod, a lean: `chart.py new bend NAME WHO FILM` writes the form, `make` takes a second, because nothing is drawn anew: every point of every line goes where a bending body carries it. The first drawing is the finished one itself, so a held pose begins to live without a step, and a movement goes on after it has come to rest.

```json
{"who": "ben", "kind": "bend", "of": "ben-waits", "because": "she has said it", "leaves": "he leans to her", "hands": "go",
 "drawings": [{"at": 0, "is": "start"}, {"at": 5, "is": "windup", "nod": -2, "lean": -0.004},
              {"at": 15, "is": "over", "nod": 8, "lean": 0.035}, {"at": 21, "is": "rest", "nod": 7, "lean": 0.034, "hold": 30}]}
```

| Word | Does | Most |
|---|---|---|
| `lean` | the chest comes nearer to us, part of its size | 0.06 |
| `tip` | the trunk tips forward round the belt, degrees | 6 |
| `nod` | the head goes forward round the neck, degrees; it comes two pictures after the trunk. From the front it is a tilt to the side | 12 |
| `down`, `side` | the trunk sinks or shifts, in heads | 0.15 |
| `shrug`, `breath` | the shoulders go up, in heads; the chest gets wider, part | 0.14, 0.04 |

Hair that reaches the neck flies by itself: it stays behind the head, passes, settles, and the take ends 8 pictures later for it. `"hands": "stay"` when they lie on a table, a rail, a knee. What goes further, turns, or moves a hand by itself is a chart of the kind `gesture`. Looked at large on two people, one standing and one sitting; on others look yourself.

## How a movement comes to rest

Numbers from seven shots of ours, not from measured films. The chart program does points 2 to 5 by itself from `leads`, `follows`, `over`; you need them when you write `curves` or draw by hand.

1. **Begin at the end.** Take the held drawing from the program that draws it. Every curve ends exactly there. If a cut shows the same person again, the first drawing after the cut is the goal.
2. **What makes the person move says which part leads.** A wish: eyes, head, chest, elbow, wrist, fingers, then what hangs. A blow from outside: hips, back, arm, the thing in the hand, the head last.
3. **Each part has its own curve** and begins one or two drawings after the part that carries it. The chest ends last: `references/living.md`.
4. **What hangs** first stays behind, then goes too far, then comes back. Too far: wrist 2 to 6 percent of its way. Something long and soft: 10 percent at the root, 20 in the middle, 35 at the tip.
5. **An arm that comes up in 24 pictures,** on twos, in percent of the way: 1, 5, 11, 20, 21, 17, 13, 9, 3, then 3 percent back in three small drawings.
6. **What holds something stays where it is.** The trunk moves, the elbow gives. If the arm gets too short, bring the trunk nearer. Never let the hand slide on the thing.
7. **A hand from the lap** comes up in front of the person's own body, not across the neighbour. The drawn forearm never gets shorter than two thirds, or the cuff sits at the elbow.
8. **The shadow** stays on its side of the sleeve until the movement is over.

## Two steps, from standing to standing

1. The first and the last drawing are the ones in which the person stands anyway.
2. **The feet first,** as places on the floor: when each leaves, when it is down, from where to where. In between it stands perfectly still. The second foot leaves on the picture on which the first comes down. A calm man of sixty: 11 or 12 pictures in the air, 3 percent of his height high, heel up 25 degrees when it leaves, toe up 14 when it lands. The last step is short and brings the foot beside the other.
3. **Then the trunk over the feet:** 8 pictures to get going, 8 to stop. Lowest when a heel lands, highest when the legs pass. A small sinking before the first step.
4. **Arms** against the legs, 10 degrees each way, the forearm two pictures later. The hem trails, and swings past when the person stops.

**Check:** measure how much of the picture changes from drawing to drawing (`movement.py`). It must be ONE hill: up once, down once. A second hill is a jump; enlarge the two drawings beside it.

## Somebody who flies

Settings that read well in two shots of ours, not measurements. Pictures count from 0.

- **Weight comes before flight.** A quiet rise: heels leave the ground at 20, one foot at 29, the toes of the other last at 34, fastest at 60, highest at 90; then hanging, 2 cm up and down in 46 pictures. A violent one: a deep crouch (42 cm), one breath held, the push only 4 pictures. Order: hips, chest, arms, heels.
- **Landing.** The way down shrinks to nothing. The deepest crouch comes 5 to 8 pictures after the touch, not at it. The trunk follows the knees, hanging cloth comes last. Dust and small stones answer one picture after the touch. In a fast throw the sleeve stays within about 1.5 cm of the arm.
- **People on the ground know it earlier** than the landing: eyes up, then down with the one who comes, then on the face.
- **Hanging in the air:** one knee bent, arms open, an outline that can be read. Cloth and hair go on in new drawings, the head turns once, nothing else moves. A cape, a scarf or a coat tail is never narrower than a head unless it is seen exactly from the edge; it lies behind the back while the person hangs, and turns towards the picture like a sail in a turn.
- A new drawing on every picture while the body travels, on twos while it settles. Head, chest, arms and cloth stop on different pictures.
- Show two finished drawings before you ink a hundred.
