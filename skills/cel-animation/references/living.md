# People who live, and do not shimmy

Two faults, and too much of the cure for one is the other.

**Too little:** an arm goes, the rest stands, everything stops in one picture: a puppet. **Too much:** the chest goes there and back for every pose, the shoulders jump with every word. Watch the base of the neck, not the hand: does it go on when the hand is there? How often does it turn?

## What people do

From 36 recordings of people who talk, point, quarrel. An arm = 100.

- **Changes of direction in three seconds:** people 2, hardly ever over 4. Ours: 0.5 "puppets", 4.3 "too much".
- **In the half second after the hand has stopped** shoulders and hand go on by 8, hardly ever under 2. Our puppets 2.5, cartoons of 1941 14.
- **The chest is furthest** 11 pictures after the hand, a puppet's with it.
- **A shoulder** does not lift while its arm hangs: 0 cm, hardly ever 2.4. Ours: 7.

**How far is style, back and forth is the mistake.** In ten anime clips the body goes up to ten times as far as our puppets and turns round 0 to 1.5 times.

## The spring and its trigger

The body hangs on the hand as on a spring. The chest goes 13 percent of its way (hips 9, head 12), begins with it, needs 9 pictures more, and comes back once, a little.

The trigger is a budget. Wind-up, overshoot and settling are three changes of direction; people make two in three seconds, excited three and a half:

- **Only the largest gesture in three seconds** gets the whole spring. The others come without wind-up and overshoot.
- **A stressed word belongs to the head,** never to the shoulders.
- **Shoulders go up** for a fright, a real shrug, shrinking away, or an arm above them. Once in a shot.

## In the chart

`chart.py` lets the chest of a gesture begin with the hand and arrive 8 to 12 pictures after it; in a row of movements only one in three seconds winds up.

- **Too little?** The hand arrives on a drawing of its own (`"is": "extreme"`, with a pose) in which `spine` has done half of its way; `rest`, with all of it, comes 12 pictures later. `lean` and `bend` are seen, `twist` hardly.
- **Too much?** Take `windup` and `over` out of the smaller gestures and `shrug` out of all. A word is a `nod` of a `bend`.
- **Meant so:** rage, slapstick, begging, a statue? `"without": {"living": "why"}`, or in the shot `"meant": {"living": "why"}`.

**Your own drawing code** (`scripts/living.py`): `spring(way_of_the_hand, "chest")` is the way of the chest, `calm(values)` takes out changes of direction that are too small or too soon, `budget([(picture, size), ...])` says which gesture gets the whole spring.

**A shot in several pieces has one movement.** A body that begins anew at a join snaps; `filmcheck.py steps` against the last version sees it.

## Natural acting or anime

- **Natural:** 16 to 24 pictures into the pose, on an arc. The chest goes 8 to 25 of the hand's 100 and on for 10 pictures more. Small life never ends.
- **Anime:** a snap, 4 to 7 drawings on twos. The chest goes 20 when calm, 70 in theatre. It settles in ever smaller steps for 10 to 30 pictures, then really stands, 12 to 40, while the mouth talks.

## Check

`cel living FILM 102` measures a shot, `FILM ann-waits` a take, `TABLE.csv` joints or marks by eye, `CLIP.mp4` any film on a Mac. No arm seen, no number. The gate `living` measures every shot, `chart.py test` prints a line. Whoever turns round twice in two seconds goes to a small checker (`whatmoves`): is there a reason?

**It does not see** seams, a wrong pose, a dull gesture. **How good is it?** Found: all four clips the client called too much, 22 of 50 gestures of a film they called puppets. False alarms: 6 percent of other recordings, 47 of 160 stretches of 1941 cartoons, mostly fights. The checker: 15 of 18 real wobbles, 2 of 28 healthy strips.
