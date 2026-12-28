# Studying a look: from "like that series" to numbers

Read when the client names a series, a comic or a film as the direction, before the first figure is drawn. The tool is `scripts/lookcheck.py`. To keep a style for many films: `styles/README.md`.

Contents: [what you may take](#what-you-may-take) · [collect](#collect) · [look](#look) · [measure](#measure) · [write it for artists](#write-it-for-artists) · [compare](#compare) · [where the numbers mislead](#where-the-numbers-mislead) · [below the stills](#below-the-stills)

## What you may take

The way of drawing: line, paint, light, amount of detail. Never a person, costume, pose, place or composition.
The stills are study material. They stay in a temporary folder outside the project, with a note where each one came from. They never go into a project, a brief or a delivery. Say "thin even ink, one shadow", not the name of the series.

## Collect

- Ten to fourteen official stills from finished episodes, at least 1920 wide. No posters or fan art.
- A talk, a street by day, a night, a face close up (young, old, fair, dark), a hand, a full figure, a crowd, a fight. Day and night apart.
- Two or three stills of the look you do NOT want.

## Look

Enlarge a face and a hand and count: lines in the face, brow as line or as shape, lips, ear, wrinkles, knuckles, nails. **Write down what is left out.** Memory gets that wrong. Then hair, glass, metal, and what a room has that a figure has not: outline, soft changes, blur.

## Measure

| Question | Command | What the number says |
|---|---|---|
| How thick is the pen? | `lookcheck.py line STILL` | Pixels in a picture 1920 wide. "Middle" is the usual pen. Widest tenth over 1.8 times the middle: two pens |
| Outline heavier than the rest? | the same | "contour" against "inner lines". 1 = one pen for everything |
| How deep is a shadow? | `lookcheck.py tones STILL box=x,y,w,h` | Light is 100. 85 is hardly a shadow, 70 is clear, 50 is dramatic |
| Which colour is the shadow? | the same | Factors for red, green, blue: shadow = paint times these. The same for skin and cloth: one colour lies over the whole shot |
| How much shadow? | `lookcheck.py share STILL box=x,y,w,h` | Per cent of one material; for a whole figure name every paint with `light=`, `shadow=` |
| How much black? | `lookcheck.py share STILL` | Per cent of the picture under 20 of 255 |

Box tightly round one material with light and shadow: skin, then cloth, then hair.

## Write it for artists

One table with ranges, day and night apart. Ranges, because one still is one accident. Then ten short instructions with a number, such as:

- "One pen, 2 to 2.5 px at 1920, outline and inside alike. In a close-up the same pen, not a thicker one."
- "Shadow is the paint times .74 / .72 / .73, on skin and cloth. No second shadow, no soft edge."
- "One shadow shape for each form, at most a quarter of a face."

Last a list "this makes it look wrong", from the stills you did not want.

## Compare

`lookcheck.py compare OURS.png STILL1.png STILL2.png …` puts our number beside the range of the stills, says in words where we are outside, and names the one thing to change first. Add a box with the same material behind each name to compare the paint too: `OURS.png@590,160,300,400`.

**First ONE figure in one place,** through the tool, then beside a still at the same size, then to the client. Our first round, drawn from memory, had lines three times too thick, and only the client saw it.

Without stills, `line`, `tones` and `share` judge by the aims of one look (`AIM` in the file: thin even ink, flat paint, daylight). For another look put your own ranges there.

## Where the numbers mislead

| What | What happens | What to do |
|---|---|---|
| Enlarged or blurred still | lines read too thick; the tool says SOFT PICTURE | leave it out for the line |
| Cut-out | the same | `full=` with the width of the uncut picture |
| Black cloth, leaves, lattices | count as line, above all in the widest tenth | a box round the figure |
| `tones` picks the wrong two colours | hair instead of skin | it prints both: look, then give `light=` and `shadow=` |
| Grey paint | the hue jumps | use the factors |
| Two copies of one still | differ by 4 points of saturation, 3 degrees of hue | smaller differences mean nothing |

**"Inside the range" is not "good".** The numbers see no anatomy, no expression and no dull shape. `references/judging.md` begins where they end.

## Below the stills

**Take the picture apart first.** Cut the figures out of five stills and exchange: theirs on your ground, yours on theirs. Rank blind. In one film the figure carried 16 points, the ground 5, one light over both 8.
**Then the pencil, not another switch.** Seven quick ideas (a glow over the figure, darker lines, a simpler nose, a closer camera ...) moved nothing in 20 to 48 pairs each. The main figure drawn anew did: 5 to 17 points.
