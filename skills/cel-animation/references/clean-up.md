# Clean-up: one skin, one cloth, one outline

Read when the drawings of a scene stand, before the last print, and when somebody says "I can see the seams".

Contents: [what it is](#what-it-is) · [nine things to check](#nine-things-to-check) · [order of work](#order-of-work) · [who does it, and what it cannot do](#who-does-it-and-what-it-cannot-do)

## What it is

We draw a figure from parts: thumb, palm, cuff, sleeve, chest. Each part brings its own outline, and the viewer sees a collection of shapes. A studio has a clean-up department for this. One person draws the final line over the assembled parts, and decides **which edges the viewer is allowed to see.**

Why a pass over everything, and not one repair after the other: our client named one seam after the other, and each repair left the next one standing. The missing thing was not a better thumb. It was that decision.

The test: hide all colour. Does the line alone still tell what the person is doing? Then follow one long edge, from the neck over the shoulder to the hem of the sleeve. It carries the arm, and a short stroke inside says where the cloth is sewn. Real seams and changes of plane keep their line.

## Nine things to check

1. **Two pieces of the same skin or cloth.** Trace the longest sweep through the joint. Give the pieces one surface name and a depth. Unite their paint and trace the exposed boundary once. Flag old outlines with that surface on both sides. Check the new edge for a notch or a sudden turn.
2. **Wrist and cuff.** Draw the hollow behind the wrist and the near lip across it. Use one curved opening for both, carry skin inside it and draw the front band last. Flag a visible wrist end, a gap to the lip, or two almost coincident cuff arcs. The figure program does this by itself for sleeves and round necks: the open end of a garment is one calm oval (its first two waves), what lies before it is skin, what lies behind it is cloth. Decide such a border once for the whole edge, never point by point: where wool and wrist are equally near, a point-by-point answer bites wedges out of the hand.
3. **Sleeve and shoulder.** Travel from the neck over the deltoid. Pick up a fold at the armpit. Share the shoulder curve and its direction. Keep a short sewing line only if the garment needs it. Look for a cap across the arm, crossed creases or two different slopes at the join.
4. **Head and neck.** Let the jaw turn in front of the neck. Lose its line where the cheek runs into it. Attach the neck behind the jaw and cast the jaw shadow on it. Keep the far edge hidden. Flag a complete chin loop over a neck, two jaw lines, or a neck edge that shows through a turn.
5. **Collar.** Wrap the back around the neck and let the points lie on the shirt. Give the neck and both leaves the same opening. Draw back, neck, front leaves, then any tie over them. Check which line stops at each crossing. Flag leaks of shirt colour and stripes that run past a fold.
6. **Folds drawn as little islands.** Start at a pull or compression and lift the pencil as the cloth relaxes. Give a fold an open centre line. A filled wedge of shade can be closed and still have no ink border. Find small ink loops inside a panel and several strokes running along the same crease.
7. **Grain or shadow jumps.** Squint and follow the dark side around the bend. Use one paper in the figure’s coordinates. Design the shadow across the joint, clip it once and paint once. Compare paper transforms and sample the shade just across the old boundary for a step or double darkness.
8. **Even line weight.** Bear down at a crossing. Ease off into the light and at free tips. Set width along the stroke by its job. Taper details and keep silhouettes legible at screening size. Compare the widths of outside edges, interior marks and their last few millimetres.
9. **Things pasted on hands.** Draw the grasp and the object together. Show pressure at the contact. Split the grip into far fingers, object and near fingers. Register all three to the same contact points. Flag a handle visible through a pad, a gap at contact, or a prop that slides in a held grip.

## Order of work

First settle the pose and the crossings in rough line. Redraw a missed grip, a hand pointing the wrong way or a fingertip kissing the wrong face here. No rule about paint can tell a pat from a touch under the chin. Build shared curves, depth order, cuff openings and paper coordinates into the keys and inbetweens. On the last pass unite declared surfaces, cut hidden ink, join shadow planes and taper the surviving marks. Use the checks above to find places to look. A real overlap can put skin on both sides of a necessary line. Watch the line test in motion, then the painted shot at size. A join that pops for one exposure still fails.

## Who does it, and what it cannot do

- One person or one model for the whole film, with the right to redraw. A pass that may only blend edges cannot repair a wrong grip.
- Three trials of ours: a wrist at a bowl and a hand with a spoon became much better. The fingers stayed too regular, and a hand under a chin needed a new pose. So a bad pose goes back to the artist first (`systems/3-body.md`).
- They were single pictures, and the choices were made by hand for each one. That a program can clean a whole film by itself is not shown.
- In the line of prints it comes after quiet and before the critics: what is held needs cleaning once, what moves needs it in every drawing.

**The program: `scripts/soft/soft_whole.py`.** Draw the parts of one skin or one cloth inside `with whole(c, 'skin') as c:` and they come out as one shape with one outline, one shadow and folds that open and end thin (0.2 seconds a picture, any skia canvas, also the one of the film machine). `python scripts/soft/soft.py sheet OUT.jpg` shows a hand, a shoulder and an elbow before and after. How to use it: `references/soft-renderer.md`. It closes seams, it does not repair a pose: for that, the nine checks above, with your eyes.
