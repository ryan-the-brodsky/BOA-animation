# Arms and hands

The fault that viewers name first is an arm that sticks up from nowhere. This page is about never drawing one, and about finding the ones that are already there.

This is how arms and hands are built. For a single fault ask the library, it has more than forty cards on hands and arms, some with a picture: `python scripts/faults.py before "she picks up the phone"` before you draw, `find "looks like a paw"` when something looks odd, `ask hands arms` for the questions to a reader.

Contents: [the way of every hand](#the-way-of-every-hand) · [the test](#the-test) · [thumbs](#thumbs) · [palm or back](#palm-or-back) · [arm, shoulder and chest are one body](#arm-shoulder-and-chest-are-one-body) · [building the limb](#building-the-limb) · [which way an elbow bends](#which-way-an-elbow-bends) · [the scooping hand](#the-scooping-hand) · [the neck](#the-neck) · [two people who look awkward together](#two-people-who-look-awkward-together) · [moving it](#moving-it) · [tentacles, tails, ropes](#tentacles-tails-ropes) · [holding, passing, touching](#holding-passing-touching) · [edges of the picture](#edges-of-the-picture) · [finding bad arms by measuring](#finding-bad-arms-by-measuring) · [blind readers](#blind-readers)

## The way of every hand

A client circles hands first, and it is the thing models draw worst. So no hand is drawn from memory, and none is accepted by the one who drew it.

1. **Leave it out** if the story does not need it: it rests, hangs, holds something simple, or lies outside the picture.
2. **Take it from a reference:** the 3D hand or the hand sheet of the kit for the shape, `scripts/natural.py show GESTURE` for how people do it. Set it to the thing it holds, not to the picture.
3. **Draw it into the arm:** out of the wrist, into the cuff, the thumb out of the palm, one outline (`clean-up.md`).
4. **Enlarge it** until the hand is as large as your own. Count, look for the thumb, ask what carries the weight.
5. **Let two strangers of different make attack it,** and a third one try to refute what they say (`critics.md`). In a held drawing a hand is seen for seconds.
6. Failed three times? Back to 1: another staging, a closer picture, a hand that rests.

## The test

At three moments, the first drawing in which a hand shows, the peak, and the last drawing, ask: **whose hand is it?** You must be able to follow collar, shoulder, upper sleeve, elbow, forearm, cuff, hand.

These fail:
- A palm, wrist or straight sleeve that rises from the bottom edge or from behind a table.
- A forearm as short as a flipper, even at rest.
- A new arm drawn on top of a sleeve that was already hanging there. That makes three.
- An arm that starts in the middle of somebody's back or chest.

An elbow outside the picture is fine only when its path is obvious: the upper arm runs down out of the picture and the forearm comes back in, both the right width, both pointing at the same place.

You drew it, so you know whose it is, so you will not see the fault. Ask somebody who does not know.

## Thumbs

Learn one fact and turn it: **the back of a person's RIGHT hand, fingers up, has its thumb on the viewer's left.**

From there:
- Turn the whole picture for any other direction of the fingers.
- Showing the palm instead of the back mirrors it once. The left hand instead of the right mirrors it once. Two mirrors cancel each other.

So, looking along the fingers:

| | Back of the hand | Palm |
|---|---|---|
| **Right hand** | thumb on the left of the finger direction | thumb on the right |
| **Left hand** | thumb on the right | thumb on the left |

Checks that need no thinking:
- Both palms raised to us: thumbs point to the person's own head. Both backs raised: thumbs point away from it.
- Right hand on the owner's own heart, back to us, fingers pointing to the viewer's right: thumb on top.
- Right hand laid on somebody who stands at the viewer's left, back to us: thumb at the bottom.
- Arms hanging, backs to us: thumbs towards the body.
- A cup held by its handle, seen from the side of the fingers: thumb on top.

The arm on the viewer's left of a person who faces us is their RIGHT arm. When they turn their back, it is the left one.

A mirrored drawing of a hand is the other hand. If a hand drawing has to be flipped to fit, it belongs to the other arm, or it needs the other side (palm or back).

**Thumb and hand are one outline.** The line comes up the wrist, over the ball of the thumb, round its tip and down into the web beside the first finger. If the thumb is a shape of its own, a dark line crosses its root, and it looks glued on. In a shared hand library every hand then has that line, and so nobody notices it, except the client.

Use the table, not your memory: an example sheet with one wrong thumb was copied by twelve artists before a stranger noticed.

## Palm or back

- A hand that touches its owner (chest, chin, lapel, tie, the other arm) shows its **back**.
- A hand that rests on a table or on somebody else's shoulder shows its **back**.
- A hand that offers, asks, stops or refuses shows its **palm**.
- A hand that holds a glass or a phone towards its owner shows **fingers and thumb round the thing**, not a flat palm behind it.
- A handshake seen from the side: right hand in right hand, both thumbs on top. The person on the viewer's left shows the **back** of the hand. Of the other one we see the fingers that come round it.

The best test is to name the gesture and to do it yourself, step by step. 

## Arm, shoulder and chest are one body

The commonest fault of one whole hand-in: in ten of 34 strips of drawings the sleeve began at the ribs or at the lapel, as if somebody had pushed an arm into the jacket from the front (`faults.py show arm-out-of-chest`). It happens when the trunk is finished first and the arm is laid on top.

- **One surface, one outline.** It runs from the collar over the shoulder and down the outside of the sleeve, and comes back along the underside into the side of the chest. No line from the shoulder to the armpit, not even as a seam: the cloth goes on there, and a line says that it ends.
- **The armpit is a curve,** where the underside of the sleeve turns into the side of the chest. A corner is the mark of a cut-out.
- **Folds, light and shadow run across** from the chest to the sleeve. If a shadow stops at the shoulder, the eye sees two pieces.
- **The trunk keeps no corner of its own** where an arm is raised. Shoulder, collar and lapel go along with the arm, or the old shoulder stays behind as a bump.
- **The trunk helps.** Nobody pushes, reaches, laughs or takes fright with the arms alone. A pair of moving arms on a still trunk is what makes people say "puppet".

The kit has words for it:

| Word | What it does |
|---|---|
| `lean`, `curve` | Leaning from the hips; a round back. Whoever pushes or reaches needs both, and `tilt` lifts the head again |
| `shrug` | Shoulders up: 15 a deep breath, 26 a fright. A pair of numbers for one shoulder each |
| `rise(ground, t)` | Gets up (`t` from 0 to 1) or sits down (1 to 0), seen from the side, 24 frames or more |
| `feet(ground, first, second)` | Both feet put down where they belong |
| `knee(side)` | The point for a hand that leans on the knee |

Whoever gets up, pushes, laughs or takes fright: see `python look.py out.jpg w=1400 cols=1 bends@0` before you draw. Each pose on it is a function in `shots/sheets.py` that you may copy.
For everything seen at an angle, and for two people together, pose the body in 3D first: `bodies-in-3d.md`.

## Building the limb

One function draws the whole limb. In the kit it is `limbs.arm(...)`. If your engine has none, write it first, before any acting. One repair there once cured 26 shots.

What it has to do:

1. **Grow out of the body.** The line runs from the collar over the shoulder and down the outside of the arm without a break. No ink arc on top of the shoulder, or it looks like a doll's joint.
2. **Take the hanging sleeve off first.** Bodies at rest have two sleeves. To raise an arm, draw the body without that sleeve, then the arm in its place.
3. **Keep lengths.** The upper arm is about one and a half times the height of the face, the forearm up to the wrist a little shorter (.85 of it). The elbow of a hanging arm is at the waist. Foreshorten by a third at most, and make the limb a little wider when it points at us.
4. **Bend as a V.** Two clear directions and a corner with a few folds on the inside. A smooth curve looks like a pipe, and too long an arm hangs like a washing line. Measure the distance from shoulder to hand first.
5. **Ink and colour from the same points.** Otherwise the elbow gets two outlines.
6. **Order of painting.** An arm in front: body, then arm. An arm on the far side: arm, then body. If the shoulder faces away from us, its arm comes before its own body. If the forearm folds back over its own upper sleeve, paint forearm, cuff and hand last, or the hand lies under its sleeve like a patch.
7. **Behind and in front of somebody.** An arm round a shoulder is drawn twice: all of it behind the person, then only the part that comes back over the shoulder. Where a neck or a head hides it, draw the edge of the thing in front.
8. **The hand knows where the arm comes from.** The wrist leaves the hand in the direction of the forearm. If the hand always leaves the cuff the same way, a triangle of bare skin shows.
9. **Contact.** A resting elbow or hand has a small hard shadow, and the flesh or cloth flattens a little.
10. **Write down every arm** that is drawn: owner, side, shoulder, elbow, wrist, in the picture or not. That list makes arms measurable, see below.

**Hands.** Seven are enough for a film: open, flat, point, fist, pinch, hold, relaxed, each as palm and back where both make sense. Fingers have three different lengths and stay together in twos. A fist is a thumb across the fingers, not beside them. Look at each one at a third of the picture's height before you use it. A hand that is larger than a coin on the screen and holds something is posed on a 3D hand first (`bodies-in-3d.md`).
From the back a fist is one block with a row of knuckles, and the fingers bend away from us. Four round stubs with gaps between them are a paw.
The relaxed one is the default: fingers a little bent and close together. Spread fingers mean fright or joy, so keep them for that. A hand is as long as the face from the chin to the hairline, not longer. The programs give it to every body by themselves, measured on that body. Only a class of your own made from `Outfit` in `scripts/stage/wardrobe.py` must say `calm = True` to get it.

## Which way an elbow bends

Our checks all asked *is there an arm?* None asked *can an arm do that?* The client saw at a glance what every reader had passed, and called it the inverted elbow.

What an arm can do, seen from the front:

- **Hanging:** the elbow is beside the waist and points back and out.
- **Hand in front of the belly or the chest, or on a table:** the elbow stays on its owner's own side, outside the line from shoulder to hand, and hangs low. It never lies in front of the belly with the forearm coming back out.
- **Hand at the face:** the elbow hangs below the hand or out to the side, never beside the ear.
- **Upper arm level with the shoulder:** the forearm goes up, forwards or across. If it hangs straight down, you have drawn a scarecrow.
- **Reaching across the own body:** the upper arm gets about as far as the breastbone, and the shoulder comes along.
- **Wrist:** 70 degrees between forearm and hand at most, in every drawing of the gesture and not only at the peak.

`assets/kit/elbows.py` judges this from three points and the side of the body: is there a position in space, for a body that stands about like this one, that looks like this drawing? It says natural, strange or impossible, and why.

- A film drawn with the kit: `python elbows.py read all sheet=out.jpg`. The worst arms come first, and the sheet shows them with the arm drawn over the picture. `gate.py` asks the same question for every shot it tests.
- Any other engine: write shoulder, elbow and wrist of every arm into a table, then `python elbows.py table joints.csv`. Without further words, `python elbows.py` explains the table.

On a film of 21 minutes it called 2 of 36,215 arm positions impossible and 21 strange. It knows nothing about beauty, thumbs or meaning, and "strange" is a place to look at, not a verdict.

## The scooping hand

One hand before the belly, palm up or half up, elbow at the waist: what a program draws when somebody "explains". Seven drawings by different helpers had it, and no reader named it. `chart.py` and `natural.py POSE.json` do: forearm within 25 degrees of level, hand within .8 head of the middle of the belly, longer than 6 pictures. **The hand goes OUT from the shoulder, or it stays down** (`natural.py show talk-with-one-hand`).

## The neck

One column from under the jaw and behind the ear into the collar, one form with head and shoulders (`scripts/stage/necks.py`). The shadow of the chin is one flat piece, the collar fits all round. The head sits ON the shoulders.

- **Length,** standing: at most .18 of a head of skin between chin and closed collar, often none; above a round or open neckline up to .45.
- **Width** at the narrowest place: .45 to .58 of the height of the head for a man, .36 to .50 for others. In profile a fifth narrower, leaning forward by about 15 degrees.
- `swarm.py judge` measures it, because readers do not see it (`joint-swarm.md`).

## Two people who look awkward together

Two men at one keyboard were redrawn several times and stayed wrong, because each of them was drawn for himself.

1. Decide whose hand does what. Four hands, four jobs.
2. Pose both in one 3D scene, with the camera of the shot, and draw over the points: `bodies-in-3d.md`.
3. Let them share the room: they overlap, one leans in and one holds against it, one light falls on both.

## Moving it

- **The cuff comes first.** Look at the first and the last three drawings of every gesture. We had a held pose that was right, and on the way in the fingers pushed up over the lower edge for four drawings before there was a sleeve. Let the gesture already be going on at the cut, or raise the hand close in front of the chest, or stand a tenth further back.
- After every repair look at the whole gesture again. The fingers above came from repairing the wrist.

- Turn angles at shoulder and elbow. If you slide the wrist along a line, the arm grows and shrinks.
- The elbow leads, the hand follows, and the fingers arrive last.
- **The shoulder takes part.** Arm up: the shoulder rises and the folds pull from the armpit. Far reach: the shoulder comes forward and the chest turns with it. An arm that turns alone on a still body is a paper arm on a pin.
- Going down, bring the hand back towards its owner before it sinks. Otherwise it passes over a neighbour's chest or lap, and people read that as touching.
- An elbow must not jump from one side of the line to the other between two drawings. If it has to change sides, pass through a nearly straight arm.
- The first drawing of a raised arm and the last of a lowered one match the sleeve at rest. If they do not, the arm appears or vanishes.
- Shoulders do not bounce on every word, and both arms do not make the same gesture.

## Tentacles, tails, ropes

They have no elbow, so two things go wrong. If you slide their points from one pose to the next, the limb lies folded flat half-way and gets shorter. If you turn all bends at once, it swings out like a whip.

- Go from pose to pose by the **direction of each short piece**, not by its place. The length then stays the same by itself.
- Let the turn run **from the root to the tip:** the root starts, the tip arrives last. That alone makes it look alive.
- If the way is still too wide, give it a compact pose of your own in the middle (curled at the cheek between lap and eye), and go there first.

`unroll(t, a, b)` in the kit's `timing.py` does the first two for any two lists of points. `assets/kit/tails.png` shows the same limb three ways: turned from the root, turned all at once, and slid.

## Holding, passing, touching

- **A telephone receiver:** four fingers round the outer side of the handle, knuckles to us, thumb along the inner side; earpiece ON the ear, mouthpiece before the chin, the elbow hangs under it. Laid down, the wrist turns, and the fingers open only when it lies. `receiver` in the kit; in 3D `natural.py show telephone-at-the-ear`.
- Something held is between the fingers and the thumb in every drawing. Draw: back fingers, thing, front fingers or thumb.
- It was there before it is picked up, and it is gone from there afterwards. In the hand it is exactly as large as on the table: put both drawings on top of each other. Count glasses in the picture on both sides of the cut.
- When something changes hands, there is at least one drawing in which both hold it, and none in which nobody does.
- A thing that is hidden in a fist or behind a hand still has a place. Decide where it is.
- A hand on somebody else's shoulder lies on top of the cloth, fingers bent over the edge, and the shoulder gives way a little.
- The hand takes the form of what it touches, and it does what a hand would do: a pat bends the wrist and lifts off, a finger that presses gives a little and the others curl into the palm, fingers land one after the other.
- A finger is short on paper because it points down, never because it has shrunk. The next drawing differs because a joint has turned, never because the hand was moved as one piece. When a finger presses, its tip stays on the key and the wrist follows.
- From one drawing to the next a hand goes less far than it is long. Before it shows its other side, we see it from its edge (`faults.py show hand-swapped`).
- Whoever is touched notices it: the cloth first, then the shoulder, then a look.
- Decide once which hand wears the ring, which wrist the watch, which nails are painted, and store it with the character.
- A phone, a cup or a pen stays in the same hand across the cut, also in the close-up.

## Edges of the picture

- Draw the arm as if the picture were a metre wider. Crop last.
- A hand that enters from the side is somebody's only if we know that person stands there. Show them first, or let the sleeve be unmistakable (colour, cuff) and the shoulder follow in the same second.
- In a close-up of hands at work, both sleeves run to the edge at the angle of arms that belong to one person: elbows out, forearms coming together. Two parallel sleeves look like two people.
- One hand alone in a close-up needs a shot before it that shows who is about to do this.

## Finding bad arms by measuring

If every arm goes through one function, a short program can read them all. Go through the film at every fourth frame, draw small, collect the list of arms, and print each one where:

- the hand is in the picture and the elbow is not,
- the forearm is shorter than half its normal length,
- an arm is there on one drawing and not on the drawings before and after,
- a body is drawn with its hanging sleeve and an arm on the same side.

Look at each one. On a 21-minute film it named 22 of 3,401 arms. Four shots were worth redoing, though readers had passed some. The kit's gate does this for its own shots.

A pass here says nothing about beauty, thumbs or meaning.

The programs of this skill look for an arm from nowhere too, each for another cause:

| Program | Asks |
|---|---|
| `chart.py`, "comes from nowhere" (`lone`) | One sees the hand, but does the body hide its forearm? Every pose of the stage, before anything is printed. People whom your own code draws have no such number |
| `chart.py`, "falls apart" (`apart`), and `toon/one_piece.py` for people whom your own code draws | Is a hand or a foot painted beside the body, with nothing between? |
| `night/night.py check`, `arms` | Somebody holds a wide thing before the chest: does the whole arm lie over it, as if it grew out of its middle? |
| `swarm.py film` | All the rest, by eye and for everybody: where an arm comes into the picture, where it goes out, what happens at a sheet that covers the shoulder |

## Blind readers

Use `assets/templates/hand-reader.md`. What makes it work:

- The reader comes fresh: no film, no code, no list of changes, only pictures with plain frame numbers.
- They write down only what they have seen large.
- They grade: 3 = noticed at once, 2 = on a careful look, 1 = small. Repair the threes and twos.
- Use a fresh reader for each round. One who has read the first round looks for the old faults.
- After a repair, look for the same fault in the neighbouring shots. The same habit made them.
