# Key drawings: few, held, good

> **Archive.** This was an older way of working, kept for its cases and reasons. Now in force: systems/3-body.md. Where the two differ, the systems pages win.

Read when you reduce a film to its drawings, and before you order one.

Contents: [reduce the figures](#reduce-the-figures) · [reduce the places](#reduce-the-places) · [order a drawing](#order-a-drawing) · [a drawing whose face can act](#a-drawing-whose-face-can-act) · [funny by accident](#funny-by-accident) · [look at it](#look-at-it)

A key drawing stands still for seconds, often large, while the face acts and the camera moves. So a few must be very good, instead of many passable.

## Reduce the figures

Go through the shot list and write one line for each POSE, not for each shot (`assets/templates/keys.csv`):

1. For each shot ask: who, seen from where, in which pose, down to where? Put shots with the same answer into one line.
2. **Merge.** Would the pose of another line tell this moment as well? Mostly yes. A calm three quarter view with the hands at rest carries most of the talking.
3. **States are switches, not drawings:** clean, torn, dirty, glasses broken, another light. The same drawing with one part changed.
4. **Mirrored counts as the same,** if letters, scars, parting and light are drawn anew for the other side.
5. Leave out hands that the story does not need. "Both arms hang, hands outside the picture, the face does all the work" is a good line.
6. Write into the line what has to move beyond the face: "head drops", "hands come up". For `night.py` each of these is a state of the drawing, or a second one.
7. Count the shots of each line and sort by the count. Ours: the first ten of 75 lines carried a third of all uses. They are drawn first and by the best hand.

234 shots needed 75 lines. The first ones carried 12, 11 and 10 shots, and only nine lines served a single shot. Each of those needs a good reason.

## Reduce the places

The same with `assets/templates/places.csv`: one line for each place AND hour, because light makes another place. Two or three cameras for each, chosen so that the picture is calm where the heads will be. Write down where people act, in metres from the camera, and which near things get a layer of their own. Our list had 18 lines. One hall carried 28 shots with three cameras. A plain colour is a place too: 17 shots.

## Order a drawing

`assets/templates/key-drawing.txt` is the order to hand out. What must stand in it, and why:

| In the order | Why |
|---|---|
| How it is used: held, large, for so many shots | Then the artist does not save on hands and neck |
| The rows of the list, and the shots that use them: what is the moment? | A pose without a moment is a mannequin |
| Body posed in 3D first, silhouette filled black and judged | Weight and foreshortening cannot be repaired later |
| Head from the approved sheet, turned with its planes; hands from the 3D hand or the kit | Nothing important is invented twice |
| Long lines, then hard shadows that turn with the form, light from one side | |
| Hard things may be left out | Principle 1 |
| Deliver each file when it is finished. Enlarge head and hands twice, repair, only then the next | Ten unfinished ones help nobody |
| What to do when time is short: fewer but good, in this order | |

About five minutes for each drawing was our plan, with everything above ready.

## A drawing whose face can act

The figure stays the same from picture to picture, and `scripts/night/night.py` bends only the face. For that a drawing in code must contain:

- **Named parts:** `with c.part("eye"):`, and so on for face, iris, brow, mouth, hair. Hair beside the chin is hair, not face, or it opens with the jaw.
- **Whole forms under every overlap:** the shirt goes on behind the arm, the neck behind the chin.
- **The face at rest:** mouth shut, eyes open. The line between the lips is one path.
- Nothing else. Other mouths, shut lids and brows are made from these lines.

```
night.py gate FILM NAME     18 faces on one sheet, and the faults that can be measured
night.py yes  FILM NAME     after you have looked at it, large
```

**It can:** ten mouths, lids, gaze, brows, smile, five ways to listen, a head that turns 10 degrees and nods 6. **It cannot:** move an arm or the trunk, turn further, or act with a flat PNG. Those need another drawing, or drawn heads. Start with the front three quarter view. How to draw one: `scripts/night/Night.md`. (Old way. People now come from `cast/` and charts.)

## Funny by accident

A tiny change gives a face a second thought that nobody wanted. In this order, because the first ones spoil all the others:

| Look at | Test | Often the cure |
|---|---|---|
| Gesture | small as a stamp, face covered: what just happened? | push the lean or the turn |
| Weight | a line down from the middle of the body meets the standing foot, or falls between both | hips over that leg, the other knee bends |
| Hips and shoulders | do both slope the same way? Then the trunk is a box | the shoulder over the high hip goes down |
| Neck | do the shoulders stand below the chin, and is there neck between jaw and collar? | heavy people lose it first; the back of the neck runs into the shoulder |
| Skull | take the hair off: is there a round head behind the ear? | ball first, then the side, then the jaw |
| Turn | do brow, nose, mouth and chin point the same way? | a middle line over forehead and chin, the far half shorter |
| Eyes | cover one: does the other still look at the same thing? Is there white all round the iris? | the upper lid covers a quarter of it. Open height .28 to .40 of the width is quiet |
| Expression | do brows, eyes and mouth all rise together? | one of them leads |
| Mouth | is there a reason to show teeth? | the line of contact, bent round the teeth, then the shadow under the lip |
| Outline | two equal curves on both sides of a limb? It looks inflated | a straight stretch opposite the swelling |
| Cloth | what pulls or presses each fold? | take out the others |
| Shadow | can one lamp explain nose, chin and sleeve? | small patches become one hard shape; in a bright face 7 to 17 per cent of the skin |

The numbers are for natural adults in daylight. They are where I begin and not a law.

## Look at it

Before the artist goes on, and again at the gate: neck, eyes, line of the mouth, five fingers, thumb on the right side, cuff, shoulder. Then turn it over and look again.

What came back from our first round: a neck a quarter too long and a collar that stood off from it. Two arms that were mirror twins with sleeves like boxes: one hand higher, shoulders against the hips. A kneeling boot like a block: ball of the foot down, heel up. And an extreme close-up that was a mask: **a face as wide as the picture needs its own drawing,** with lids that have thickness, the inner corner of the eye, planes of the nose and brows in groups of hairs. Enlarging the normal head is not enough.
