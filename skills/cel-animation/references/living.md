# People who live, and do not shimmy

Three faults, and too much of the cure for one is the next. **A puppet:** an arm goes, the rest stands, everything stops in one picture. **A shimmy:** the chest goes there and back for every pose. **A sway:** everybody drifts all the time. Watch the base of the neck: does it go on when the hand is there, how often does it turn, does it ever rest?

## Movement needs a reason, stillness needs none

A strong word, a gesture, a reaction, a breath before speaking move a body; then it rests. Whoever listens may stand quite still, a speaker too. Real people drift all the time; in a drawing that reads as "everyone constantly swaying for no reason" (a director).

- Name the reason of every movement and let a program refuse one that has none: `without_reason(values, reasons)` in `living.py`.
- Look below your own layer for breathing by the clock.
- Too quiet? Add a clear gesture that ends, never the drift.
- Behind a table somebody leans from its edge upwards; a hand that lies there stays.

## What people do

From 36 recordings of people who talk, point, quarrel. An arm = 100.

- **Changes of direction in three seconds:** people 2, hardly ever over 4. Ours: 0.5 "puppets", 4.3 "too much".
- **In the half second after the hand has stopped** shoulders and hand go on by 8. Our puppets 2.5.
- **A shoulder** does not lift while its arm hangs: 0 cm, hardly ever 2.4. Ours: 7.

**How far is style, back and forth is wrong.**

## The spring and its trigger

The body hangs on the hand as on a spring. The chest goes 13 percent of its way (hips 9, head 12), begins with it, needs 9 pictures more, and comes back once, a little.

The trigger is a budget. Wind-up, overshoot and settling are three changes of direction; people make two in three seconds:

- **Only the largest gesture in three seconds** gets the whole spring. The others come without wind-up and overshoot.
- **A stressed word belongs to the head.** Shoulders go up for a fright, a real shrug, shrinking away, or an arm above them, once in a shot.

## In the chart

`chart.py` lets the chest of a gesture begin with the hand and arrive 8 to 12 pictures after it.

- **Too little?** The hand arrives on a drawing of its own (`"is": "extreme"`, with a pose) in which `spine` has done half of its way; `rest`, with all of it, comes 12 pictures later.
- **Too much?** Take `windup` and `over` out of the smaller gestures and `shrug` out of all. A word is a `nod` of a `bend`.
- **Meant so:** rage, slapstick, begging, a statue? `"without": {"living": "why"}`, or in the shot `"meant": {"living": "why"}`.

**Your own drawing code** (`scripts/living.py`): `spring(way_of_the_hand, "chest")`, `calm(values)` against small changes of direction, `budget([(picture, size), ...])` for the one whole spring.

**A shot in several pieces has one movement.** Else it snaps at the join; `filmcheck.py steps` against the last version sees it.

## Natural acting or anime

- **Natural:** 16 to 24 pictures into the pose, on an arc. The chest settles softly for 10 pictures more and rests as long as it likes.
- **Anime, and only there:** a snap, 4 to 7 drawings on twos. The chest goes 20 when calm, 70 in theatre, settles for 10 to 30 pictures and stands for 12 to 40, while the mouth talks.

## Check

`cel living FILM 102` measures a shot, `FILM ann-waits` a take, `TABLE.csv` joints or marks by eye, `CLIP.mp4` any film on a Mac. The gate `living` measures every shot. Whoever turns round twice in two seconds goes to a small checker (`whatmoves`): is there a reason?

**It does not see** seams, a wrong pose, a dull gesture. **How good is it?** Found: all four clips the client called too much, 22 of 50 gestures of a film they called puppets. False alarms: 6 percent of recordings. The checker: 15 of 18 real wobbles, 2 of 28 healthy strips.
