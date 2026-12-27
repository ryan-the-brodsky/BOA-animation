# Body.blend: the same bodies, posed by hand

For Blender 5 and later. Made by `blender --background --python make_blend.py -- Body.blend`; the file is public domain (CC0), its text `READ ME` says the same as this page.

1. **Open** the file. Top right, tick the collection of the body you need (man is on). Click the body's sticks, Ctrl Tab: Pose Mode.
2. **Start from a pose.** The time line has eleven, one every ten pictures: stand, contrapposto, walk, sit, kneel, crouch, all fours, on the back, on the side, lean back, lean side. Go to one. To keep your own change, key it there (I, Location and Rotation), or on a new picture after them.
3. **Pose.** Move (G) and turn (R) the handles: ring = hips, cubes = hands and feet, crosses = where elbows, knees and eyes point. Turn the sticks of spine, neck, head and collar bones. Hand handle, side bar (N), Item, Properties: `curl` 0 flat, .25 relaxed, 1 fist; `spread`. Single fingers: Armature properties, Bone Collections, show `inside, not for posing`.
4. **What it will not do.** Bones have no length to pull and no scale; joints stop where a person's joints stop (the table in `limits.py`). A hand put too far away is not reached: bring the hips or the trunk nearer. Moving the hips leaves hands and feet where they are.
5. **Light and camera.** One sun; turn it, and the edge of the shadow moves. Look through the camera (Numpad 0). A lens of 35 to 50 mm at 3 to 5 m looks like life.
6. **Export.** F12 gives two tones with lines. Only lines and shadow: View Layer properties, Override, Material `paper`. Transparent paper: Render, Film, Transparent. Save the picture from the render window (Alt S). For the numbers of joints and outlines use `stage.py`; the picture is for looking and measuring, never for the film.

Limits: trunk and neck stop at each joint for itself, so several joints at their end together look strained: spread a bend over all five sticks of the spine. Heavy bodies press into themselves when they crouch.
