# Acting

Read before anybody moves. Hands have their own page (`arms-and-hands.md`). How much moves at all is decided first, in `systems/6-acting-and-voice.md`: the drawing is held, one thing changes, then it rests. This page says WHICH one thing, and when.

## Three questions

1. What does this person want right now, and what do they do to get it? If the answer is a feeling ("sad"), look for the thing they do because of it.
2. What do they see or hear that changes something? That is the moment of the shot. Everything before leads to it and everything after follows from it.
3. Who listens, and when does it hurt them? The listener reacts a beat after the word. Often that is the better picture.

If nothing changes for anybody, keep the shot still.

## Give talking people something to do

Two heads that talk from the chest up are the stiffest thing in cheap animation. Give the scene a job that gets harder while they talk: a table that is laid, a wire to untangle, a lunch that gets smaller each time we come back. Then the words can be quiet. **Show the job in stages, across the cuts,** and not as work of the hands in every shot: we did that, and the client found it hectic.
Two things on the table can carry an idea better than two faces: a salt and a pepper shaker, one stood on top of the other, were the clearest picture of "somebody is always on top".

A cutaway has to add a fact that the line does not say. Do not illustrate figures of speech.

## Bring a talking body to life

Eight readers went through every drawing of our finished film. All of them said the same: single gestures, faces and things are well drawn, but below the chin the speakers are photographs, and the listeners do not listen. More movement is not the cure: when we answered with more of it, the client called the film busy. A key drawing that already shows the thought is the cure, and in some of the shots **one decision,** on the word that matters, and then quiet again. In a quiet film nearly half of the shots have none.

1. **Find the word** that changes something, and the frame on which the voice is loudest there: `python scripts/filmcheck.py accents voice.wav` lists them.
2. **Choose one:** lean in, draw back, straighten up, sink, turn to somebody or away, tip the head, drop the shoulders, put the weight on the other elbow. If the listener has more to lose, let the listener do it: a swallow, eyes to the door, a look at the hand on their arm.
3. **Time it:** start 6 to 8 frames before the word and be there on it. Eyes first, head two frames later, shoulders and arms two to four frames after the head. Go a little too far, come back in one or two drawings, stay.
4. **Size it for a phone:** when the bust fills half the picture, the head moves 12 to 24 pixels of 1920 and turns 3 to 6 degrees. Less looks like a mistake. The shoulders stay down (`living.md`).
5. **Lean from the hips.** Body, collar, neck, head and both arms go together. A hand that rests on a table stays where it is, and the elbow gives.
6. Look at the lower edge and the sides of the picture: nothing may open there. And end in the pose with which the next shot of the same person begins.

## Turning, and changing place

- **A head that goes from left to right needs a drawing from the front in the middle,** better three in all. A blink does not hide a flip.
- **If only the head looks the other way, the body stays:** buttons, pocket, parting and shadow keep their side. Do not mirror the whole figure. Take the head off at the collar and turn that. In our film four whole bodies had flipped over with the head. No reader noticed; `filmcheck.py steps` did.
- **Whoever changes place takes steps,** also when only the chest is in the picture: down, up and over, down, once for each step, shoulders tipping towards it. Somebody who arrives without that glides like a chess piece.
- Getting up and sitting down (posed in 3D first: `bodies-in-3d.md`) have three pictures at least: weight forward with a hand on the table, half-way with the back bent, there. Hips and head do not travel at the same time, the seat gives a little, and a glass in the hand arrives two to four drawings after the body.
- While somebody walks, the wall may go past. When they stand, it stands. A background that drifts behind two people at a window makes them float.
- What hangs on a body comes after it: tie, hair, coat, the other hand, two to four frames later.
- Tails, ropes and tentacles have their own rule, at the end of `arms-and-hands.md`.

## Order and weight

- Eyes first. Then the head, with a blink on the way. Then the shoulders. Then the hand. Two to four frames between each.
- Before a big move, a small one the other way. After it, the pose goes a little too far and settles back in two or three drawings.
- Something heavy is felt in the shoulders before it leaves the ground, and it takes two hands.
- Whoever stands stands on both feet, with the weight on one of them. Both knees and both shoes are visible, a little apart. A person who seems to stand on one leg is a very common fault in full figures.
- Whoever sits is held by the chair. The back does not slide, and the bottom edge of the body does not bounce with each word.
- Steps: about 12 frames each for a calm walk. The foot on the ground does not slide: plan where the feet come down, then let hips and head follow (`walk.py` in the kit). Head and hips rise and fall a little, twice per pair of steps.

## Stillness

