# The stage: real bodies in the room of the shot

Describe who stands where and what they do; get anatomy, foreshortening, overlap and the edge of the shadow in the pixels of the picture. The pictures are for looking and measuring, never for the film.

    python stage.py SCENE.py [--out FOLDER] [--quick] [--plain] [--people FILE]        python stage.py names

Needs numpy and opencv. The pictures are made by `fast.c`, compiled at the first start; without a C compiler Blender (5.x, found by itself or through the variable `BLENDER`) makes them, and without that numpy, slowly. `STAGE_BLENDER=1` asks Blender in any case; `python test_fast.py` compares the two.
Out: `NAME-sheet.jpg` (camera in two tones, outline with skeleton, front, side, above, warnings), `NAME-view.png` (1600 x 900), `NAME.json`. About 1 second, the first time with a new person 5 (finished bodies are kept among the temporary files). `--quick`: half as fine. `--numbers`: only the JSON, no picture, no shadows. Several poses in one file cost less than several calls. If too many run at a time, one prints `waiting for the stage` and goes on by itself; a program of your own takes its turn with `import turn; turn.take()`.
Read the red warnings first: words it does not know, with the nearest one (`vocabulary.py` has them all); too short an arm, bodies inside things, weight outside the feet; and what looks wrong only in this picture: a limb seen at less than 75 percent of its length (`short='yes'` or `short='left forearm'` in the pose if it is meant so), an elbow that bends inward, a forearm hidden behind its hand.
**Room.** Metres. x to the right of the picture, y away from the camera, z up. `at=(x, y)` is the floor under the hips. `face=0` looks to the camera side, 90 to the right of the picture, -90 to the left, 180 away; or a point `(x, y)`.
**left / right** are always the person's own. **Angles**: positive is forward, to the person's own left, outward.
The figure is a mannequin in a close suit; `body=dict(feet='bare')` shows the toes. **who**: only WHO stands there can be chosen, never how long his limbs are. The finished bodies: man, tall slim man, slim man, strong man, heavy man, black man, old man, old heavy man, woman, tall slim woman, strong woman, heavy woman, old woman, boy of 14, girl of 14, boy, girl (10), boy of 6, girl of 6; or a person of the film from its one cast file, `people.py` (`--people FILE`, else in a folder above the scene or in its `scripts`; or `bible/characters/baker/body.json` with the same words above the scene or in its `production`; else beside the stage folder):
`PEOPLE = {'baker': dict(sex='m', age=48, height=1.78, kg=95, weight=.6)}`; also `muscle` (0 to 1), `build` (-1.5 slight to 1.5 broad: shoulders and arms), `origin`, `film_head`, `drawn_from` (the proportions of somebody of that height, enlarged as a whole, `scripts/toon/Toon.md`). Every length follows from sex, age and height. `python types_sheet.py OUT.jpg [--people FILE]` draws them all with the table of measures. `name` tells two of a kind apart.
**A film with large heads**: `film_head=1.44` in the cast file. The body stays true, its head too; the head of the film is an orange line over it that grows round the top of the neck (its chin sits 4 cm lower), and stands in the JSON as `film_head` (outline; `foot` and `top`: the axis of the drawn head from the height of the chin to the crown; `height` in picture points). Whoever has one also has hands 1.12 times as large (`film_hand`), in the body itself, because hands must touch things. The orange line is for somebody who draws by hand: when `chart.py` draws the person in ink, the larger head is part of the body.
**A joint that cannot do it** is not drawn (`BEYOND` in `stage.py`: 'warned' only says it): the message says which joint, how many degrees too far, and the nearest pose that works, ready to copy; `--nearest` draws that one. An arm or leg never stretches: the message says how many centimetres are missing; let the person lean, step or sit nearer. The table is in `limits.py`. A heel leaves the floor by itself when the ankle is at its end.
**pose**: stand, contrapposto (`side` = the leg that carries), walk (`phase` 0 to 1: 0 left heel lands, .5 right heel lands), sit (`on` = height of the seat), kneel (`side` = knee on the floor), crouch, all fours, lie on the back, lie on the side (`side`), lean back, lean side (`side` = hip at the edge). Then change what you like:

