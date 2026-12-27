# Fluid: when a body may move more than usual

This style rests. A body moves for about a third of the time, on threes, and then it stands. A dance, a run, a leap or a fall may be the treat between two calm pictures: there it gets a new drawing on every **second** picture. More than that is another tradition.

Measured on 47 shots of 12 Japanese clips (dance, run, duel, fall; 155 seconds) and 18 shots of 5 western films.

**In one sentence:** a new drawing on every second picture without a stop, wide steps, at the quickest place four to twelve pictures with a drawing on each, and the camera goes along. Speed comes from the distance between two drawings, not from their number.

## How to ask for it

```python
@cut('510', 3.2, [], 'The turn. The whole room goes round them.', fluid='the only turn of this dance that one sees')
```

or in `meant.json`: `{"fluid 510": "the only turn of this dance that one sees"}`. Then the body may move for the whole time, and `movement` asks something else instead:

- It is 24 to 120 pictures long. Longer ones become two shots: first near and calm, then the room and the turns.
- The shot before it and the shot after it are not fluid. Calm: a face, a hand, those who watch.
- `fluid.py` says FLUID, and neither LIMITED nor WESTERN nor HOPS.

A dance that stands as `"walks 511": "a waltz"` in `meant.json` may be as calm as it likes, but it may not be WESTERN, and it may not hop.

## The recipe

| | Japanese, the middle (most lie between) | Western |
|---|---|---|
| New drawings of the body a second | 12.9 (9.6 to 17) | 18 |
| Time on twos / on ones | 78 % / 12 % | 39 % / 58 % |
| Longest row of ones | 3 pictures; dances at most 12, a run 24 | 23 to 195 in ten of 18 shots |
| Step on twos, in hundredths of the height of the figure | 3.5 | 1.5 |
| Widest step | one single gap, two to four times the middle one; its neighbours are half as wide | |
| Where it is slow | a drawing stands 2 or 3 pictures, the last steps are 1 hundredth | ones go on |
| One full turn | 11 to 14 pictures, 6 to 10 drawings | about 40 drawings |
| Camera | moves on every picture in 32 of 47 shots | in 6 of 18 |

- **Ones do not make it quick.** They make the widest place smooth: an arm that flies, the second half of a turn. Three to six drawings, then twos again.
- **A couple is one drawing.** Both change on the same picture. Two sheets that change by turns make the steps hop: wide, tiny, wide.
- **No drawing that is nearly a copy of the last one.** Take it out, twos are left.
- **Smear:** a hand or a forearm, nothing else, as long as the limb itself, without an outline, one or two pictures each. Trunk and face stay clean.
- **Cloth and hair** lie on the same drawings as the body, one drawing late in their shape. When the body stands they go on for 18 to 30 pictures, each step smaller.

## Three rows, 24 pictures a second

How long each drawing stands, and in brackets the step into it in hundredths of the height of the figure.

| | Drawings |
|---|---|
| **A turn**, 56 pictures | the pose before 6; against the turn 2 2 2 (1 2 3); head, shoulders, hips to the side 2 2 2 (5 8 10); back and other side 1 eight times (4 each); arrives 2 2 2 (5 3 1); cloth goes on 2 2 2, 3 3 3 3; stands 6 |
| **A leap with its landing**, 60 pictures | down into the knees 2 2 2 2 (3 4 5 4); squat 4; off 2 2 2 (7 8 6); the highest pose, almost still, 2 3 3 (3 2 1); down 2 2 2 1 2 (10 9 5 6 15); deepest place 1 1 1 2 (2 1 1 2); comes up 2 eight times (3 to 4); stands 4 and longer |
| **A run from the side**, two steps in 16 pictures | 2 eight times (3 to 4 each, all alike: a run is even); lowest place on the second drawing, both feet in the air on the fourth. Three or four times round, then cut |

## Signs that it has become western

1. Ones for longer than a second, or in the slow places, too. The surest sign: 10 of 18 western shots, 1 of 47 Japanese ones.
2. Steps so small that a quarter of a turn needs ten drawings.
3. A held pose that swims: new drawings all the time, and the body goes nowhere. Let it stand.
4. The camera stands and the bodies do everything.
5. The body becomes longer and shorter like rubber. No program here sees that, only your eye.

## Look at your own shot

```
cel fluid 510                    the row, the steps, and one word with its reason
cel fluid strip 510 out/510.jpg  all its drawings in a row
```

WESTERN is to be believed: no false alarm in 33 Japanese shots that the program had not seen. FLUID is no proof: of 25 western shots it had not seen it knew only 5, the others are drawn on twos. So ask with your eyes: where are the ones? (One place.) Where is the widest gap? (One, and not at the end.) Are the last three steps each smaller? Does the body stand while the cloth still goes?

It needs a Mac: its Vision says where the figures are. Elsewhere it says NOT MEASURED, and the gate makes a hint of it: somebody has to look.
