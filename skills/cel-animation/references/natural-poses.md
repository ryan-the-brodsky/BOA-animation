# How people really stand, reach and sit

Read before you pose a gesture. Every joint can be allowed and the person still stands like nobody stands: a client said so about six pointing men whose arms were all possible. The answer is not in the joints. It is what the REST of the body does while one arm works.

Contents: [one gesture at a time](#one-gesture-at-a-time) · [what holds for all of them](#what-holds-for-all-of-them) · [order and time](#order-and-time) · [the check](#the-check) · [what this does not know](#what-this-does-not-know) · [source](#source)

## One gesture at a time

    python scripts/natural.py list                           the gestures in the book
    python scripts/natural.py find "she takes the cup"       which one is that?
    python scripts/natural.py show point-at-somebody         that one: order, time, numbers, what goes wrong, and its picture

Open the picture it names: natural above, unnatural below. Do not open the folder of cards. The numbers come from recordings of real people. Sentences without a number are craft.

Do you pose in 3D (`bodies-in-3d.md`)? `assets/natural/poses.py` has every gesture as a function that takes a target and a side and gives back a person for the scene. In a scene file:

    import sys; sys.path.insert(0, 'SKILL/assets/natural')
    from poses import point_at, lean_on, point_down, reach_for, drink, eat, shake_hands, talk, sit_at
    scene = dict(people=[point_at((1.7, -.4, 1.5), side='left', at=(0, 0), who='man')], camera=...)

## What holds for all of them

1. **The whole person makes the gesture.** Whoever points turns with the feet, not with the chest. Whoever reaches takes the trunk along. If you can cut the arm off and the rest looks like somebody who waits for a bus, start again.
2. **The elbow hangs low and points back.** Below the line from shoulder to hand, a little away from the ribs. It never points inward, it does not stand out like a wing, and it is almost never as high as the shoulder. While drinking it is highest. Leave "elbow" out of the pose and it finds its place; between two poses the stage keeps it where people have it. The gate `body` holds every drawing against 55,000 recorded moments with the hand in the same place (`scripts/stage/carried.py`). Does the body then hide the forearm? Let the hand on our side do it, or turn the person.
3. **No arm is straight.** Pointing 53 degrees of bend, reaching for a glass 70, shaking hands 48. A locked arm is for things far away and for pushing.
4. **A hand on its way swings low and out in front**, to the chest and far out: half way up it is half an arm length ahead of the shoulder. Pulled up along the body it looks like a puppet's, and the elbow shoots back like a wing. The stage leads it as people do (`scripts/stage/handways.py`: 1,573 ways of 36 of them). Over a table, and for somebody who sits, it comes up near the body first: a table of the floor plan or of the chart (`"things"`) is known.
5. **The wrist follows the elbow.** Between 10 and 30 degrees. If the hand must be folded to reach its aim, the elbow is in the wrong place.
6. **The trunk pays for the arm.** A raised arm: 4 degrees away from it. A loaded hand: the shoulder comes over it.
7. **The head goes only part of the way.** Down to a thing on the table 16 degrees, not 40: the eyes do the rest.
8. **One arm works, the other rests**: it hangs 13 degrees away from the ribs, a little bent, and never at the same height. Two arms that do the same are a statue.
9. **Left and right are never alike:** weight on one leg, one foot in front, one hand further in.
10. **One finger alone goes up with the palm or the edge of the hand towards us.** From the back it reads as the middle finger, above all on a cartoon hand with three fingers and a thumb. No check sees it.
11. **A hand at the chin needs a face.** Somebody drawn without one seems to hold their own throat. Let that hand rest on the hip or on the table.

## Order and time

Middle values, in seconds. In brackets the middle half of the recorded gestures. On twos at 24 pictures a second, half a second is six drawings.

| Gesture | Who begins | Arm on its way | Held | Back |
|---|---|---|---|---|
| Point at somebody | chest and head, 0.1 before the arm | 0.9 (0.6 to 1.6) | 0.3 (0.2 to 0.4) | 1.2, in two steps |
| Point at a thing on the table | head, 0.2 before | 1.1 (0.7 to 1.5) | 0.2, to explain 1.4 | 0.9 |
| Reach for a glass | head, 0.4 before | 0.6 (0.3 to 0.6) | 0.4 on the glass | with the glass |
| Drink | hand, the head goes back with the glass | 1.4 (0.7 to 1.5) | 0.6 | 0.8 |
| Eat with a fork | head, 0.1 before | 0.6 (0.4 to 0.9) | 0.35 | 0.5 |
| Talk with one hand | nobody: all together | 0.6 small, 2 large | 0.3 (0.2 to 0.6) | 1.5, only halfway |
| Shake hands | arms, while both still walk | 0.5 | 1.1, three or four shakes | quickly |
| Lean on a table | head, 0.25 before | 1.0 | as long as the thought | hands push first |

**Two things surprise everybody.** People hold a gesture for only a third of a second, and it goes away more slowly than it came. A drawn hand that comes fast, stops for two seconds and jumps back is the mark of a puppet. In a film you may hold longer, so that it can be read: then something in the person must go on living.

## The check

    python scripts/natural.py POSE.json --picture OUT.jpg                    the pose, beside the nearest moment of a real person
    python scripts/natural.py POSE.json --as point-at-somebody --target 1.7,-.4,1.5

It compares trunk, head and both arms with 55,000 recorded moments. The number says how many of 100 moments of real people are less strange. From 90 it speaks, from 98 it says "nobody". It names the part that is wrong. `--as` asks a second question: people do hold their arms like that, but do they POINT like that? Always give it when you know the gesture.

`POSE.json` comes from the 3D stage. From any other engine: `{"joints": {"left shoulder": [x, y, z], ...}}` with shoulders, elbows, wrists and hips, in metres, z up. Needs numpy, for the picture also opencv.

- **One pose is refused although people do stand like that:** the hand that scoops before the belly, palm up, elbow at the waist (`arms-and-hands.md`, "The scooping hand").
- **It is a hint.** Ten of 100 real moments are named too. A pose that a client likes and the check does not is right.
- **Silence is no proof.** Open the picture large and ask one question: would a person do it like this?
- Tested on poses a client had judged: 97 to 100 for twelve that were refused, 66 to 79 for four that were accepted. Six more refused ones, with a hand folded back at the chest: it named only two of them, because people do stand like that. With `--as` it refused all six, but also the one accepted pointing pose, because that one points across the own chest.

## What this does not know

- Fingers and eyes were not recorded.
- The people were young, healthy and in tight suits with nothing in their hands. Many ate and drank without a plate or a glass. Age, weight, skirts, pain and fear are yours.
- Only two people lean on something, and both with two hands. Leaning on one hand comes from the eye, not from recordings.
- A seated man at a table, a child, a very fat or very tall person: the directions hold, the centimetres do not. They are for 1.75 metres.

## Source

The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217. Converted to BVH by Bruce Hahne.

Its pages say: "The motion capture data may be copied, modified, or redistributed without permission." And: "You may include this data in commercially-sold products, but you may not resell this data directly, even in converted form." So the table `real.npz` may travel with this skill, with this credit, but nobody may sell the table.
