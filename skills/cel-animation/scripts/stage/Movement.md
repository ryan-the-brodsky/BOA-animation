# Movement: from a few poses to every drawing

A person with `moves` instead of one pose. Each entry is a picture number and a complete pose in the words of Stage.md; what all poses have in common stands outside.

    scene = dict(people=[{'who': 'man', 'face': 0, 'moves': {
        1:  {'pose': 'sit', 'on': .45, 'look': (0, -4, 1.3)},
        25: {'pose': 'stand', 'left foot': dict(to=(.13, -.24)), 'right foot': dict(to=(-.13, -.24))}}}],
        on=2, fps=24, camera=..., light=..., things=[...])          # on=2: a drawing for every second picture

    python stage.py SCENE.py --quick

Out: `NAME-sheet.jpg` (all drawings, the paths of head, hips and hands with a dot for each drawing, warnings), `NAME-drawings/0001.png` (lines and shadow, 1600 x 900), `NAME.json` (`drawings / 1 / ...`, the numbers of Stage.md for each drawing), `NAME.mp4`. About 0.3 seconds for each drawing; `--quick`: every second drawing at half size, first look at that. For a program that draws from it: `--numbers`, only one small `NAME.json` for the whole movement (joints, outlines of the parts, who is in front, warnings; no picture, no shadows), 60 drawings of two people in 4 to 6 seconds.

**What it does by itself.** Joints turn, so head and hands go in arcs. The hips go first, then chest, shoulder, elbow and wrist; head and hands arrive last, exactly at the picture of the pose. A foot stays where it is until a pose puts it somewhere else, then it steps: heel first off the floor, and the weight goes over the other foot. A hand that is on the same place in two poses stays there; it lifts off before it goes on, and the heel of the hand comes off before the fingers. No knee is ever stretched further than the leg is long.

| in a pose | |
|---|---|
| `stays='left foot'` | the foot stands where it stood in the pose before, also into a walk |
| `hold=8` | stands still for 8 pictures; `stop=True` slows down to zero without waiting (first and last pose always do) |
| `first='head'` or `'chest'` | who begins the movement towards this pose: the head when somebody looks round, the chest when somebody is pushed |
| `late={'left': 2, 'right': -2}` | this hand arrives 2 pictures later, that one 2 earlier than the pose: two arms never do the same at the same time |
| `overlap=4` | by how many pictures the hands come after the hips (else a third of the time, at most 6) |
| `'pose': 'walk', 'phase': 2.5` after a walk with a smaller `phase` | walks on for that many rounds of two steps, `at` comes by itself |

A thing: `moves={1: dict(at=(0, 0, 0)), 13: dict(at=(0, .2, 0))}`, or `with=('man', 'right hand', 20, 60)`: it goes with the hand from picture 20 to 60 (write `**{'with': (...)}`).

## Getting up and sitting down: measures without the program

Man of 1.80 m, seat 45 cm, table 75 cm, 2 seconds. One head = 25 cm. `examples/stand_up.py`, five to six poses each.

1. **First the feet go back**: ankles 15 cm (the length of a face) behind the knees. With the feet under or before the knees nobody gets up.
2. **Then the head goes forward and down, the hips are still on the seat.** They leave it when the ear is just past the tip of the shoe, the shoulder still a hand's breadth behind the knee, and the trunk leans 30 to 37 degrees. That is a little before half of the time.
3. **The head is lowest just after that (2 to 3 pictures), the trunk then leans most: 40 degrees at a table, 45 with the hands on the knees.** With the hands on the knees it has sunk 24 cm and come forward 68 cm; with the hands on a table it sinks 16 cm and comes forward 56 cm. In heights of the own head:

| head | sinks, free | sinks, at a table | forward, free | forward, at a table | chin above the table, lowest |
|---|---|---|---|---|---|
| as in life | 0.95 | 0.65 | 2.7 | 2.2 | 0.9 |
| 1.3 times | 0.75 | 0.5 | 2.1 | 1.7 | 0.6 |
| 1.5 times | 0.65 | 0.45 | 1.8 | 1.5 | 0.45 |

4. **Up:** the head rises in a bow, first almost straight up, then 30 to 35 cm back. Hips and knees stretch together, the trunk comes upright last.
5. **Hands on the table** push until the hips are four fifths of the way up (trunk still 20 degrees forward, knees bent 50). The heel of the hand comes off at three fifths, the fingers last. **Hands on the knees** leave them earlier, two fifths of the way up, and swing to the sides.
6. The chair goes back first (about 20 cm) with the person on it, and again a little when the legs stretch.
7. **Sitting down** is not the same film backwards: the hips go back, the head goes 34 cm forward, and the seat is met with the trunk leaning 35 degrees. Only then the trunk comes up, and that takes a third of the time.
8. **Seen from the front** nothing goes forward, so show it by size and overlap. Behind a table the head grows by 10 percent (camera 5 m away) to 18 percent (2.5 m), largest three fifths through, and is small again when he stands.
9. It sinks by 0.6 of its height. The chin, at rest half a head above the line of the shoulders, comes down to that line for about four drawings: the shoulders hide the throat and the chest, and the breastbone sinks to the edge of the table.
10. The belt comes above the edge late, at three fifths of the time, when the head is nearly back at its old height. Before that no hips and no belt; at the end the edge is a head and a half below the belt.

Faults to look for: the body rises like a lift, the head goes straight up from the chair, the feet stand before the knees, both hands leave in the first drawing, the trunk is upright while the knees are still bent.