- One clear gesture for a line of dialogue at most. No gesture for most of them.
- Hold the pose to the end of the line. Do not go back to a neutral pose between sentences.
- A held drawing is not dead if the eyes live: a blink every three to five seconds, one small change of direction, never on a regular beat. In conversation people blink when they turn their head and when a thought ends.
- Nothing rocks, floats or breathes as a stiff piece. Whole-body sine waves are the mark of cut-out animation.
- The bigger the news, the less they move. Then the camera waits too.
- But a face that does not change for ten seconds while the person says something frightening is not calm, it is unfinished. One look away and back is enough.

## Held people that live

`"lives": true` in the row of a person, or `{"mood": "tired", "beats": [[96, "swallow"]], "drift": 0.5}`: a held drawing breathes, thinks before a sentence, nods with the stress and answers what it hears. Every line is drawn anew, nothing slides. It works for the people of this skill and for people that a file of the film draws (`"by"`). A picture from another program stays as it is. Example: `assets/example-film/talk.json`.

- **What it brings.** People who only listen had 0 to 7 new drawings a second, with it 10 to 18 (54 people of one film). The feet stay, and so do hands that hold something, touch somebody or lie on a table.
- **What it costs** at 1920, in computing time. With one person 1.63 instead of 1.19 seconds for a new picture. With three people 1.53 instead of 0.52, and 22 instead of 12 new pictures a second: 34 instead of 6 seconds for one second of film (two shots measured).
- **When not.** `night.py alive` names whoever has fewer than 8 new drawings a second. With 10 or more and no rest longer than half a second, leave it away: one sees no difference and pays for it. Count on the finished take: we chose on stand-ins with five or six key poses, and seven of 33 rows were needless once the real takes came.
- **`"drift": 0.5`** where a pause is wanted, or where somebody else in the picture is to be looked at. Breath and answers stay, the small movements in between get half as large.
- **Moods:** calm, tired, afraid, proud, hurt, angry, eager, cold. They decide how deep somebody breathes, how large the small movements are and how a strong word is taken: with a nod, a sinking, a start, a swallow. All words: the beginning of `scripts/night/alive.py`.

## Faces

- Brows, lids and the corners of the mouth carry the feeling. The size of the eyes carries the shock.
- Lids that cut the pupil in half look bored. For attention the upper lid just touches the iris.
- Both eyes look at the same point. Check it at full size: draw a line from each pupil.
- The head turns with the nose, the ears and the hairline together. If only the features slide across an egg, it is a mask.
- A small smile in a wide shot is not seen. Shoot the joke close, hold it for half a second after it is complete, then go wide.

## Mouths

- Lips move only while that person speaks, and rest closed otherwise. Check with the list of lines and frames.
- Six shapes are enough: closed (m, b, p), a little open, wide open (a), wide and flat (e, i), round (o, u), teeth on lip (f, v).
- Choose the shape from the loudness and the sound of the voice, on twos, and never the same shape for four drawings running in a loud passage.
- Closed lips on m, b and p matter more than all the others together.
- The jaw moves with the mouth, a little.
- If the lips are drawn by numbers, draw every shape with every face once, large. The smallest shape breaks first. In our film the corners of a pursed mouth (u, w) sank as far as those of a wide one, and one raised brow pulled at them as well: on every "you" the mouth became a fish hook, in 94 of 1089 spoken drawings. How far corners rise, sink or are pulled has to shrink with the width of the mouth.

## Things

- A thing was there before it is picked up, and it is gone afterwards. It stays the same size in the hand.
- A pour lands in the glass, and the level rises.
- Food gets less. Cigarettes get shorter. Clocks move on. These small truths tell the viewer that time passes.
- Glasses, plates, phones, seats, doors stay where they are across the cut. One plan of the table for the whole scene: who sits where, on which side the camera stands.

## Crowds

- No stamped repeats. Ten different people in front, simple shapes behind, dark or pale by distance.
- Two or three of them do something small: laugh, look over, lift a glass. Not at the same time.
- Everybody in front of the camera has a whole body or is cut by the picture edge, never by nothing.
- Nobody in the crowd looks into the lens, unless that is the joke.

## Comedy

- The straight face is funnier than the grimace. Four serious directors who go on eating their lunch while they decide about somebody's life were the best joke in the last act.
- Plant, wait, pay off. The third time is different.
- After the punch, hold. The laugh happens in the pause.
- One joke at a time in the picture. Nothing funny in the background while the important thing happens in front.

## The check

Cover the mouth: is the feeling still there? Cover the face: does the body say it? Cover the hands: are they needed? If the hands are not needed, put them down.