| key | words |
|---|---|
| `spine` | `bend`, `lean`, `twist` |
| `head` | `turn`, `nod`, `tilt`; `look` (here or directly with the person) = point, `'camera'`, own place or `(person, place)` |
| `hips` | `tilt`, `lean`, `turn`, `drop` (metres lower), `shift=(left, forward)` |
| `left hand`, `right hand` | `to` = where; `elbow` = direction or point (never `back` while one sees the hand: the forearm would go through the body, or vanish behind it and leave a hand from nowhere; `chart.py` names both); `shape` = relaxed, flat, spread, fist, point, `point thumb along` (its upper edge), pinch, cup, claw, `on the chin` (a loose fist, first finger and thumb free), `thumb up`, `spread, first finger bent` (or middle, ring, little finger, or `spread, thumb bent`), or your own: `import pose; pose.SHAPES['name'] = dict(f=, fan=, t=)`; or `hold` = how thick the thing is where the hand is, in metres (or `bottle`, `flashlight`, `glass`, `hammer`, `knife`, `pan`, `phone`, `toothbrush`, `wine glass`) and `along` = where its upper end points (left out: up). With `pinch`, `along` = the way the thing goes on from the fingertips (the brim of a hat: `back`): the palm looks there, a finger lies on it, the thumb under it. The hand closes as 28 measured people did (`holds.py`), thumb above if the arm can; `palm`, `fingers` = directions; `at` = palm, grip, tip, pinch, knuckles, wrist (which part of the hand is meant) |
| `left arm`, `right arm` | without a goal: `front`, `out`, `bend`, `turn` (forearm outward), `palm` (0 thumb forward, 90 palm back), `wrist`; or `on` = place where the elbow rests (the trunk bends as far as that needs) and `toward` for the forearm; both on a table: elbow, forearm and hand lie down on it |
| `left foot`, `right foot` | `to` = floor under the ankle, `toe` (outward), `heel` (lifted, degrees), `knee` = direction or point |
| `left leg`, `right leg` | without a goal: `front`, `out`, `bend`, `turn`, `foot` |
| `shrug`, `soft` | shoulders up; bend of the standing knee |

**A place** is `(x, y, z)` in the room, `('own', left, forward, up)` in metres from the person's feet (true metres for everybody, short or tall), a place on the own body `'left hip'`, or on another `('father', 'right shoulder')`; `stage.py names` lists them. On skin the hand lies down by itself, fingers too. `off=(left, forward, up)` moves it; `off=('own size', left, forward, up)` in metres of a person of 1.80 m, so that it fits short and tall.
**A direction** is up, down, forward, back, left, right, in, out, two of them, camera, or `(x, y, z)`. Words count from the person's own body, three numbers from the room. Leave palm, fingers and elbow out and the stage looks for the most natural arm.
**things**: `box=(wide, deep, high)`, `cylinder=(diameter, length)` with `along`, `plane=(wide, high)`; `at` = middle of the underside, `turn`, `name`.
**camera**: `at`, `to`, and `lens` (mm) or `view` (degrees); `roll`. **light**: `sun='left front'` with `height`, or `sun=(x, y, z)` the way it shines, or `lamp=(x, y, z)`.

**JSON** (picture pixels): `people / NAME /` `joints` [x, y, metres from the camera], `joints hidden`, `head` (crown, hairline, brow, eyes, nose, mouth, ears, chin ...), `head hidden`, `head turned from the camera`, `sizes` (head height, hand length), `outline`, `shadow`, `parts / PART / outline, shadow, shadow_edge`, `angles`; `things`; `floor / cast_shadow`; `in_front` [front, behind, length of the common edge]; `warnings`.

