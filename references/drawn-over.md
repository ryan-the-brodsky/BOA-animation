# Drawn, not rendered

Read when a place or a body stands as a 3D model, and before you show it to anybody. How to build the model: `places.md`, `bodies-in-3d.md`.

Contents: [why](#why) · [what the model gives](#what-the-model-gives) · [ink](#ink) · [paint](#paint) · [by hand](#by-hand) · [the proof](#the-proof)

## Why

The model is the pencil construction under the drawing. It makes perspective, overlaps, sizes and shadows true from every camera, and nobody should ever see it. We showed a finished room of ours to the client. It was praised as a model, and in the same breath came the question whether we would now draw it. What gave it away: rounded edges with a shine, smooth planes, perfect circles, and not one line that somebody had pulled. In front of it stood people with ink lines and flat shadows. They lived in another film.

Rich light hides it for a while. A hall with sun in lanes passed, a plain room did not. So test the plainest view first.

**Every view that the film uses is drawn over.** Not the model once, but each camera, the way a layout artist and a background painter do it.

## What the model gives

Borders of things against each other, creases, borders between two materials, the edge of the cast shadow, distance. From these the program or the artist takes the POSITION of lines. How a line looks, and whether it is there at all, is a decision.

## Ink

- **Strokes, not a filter.** A long line is pulled in one go, with a little pressure, slightly bent. At a corner it runs past or stops short. It opens towards the light. On near things it is doubled now and then.
- **Three distances.** Near things have the weight of the lines on people (about 2 px in a picture 1920 wide), middle ones 1.4 and lighter, far ones thin and in the colour of the air, or no line.
- The colour of a line is a dark tone of the thing, not black.
- Ovals as a hand draws them, not as a compass does.
- **Groups and gaps.** Screws, tiles, bricks, leaves and books get a few characteristic lines. All of them drawn is a wire model.

## Paint

- **Two or three flat tones for each material,** with a decided hard edge that follows the form. No smooth gradients, no shine on rounded edges, no soft dirt in the corners.
- A pool of light and a lane of sun have a drawn edge.
- Brush marks along the plane, with dry ends. A little warm and a little cool in the same wall. Paper only as a breath.

## By hand

- Nothing quite straight, nothing quite parallel. A shelf sags, tiles differ, each cable hangs in its own curve, an edge is chipped.
- Break the symmetry of what repeats.
- For each view add things that only somebody who looks would add: wear, a label, a stain, a reflection as two strokes.
- Calm behind the heads, dense lines where the story is.
- Far, middle and near stay separate layers, so that the camera can travel (`systems/1-cut.md`).

## The proof

1. The bare model on the left, the drawing on the right, one page. If the right side does not win at the first look, go on.
2. **Put a finished figure into the room.** One drawing, one hand? Same weight of line, same kind of shadow, light from the same side?
3. The plain bright view, not the dark one.
4. Details at full size: is there a stroke that a machine would not make?
5. Compare the numbers with the look you want (`scripts/lookcheck.py`, `look-study.md`).

The same is true for people. A posed 3D body gives joints, outline and shadow. The figure is drawn (`bodies-in-3d.md`, "From pose to drawing").
Never send a bare model as "finished", not even as a first look, unless you say in the first line that it is the construction.

`assets/templates/draw-over.txt` is the order to hand out.

**For rooms, houses and streets this pass is built:** `scripts/places/places.py` takes a floor plan, a camera and an hour of the day, and sets lines, tones, light and grain by itself (`scripts/places/Places.md`). By hand you do what it has no word for: a landscape, a crowd, a single view with a mood of its own.
