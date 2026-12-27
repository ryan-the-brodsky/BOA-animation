# anime-elegant

Elegant adult drama in the manner of Japanese television anime: a thin red-brown line, one hard shadow, soft rooms in one hue, people who hold a pose and let their eyes, their mouths and the camera do the talking.

This page says in words what `profile.json`, `heads.json` and `outlines.json` say in numbers; `profile.json` also says what each number was read from. Clothes, haircuts and rooms are examples, not the style. The other seven sub-styles in `sub-styles.json` were read off real heads as well, but we have never drawn them: they are a beginning, not kits.

## Hard rules: the same in the whole film

- **Line:** contour 2.4 pixels, inner lines 2.0 pixels at 1080 lines, however large the head is. Dark red-brown (#543b31), inside the skin a little lighter, in the hair a dark shade of the hair's own colour. It thins out where a form turns to the light, and pools under the chin.
- **Shadow:** one tone, .72 of the brightness of the colour, hard edge. In ordinary light it covers 4 to 12 % of a face: under the hairline, under the nose, under the lower lip, on the neck. The cheek is lit as far as the ear, from every side and by lamp light, too; the jaw is a drawn line.
- **Eyes:** calm and narrow. Open for .055 to .076 of the head in women, .043 to .067 in men, .030 to .035 in old people. The upper lid cuts the iris. One main glint.
- **Nose:** a short side line with one small wedge of shadow, its tip at .70 of the head.
- **Chin:** pointed, small.
- **Hair:** five to ten large locks with one connected shadow and few thin streaks of shine. It lies **over** the forehead: from hair to eyes is 1.15 times as far as from eyes to chin.
- **Ground:** a painted room or night in one hue. Behind a head it is out of focus, one quiet tone, about .7 as bright as the head; behind whole people it is sharp. The figure has a line, the ground has none.
- **Print:** clean, no visible grain, glow only at windows and lamps. Nothing is darker than 24 of 255. No bright outline all round a figure.
- **Time:** in ordinary scenes a body moves for a third of the time. One movement has about four drawings and lasts half a second, then it rests as long. A still body, a mouth in three drawings and one blink carry a line.

## Soft rules: may change with age, mood and light

- Lids: lowered to half of calm, wide to one and a half times. A comic face may go further for a second.
- Eyebrows, mouth and the share of a face that lies in shadow: up to a fifth and more in a dramatic moment.
- The palette of a whole shot at a peak, figure and ground together, on a hard cut.

## Never

- Calm adult eyes that are open wider than .10 of the head.
- A dot for a nose, or a round baby chin, on a grown-up.
- Candy colours, evenly lit, on a sharp ground.
- A body that swings all the time. Preparation, overshoot and settling on every gesture belong to another tradition.
- A face like a mask: a hard edge of shadow from the temple down to the jaw, before the ear. One exception: a villain who is staged, and the table says why.
- A collar that stands off round like a pillow. Real ones are shut, or turned down and lie, or open with a clear corner.
- A neck with a hump or like a vase, a sleeve that lies on the shoulder like an egg, an elbow like a ribbon.

## How people draw it

Taken apart from 26 step by step lessons, and a few more for hands, cloth and old faces. The order counts.

1. **Skull first.** A circle, a centre line for the turn of the head, a horizontal one for the eyes. The jaw hangs on the circle. ([three-quarter and side view](https://www.clipstudio.net/oekaki/archives/176083))
2. **Marks down the face:** crown, hairline, upper lash, under the nose, chin. The far eye is about .7 as wide as the near one, and all features sit on one axis that turns with the head. Men: flatter eyes, straighter lines, brows close to the eyes.
3. **Hair:** hairline and crown first, then an outline **outside** the skull, then overlapping locks along the flow, then stray hairs, last a few fine lines. ([hair](https://www.clipstudio.net/oekaki/archives/152318))
4. **Line:** outside stronger than inside, heavier away from the light, open where light falls. ([line](https://www.clipstudio.net/how-to-draw/archives/163108))
5. **Shadow and shine:** three to six designed shapes, never a soft cloud. Shine follows the round of the skull in short clusters. ([shine](https://www.clipstudio.net/oekaki/archives/152927))
6. **Neck and shoulders:** slimmer than real. The throat runs straight down from behind the chin, never outwards; the nape begins under the lobe of the ear, gets only wider and never comes in again; then one corner, and the shoulder line falls at 11 to 35 degrees. Of a man one sees a light strip of nape behind the shadow of the jaw.
7. **Hands:** the palm is a trapezoid, the finger bases lie on an arc, fingers are half of the hand, the thumb has a root of its own. ([hands](https://www.clipstudio.net/oekaki/archives/149736)) In about 15 of 100 stills one sees a hand at all. Show one when it does something the story needs.
8. **Colour:** flat base, one shadow, a second small one only under chin and collar, light last.
9. **Mouths while speaking:** three drawings, each for three pictures. The phrase begins on the half open mouth, never late. Shut on m, b and p.

## The tricks of this style

| Trick | What it is for | How often |
|---|---|---|
| Held drawing while the voice goes on; we look at the listener | talk costs no drawings and gains a second person | in most talk |
| The mouth closes, the voice goes on, the room disappears | a thought has its own stage; the real room breaks in to end it | once or twice in an episode |
| The room leaves: roses, rays, black, strokes | feeling, not place. The figure is a still, the ground moves | a loud moment every 28 s in Ouran, 16 to 84 s in others; the limit here: 30 s apart at least, 10 s long at most |
| Second palette for figure and ground together | the peak. Drawing and black line stay, so the eye accepts it | once in a scene |
| Letters as part of the picture | they stand for a mood, not for a noise | with the loud moments |
| Three times the same moment, or a painted still at the end | time stops where feeling peaks | once in an episode |
| Straight face after the gag, and a silence | the silence is the punchline | after every gag |
| Depth instead of a row: over a dark shoulder cut by the frame | the strongest single gain in our blind rounds | whenever two people talk |

Take the trick, never a character, a pose, a logo or a lettering.

## What the rulers ask

`python3 KIT/rulers/look.py FILE.py` goes over every picture that is painted with this kit. Its [page](rulers/README.md) says what each ruler knows and what it cannot see.

- **Joints:** no joint more than 3 degrees beyond what a person can do, read from the posed body.
- **Necks, arms, shoulders:** the outline that is really painted, not the bones, against `outlines.json`.
- **Hands:** the side of the hand that is drawn is the side that the arm shows.
- **Gestures:** somebody real has held an arm like that. **Faces:** no arm lies across somebody else's mouth.
- **Seams:** a line across a limb, a step, a gap between line and paint, a hole.
- **Movement** is asked of a film, not of a picture: of every shot while it is filmed, and of the whole film by `film/manner.py`. A body that moves for more than 42 % of the film is refused, and so are loud moments that come too often. The [film machine](film/README.md) asks more than the rulers here.
- Each writes JSON, each refuses, and each says what it did not ask.

## What we do not know yet

- Whether strangers accept it. In the last blind round it lay under the weakest tenth of real frames.
- Hands and women's eyes, the two things that give us away first.
- Side views rest on few stills: fewer than six for most numbers, too few to refuse anybody.
- Cuts a minute are cited from a studio, not counted.