**For whoever puts another hand on the wrist**: `people / NAME / hands in the room / left hand` holds, in metres of the room, `wrist` (place), `forearm` (direction elbow to wrist), `palm` (direction out of the palm), `fingers` (direction from the wrist to the knuckles),
`thumb_side`, `length` (wrist to the tip of the middle finger), `shape`, and when it holds something `hold` and `middle_of_the_thing`. All directions have length 1. `joints in the room` gives every joint in metres.
`camera` (JSON): `at`, `right`, `up`, `fwd` (three directions at right angles), `f`, `W`, `H`. A point P is at x = W/2 + f * (P-at).right / (P-at).fwd, y = H/2 - f * (P-at).up / (P-at).fwd. In Blender: sensor 36 mm wide, lens = 36 * f / W, columns of the matrix right, up, minus fwd.
`light`: `sun` is the direction in which it shines, `lamp` is its place. Shadow is where the light hits at less than 0.12 (cosine) or something stands in between. In Python: `sc = stage.Scene(scene, stage.known()); sc.build(); sc.people['NAME']; cam = sc.look()`,
then `stage.shoot([cam], sc.light, (V, N, T, owner, casters), blend.find())` gives owner, distance and light of any triangles you add.
Two examples to copy, more in `examples/`:

    scene = dict(people=[{'who': 'man', 'pose': 'contrapposto', 'side': 'left', 'face': 20, 'look': 'camera', 'left hand': dict(to='left hip', elbow='out')}],
                 camera=dict(at=(0, -5, 1.3), to=(0, 0, .95), lens=50), light=dict(sun='left front', height=45))

    scene = dict(people=[{'who': 'man', 'pose': 'lean side', 'side': 'left', 'left hand': dict(to=(.42, .02, .98), shape='flat', palm='down', elbow='back out'), 'right hand': dict(to=(-.60, -.20, 1.2), hold=.07, along='up')}],
                 things=[dict(name='counter', box=(1.2, .6, .98), at=(.8, .1))], camera=dict(at=(0, -4.2, 1.4), to=(.1, 0, .95), lens=50), light=dict(lamp=(-1.5, -2, 2.6)))

The body is MakeHuman's, public domain (LICENSE-body-CC0.md), brought to the printed measures of real people (de Leva 1996; ANSUR II 2015; sources in `bodies.py`). `python test_body.py` proves it after every change: bones, sockets, flesh at the joints, left like right.
**Measure the tool before you trust it.** The free body looked right and everybody drew from it. Then its lengths were compared with a table: upper arms 10 percent too short, a woman's forearms 12 and feet 11, the neck too short, the head pushed forward, the "slim" form fatter than the normal one.

**People at a table, measures for drawing without the program** (seat 45 and table 75 cm; the same for a bar stool of 75 and a counter of 105 cm; `examples/seated_at_table.py`):
1. The edge on their side crosses a seated body at the elbow and 10 to 16 cm below the breastbone. The shoulders are 26 cm above the table (a woman's 23), that is a third of the table's height, whatever the size of the head. The belly button and the thighs are always below the edge.
2. Chin above that edge, in heights of the own head: sits upright 1.75, sits with the forearms on the table 1.6, half up with a hand on the table 2.8, stands 3.5 (a woman 3.3).
   With a head 1.3 times as large as in life: 1.25, 1.1, 2.05, 2.5. With one 1.5 times as large: 1.0, .9, 1.7, 2.1.
3. Who stands upright has the edge of a 75 cm table at the fingertips of the hanging hand, below the crotch, and that of a 105 cm counter at the belly button or a little above. Chin on the edge means: a child on a chair for grown-ups, or a mistake.

**Movement** (several poses with picture numbers become all drawings; measures for getting up and sitting down): `Movement.md`.
**Posing by hand in Blender:** `Body.blend` holds the same bodies as rigs with fixed lengths and stops at the joints; `Blend.md` says how. **Weak:** fingers (use the separate hand).
