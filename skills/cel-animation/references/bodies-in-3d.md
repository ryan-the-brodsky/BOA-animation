# Pose the body in 3D, then draw it

Read before anybody leans, reaches, sits down, gets up, carries or touches.

Contents: [why](#why) · [when](#when) · [the tools](#the-tools) · [from pose to drawing](#from-pose-to-drawing) · [the body is fixed](#the-body-is-fixed) · [a cartoon head](#a-cartoon-head) · [what goes wrong](#what-goes-wrong)

## Why

A body that leans changes in depth: a shoulder goes away, an arm shortens, the chest covers the belt. Nobody gets that right from memory. Two people at one keyboard stayed wrong through three rounds, until two plain 3D figures settled it.

It also gives numbers nobody guesses. Leaning towards a camera 2.4 metres away makes a head 12 per cent larger at 15 degrees, 20 at 30.

## When

- **Every key drawing** in which somebody leans, turns, reaches, sits down, gets up, sits at a table, carries weight or has an arm across the body.
- **Two people who touch or share a thing:** both in one scene, because each decides where the other can be.
- **In between:** a few poses with frame numbers become every drawing (`Movement.md`).

## The tools

`scripts/stage/` is a room with true human bodies in it. It needs numpy and opencv, not Blender. A pose takes a second.

    python scripts/stage/stage.py SCENE.py --out WORK          sheet, warnings, numbers
    python scripts/stage/stage.py names                        all people, poses, hands, places

A whole scene file (metres; x right, y away, z up; left is the person's own):

    scene = dict(people=[{'who': 'man', 'pose': 'lean side', 'side': 'left', 'left hand': dict(to=(.42, .02, .98), shape='flat', palm='down', elbow='back out'),
                          'right hand': dict(to=(-.60, -.20, 1.2), hold=.07, along='up')}],
                 things=[dict(name='counter', box=(1.2, .6, .98), at=(.8, .1))],
                 camera=dict(at=(0, -4.2, 1.4), to=(.1, 0, .95), lens=50), light=dict(sun='left front', height=45))

Two people, one sits, one touches her: `scripts/stage/examples/two_people.py`. All words: `Stage.md`. By hand in Blender: `Body.blend`, `Blend.md`.

**Limits.** Fingers are plain: for a large hand set a better one on its wrist. A joint that cannot do it is refused; what only looks unnatural is not.

## From pose to drawing

1. **Build the spot in metres, with the camera of the shot.** Seat .46, table .75; camera about 2 away for two at a table, 4 for a wide picture.
2. **Pose by aims, not by angles:** this hand lies there, the eyes look there, the weight is on that foot.
3. **Read the warnings first.** Then ask: would a person do it like this?
4. **Bring the points back:** shoulders, elbows, wrists, hips, knees, table edge, outline, shadow edge.
5. **Trunk, both shoulders and both arms come from ONE body in ONE pose and are joined to one shape before a line is drawn.** Collar and lapels follow. New sleeves on old trunks: the client saw it every time (`faults.py show shoulder-two-humps`, `far-shoulder-too-far`). If the posed table and the drawn one differ, move the posed one.
6. **Hands larger than a coin** come from a posed 3D hand that holds the real thing, because nobody remembers which finger hides which.
7. Switch the pose off and judge the drawing alone.

No 3D picture is ever in the film. Face, hair and clothes are drawn: a mannequin knows nothing about cloth or feelings.

## The body is fixed

Describe each person once for the whole film, in the project and never in this skill: `bible/characters/NAME/body.json` with sex, age, height, kg, build, `film_head`. The stage finds it from the scene file. A scene says only WHO and which POSE.

- Grown-ups have 7 to 8 heads, a child of six about 6. Elbow at the waist, wrist at the hip joint.
- **Bones keep their length, joints stay in their sockets.** If a hand does not reach, the person leans, steps or sits nearer.

## A cartoon head

Pose the body with its true head. Then lay your film's larger head over it (`film_head`: an orange outline). It grows round the top of the neck, so its chin sits lower.

Chin above the edge of the table, in drawn head heights:

| Head | Upright | Forearms on table | Half up | Stands |
|---|---|---|---|---|
| as in life | 1.75 | 1.6 | 2.8 | 3.4 |
| 1.3 times | 1.25 | 1.1 | 2.05 | 2.5 |
| 1.5 times | 1.0 | .9 | 1.7 | 2.1 |

Much lower looks like a child at the grown-ups' table. Lower the table then, with everything on it, for everybody.

## What goes wrong

| What you see | What to do |
|---|---|
| The wrong arm moves | "Left" is the person's own. When they face us, it is on OUR right |
| The hand stops short | The aim was for the wrist. Aim with palm or fingertips |
| An elbow above the shoulder or out like a wing | Let the tool choose, or say "back" (pushing up), "down" (drinking) |
| Somebody leans and stares at the table | Lift the head from the neck until the eyes meet their aim |
| The upper arm is too short | The drawn shoulders are lower than the posed ones. Move them |
| Somebody gets up by half a head and glides away | The head really leaves the picture, the camera goes along, or cut on the movement |
| It looks like a mannequin | The outline was copied. Take points and overlaps, then dress the body |
