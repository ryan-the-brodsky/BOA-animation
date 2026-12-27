# One shot

> **Archive.** This was an older way of working, kept for its cases and reasons. Now in force: SKILL.md. Where the two differ, the systems pages win.

For a shot of one to six seconds, or one new gesture inside an old shot. With a working engine a small model needs 6 to 30 minutes. Go in order. Each step ends with a gate that can be answered yes or no. If the answer is no, stay on that step.

## 1. Know the ends (3 minutes)

- Look at the last picture before your shot and the first one after it. Write down: who is on which side, what is in each hand, clothes, light, which way they look, what lies on the table.
- Read the line of dialogue with its frames, if there is one.
- Write one sentence: **who wants what, what happens to them, how they feel at the end.**
- Under it, one table of cues, for example `notices 10 · touches 43 · pops 45 · happy 60`. Every other timing counts from those names. Picture and sound read the same table.
- Share out the time before you draw. The moment the shot is about and the last look get **close to a second each and come to rest**. Take those frames from the reach, the lift and the way back. In a three-second shot that is two thirds of it.

**Gate:** you can say what is different for somebody at the end of the shot. If nothing is, hold a still picture with living eyes, or cut the shot.

## 2. Frame it

- **Choose the view first.** Three thumbnails with matchstick people, half a minute each: from the front, from the side, over a shoulder. Take the one that tells your sentence without any face. This decides more about the shot than all the drawing that follows.
- Somebody looks at something, or two belong together (a man and an empty chair, a child and a dog): put both on one line across the picture, turned towards each other, with the distance between them in the middle. At a table that is nearly always the view from the side (`shots/table.py` in the kit). A person who faces us and looks sideways at a thing in the corner tells nothing.
- Decide the one thing the viewer looks at and give it room. A face that has to act needs at least a third of the picture's height.
- Is the hard action needed? Let it happen in the cut (`quiet.md`).
- Move the camera only through a place with depth, slowly, and not together with a big gesture. Then it is welcome.
- A gesture needs its shoulder and elbow in the picture. If they do not fit, step the camera back or choose another gesture. Do not shrink the arm, and do not let a hand come up from the edge.
- Give a character something to rest on, hold or lean against. Free arms cost more repairs than anything else.
- Somebody walks? Plan the footprints first and let the body follow the feet (`walk.py` in the kit does it). Never push a finished figure across the ground: that is the sliding everybody knows from cut-out puppets.

**Gate:** fill the figures with black in your thumbnail. Can you still tell who does what to whom? Then cover everything except the hands. Is it clear whose they are?

## 3. Four pictures, nothing in between

Draw only: **before, the look, the peak, the end.** Lay them side by side, about 480 pixels wide. Somebody leans, reaches, sits down or gets up? Pose those pictures first (`bodies-in-3d.md`).

- Make the difference big. Eyes wide open, head thrown back, arms off the lap. If you have to search for the difference between two pictures, double it.
- Contact in the middle of the picture: the fingers on the cup, the ring between the teeth. Sparkles and effects stay off the place that matters.
- Then look at each hand at 1000 pixels or more: thumb on the right side (`arms-and-hands.md`), fingers round the thing and not behind it, cuff on the wrist.

**Gate:** somebody who does not know the story can name the feeling in each picture.

## 4. The drawings in between

First decide what is held (`quiet.md`). Most shots need one drawing and an acting face, or one change. The rest of this step is for that one change.

- On twos: one drawing for every two frames. Camera moves and very fast arcs change on every frame.
- Order: eyes, then head, then body, then hand. Before a big move, a small one the other way.
- Fast in, slow out, then hold still. A rule of thumb at 24 frames a second:

| Move | Frames |
|---|---|
| Glance | 2 to 4 |
| Blink | 6: lid down 2, shut 2, up 2 |
| Head turn, with a blink on the way | 6 to 10 |
| Hand up to a gesture | 8 to 12 |
| Hand down again | 10 to 16, slower than up |
| Picking something up | reach 8, close the fingers 4, a beat of 2, lift 8 |
| The pose afterwards | hold at least 12, better 24 |
| A picture without words that must be understood | 48 |
| A word on a sign | 72 |

- An arm turns at the shoulder and the elbow. Move angles, not points, so that its length stays the same.
- Change the hand from one shape to another while the arm is already moving, over 4 to 6 frames.
- The last drawing of a lowered arm has to match the arm at rest. Compare those two, one above the other.
- While a drawing is held, every line is identical. The seed of a wobble never depends on the frame number.

**Gate:** open every second frame of the gesture. No hand skips, nothing appears for one drawing only, nothing passes over a face without a reason, and nobody's hand crosses somebody's chest or lap on its way.

## 5. A last beat

Something happens because of the peak, and the character feels something about it. Hold that pose. You know what is coming, so you will always cut it too short.

**Gate:** the last picture alone tells how it ended.

## 6. Check

- First and last frame against the neighbours: seats, glasses, clothes, light, direction of the eyes.
- Run the gate of the engine (`gate.py` in the kit), then `scripts/filmcheck.py pops`, `steps` and `flicker` on the drawn frames. A shot made of held poses jumps on purpose at its cues. Tick each jump off against the table from step 1. A jump that is not in the table is a mistake.
- Give ten stills to a fresh reader (`filmcheck.py blind`, `assets/templates/hand-reader.md` and `first-viewer.md`) and ask only "what happens?" and "whose hand is it?".

- Then the drawing itself: `scripts/reading.py SHOT.mp4 --out FOLDER` makes the pictures and the two pages for two more readers (`checking.md`).

**Gate:** the reader tells your sentence from step 1 without help.

## 7. Stop

If something has not worked after three tries, take it out and say so. A half-good replacement for a good drawing is worse than none.

**Report:** what changed (frames), what you checked, what you are not happy with, one line per sound with its frame, and what a neighbour has to know (a cup moved, an arm stays up).

## What small models stumbled over

- The camera was too far away and the eyes were half shut, so the peak was easy to miss. Step 3 cured it.
- They drew the whole shot first and looked at the end. Four pictures first saves most of the time.
- They trusted a sheet with one picture a second. A hand that crosses a body for four drawings does not show on it.
- They copied an example without checking it. If the example in the notes has its thumb on the wrong side, every copy has it too.

## What a strict judge wrote about four good attempts at the same shot

A man reaches for his tea, finds it cold and looks at an empty chair, three seconds. Four agents drew it, and a stranger judged without knowing who had these pages.

- The best one was not the best painted. It was the one in which the whole man played: he leaned in, sipped, drew back, looked into the cup, and lifted his head to the chair. **Acting and staging first, paint last.**
- All four hurried the moment itself (6 to 12 frames) and the last look (10), and spent the time on the reach.
- A sleeve or jacket on the other side lay over the reaching hand for twenty drawings. Look at the hand in every drawing, not only in the key ones.
- The mug got a fifth smaller in the hand and grew again on the table.
- The mug stopped at the chin. Finish the gesture, or nobody knows that he drank.
- The other arm hung dead. Let it lie on the table, hold the saucer, or rest on the knee.
- A full cup has weight: the shoulder drops, the sleeve drags, the lift starts slowly. All four lifted it like paper.
- A lock of hair crossed the eye in the one drawing that had to show the feeling.
