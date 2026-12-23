# Look: line, colour, light, places

Read before you draw in a style, build a place, or make a shot that says where we are.

Contents: [the style sheet](#the-style-sheet) · [a wanted look is measured](#a-wanted-look-is-measured) · [a bad source is not a style](#a-bad-source-is-not-a-style) · [line and paint](#line-and-paint) · [things that must not shimmer](#things-that-must-not-shimmer) · [light by the hour](#light-by-the-hour) · [places](#places) · [shots that say where we are](#shots-that-say-where-we-are) · [clothes and small things](#clothes-and-small-things)

## The style sheet

Do it before the first pose. Skipping it cost me 26 shots.

1. From finished frames of the film (or the comic, or the reference the client loves) cut three faces, one hand, one wall, one prop. All at the same size, in a row. (Stills from somebody else's series stay outside the project, see the next section.)
2. Draw the same things with your pens. Put them underneath, at the same size.
3. Write down ten differences **as shapes, not as feelings**. "Theirs looks more confident" cannot be repaired. "Their second line crosses the first, mine runs beside it" takes three lines of code.
4. Remove them. Look again. Two rounds.
5. Compare only through the code that makes finished frames. Quick previews often leave out paper and grain, and then you measure the wrong thing.

What usually gives a program away:

| What gives it away | What a hand does |
|---|---|
| A thin second line at the same distance along every outline | The second pass is as wide as the first, thin as a wash, and crosses it from side to side |
| An even ripple along every edge | Short straight runs of uneven length, with corners |
| Eyebrows and folds as dashes of one width | Heavy at one end, over an arch, out to a point |
| Hair as a striped block | A few comb marks that start together and run the way the front edge runs, plain colour behind |
| Shadow with regular teeth | Long quiet runs, then a few deep bites |
| Perfect circles and straight rulers | A circle that does not quite close, a line that leans |
| White round dots in the eyes | One cut of light, the same direction in both eyes and in every shot |
| Everything equally detailed | Detail at the face and the hands, big calm shapes elsewhere |

A high-contrast look (black ink, heavy shadow) has its own test: squint. The black shapes alone must show who is there and what they do. Decide for each picture which third is black, and keep black shapes joined together. Thin lines carry almost nothing there.

## A wanted look is measured

"Like that series" is a wish and not yet a style. We once drew a figure "after" a well-known series, from memory. The client turned it down: too much of a cartoon, the lines too thick, more like another show. Then we measured stills of the series:

| In a picture 1920 wide | The series | Ours, from memory |
|---|---|---|
| Half of all ink is thinner than | 2 px | 6 px |
| Black | 2 to 3 per cent | 36 per cent |
| Skin in shadow, when the light is 100 | 69 to 79 | 53, and far more orange |
| Shadow in a face | 5 to 25 per cent | about 40 per cent |

The next drawing was made from the numbers, and the client saw a big step forward at once. Nobody had been careless. Memory keeps the effect of a style and makes everything stronger.

How to do it in half an hour, with the tool for it (`scripts/lookcheck.py`), is in `look-study.md`. In short:

1. **Ten to fourteen published stills,** for study only. They never go into the project, a package or a drawing, because a picture that lies in the folder gets copied sooner or later by somebody who does not know what it is.
2. **Measure them all at one width:** line, black, light and shadow of skin, share of shadow in a face. Count the lines in a face. Day and night each get their own column.
3. **Write the numbers into the style page before the first picture,** and measure your own picture with the same tool. The name of a style is no style page: ten artists have ten memories of it.
4. **The tool raises the alarm, the eye decides.** Put your picture beside a still, at the same size.
5. **Ask with ONE figure in one place.** Seven figures in the wrong look are seven times the work.

**The client's favourite is a direction, not a template.** Take the way of drawing: line, flat colour, number and shape of the shadows, proportions. Take no person, costume, pose, place or composition. The craft is open to everybody, the rest belongs to somebody, and a copy is weaker than its model in every shot.

## A bad source is not a style

A comic, a sketch or an older film often gives only the story, the cast and the costumes.

- Read a page once. Write down in words who is there, what they want and in which order it happens. Close it. Then stage it, pose it, light it and draw it anew. No angle, crop, pose, face, hand or fold comes along.
- **"It is like that in the source" is a fault, not a reason.** Bad drawings agree with each other, and so nobody notices. Seven of our figures matched the source and one another, all with the same bad lines, and 86 shots were drawn before the client had said yes to one figure.
- "Ours is better than the source" is no measure either. The measure is a stranger who has never seen it and finds nothing wrong.
- So ask in the first hour which drawings are the standard, and get a yes to each main person before the first shot.

## Line and paint

- One pen function, one paint function, one paper function, used by everybody.
- Line weights belong to the look, so write them down. In an inked comic look they go with distance: thick round big shapes in front, thinner inside, thinnest far away; at 1080p about 6 to 8 pixels outside and 3 to 5 inside for a figure that fills half the picture. Other looks have one thin, even line of 2 pixels in every size of shot.
- Flat colour, one or two hard-edged shadow shapes cut to the silhouette, one light stroke on the side of the lamp if the look has one. No airbrush on people. Begin with the shadow under the jaw and stop early: each further shape has to say something about the form.
- **One shadow colour for everything in a shot:** the paint multiplied by one pale tone. Shadow mixed with black looks dirty, and a shadow chosen for each thing puts people and room under different lamps.
- Sample colours from finished frames, not from memory. Keep a palette with names (skin, skin in shadow, ink) and use only names in the shots.
- Clothing folds start where cloth is held (shoulder, elbow, button) and are few.
- The whole picture is painted: begin each shot with a backing larger than the frame. A thin transparent line at the edge shows only in the printed film.

## Things that must not shimmer

Shimmer comes from randomness that changes with the frame number. Rules:

- The seed of every wobble comes from the name or place of the thing, never from the frame.
- While a drawing is held, it is the same drawing: same shape, same seed, same stroke numbers. Compare two held frames pixel by pixel; the difference must be nothing.
- Paper and grain either stay still or change on a slow regular beat, everywhere at once. Decide once.
- Windows, stars and lights in the distance change by a table, not at random on every frame.
- A richer texture shows a flicker that a smooth wall used to hide. Run the test again after every change of style.

## Light by the hour

The fastest way to make a film look directed. One table for the whole film: frames, place, hour, light. One program lays it over everything.

- Two layers: first a hard-edged shade on the scenery, laid just before the first person is drawn (a wedge of window light, a pool under a lamp, a dark top of the room), then a thin tint over everything. People stay readable because the strong part is behind them.
- Things that shine (a screen, a lamp, an eye) are left out of the night tint. A dull screen in a dark room is a common mistake: the tint was laid over the telephone too.
- Cut shapes, not blurs. They hold still for the whole shot.
- A few names are enough: morning, noon, gold, dinner, late, night with screen, night with lamp, party, bar. Each is five lines of numbers.
- **The light belongs to the place and the hour, not to the camera angle.** We once lit the close-ups of a night scene by the lamp and the two-shots by the screen. Each picture was beautiful, and the scene flickered between warm and cold at every cut. Go through all shots of a scene side by side before you print.
- Light may tell the story: colder when the plan goes wrong, one warm window in a dark house. Change it on a cut or slowly over a second or more. Average brightness goes up once or down once and does not jump about.

## Places

A background that stands behind many shots is built once in 3D and then painted: `places.md`. What holds for every room:

- One function per room, with parameters for camera and hour. Every shot that shows the room calls it.
- Draw a floor plan first: doors, windows, furniture, who sits where, where the light comes from, where the camera may stand. Send it to everybody who draws in the room.
- Then stay on one side of the line between two people who talk, so that left stays left.
- When a corridor shows a door from outside and the room shows it from inside, it is the same door: one or two wings, handle, colour.
- The room behind close-ups is the same room: door, window and lamp are where the plan says, only larger and softer.
- Something behind every opening. An open door with nothing behind it looks like a pane of glass.
- Leave 20 per cent of the picture calm.

## Shots that say where we are

What people mean by establishing shots. Three to five seconds at the beginning of a scene, when place or time change.

Each one answers three questions in the first second: **where, when, who is about to do something there.** And each one tells one small story, or it is dead time:

- A train crosses close to us, and behind it stands the building in the morning light. In the window somebody comes in with his arm up in greeting. Next shot: the greeting from inside.
- The sky goes from amber to plum while windows light up one after another. Behind one of them somebody lays a table. Next shot: the table.
- The same building at night, dark but for one green window. A black car rolls up. Next shot: the visitor in the chair.
- The camera goes back from a face through a window, and we see who has been watching all the time, and that one chair is empty.

How to build them:

1. Three to five clear layers of depth, darker or paler with distance. Something large close to the lens gives scale.
2. The thing we go to sits on a third of the picture and has the strongest contrast.
3. One movement leads the eye there: a train, a car, a bird, a light that goes on.
4. The camera eases in by 5 to 15 per cent, or stays still. It does not float.
5. Small people are real little people: a walk, a coat, a gesture that reads as a silhouette. Wheels turn, feet do not slide.
6. The last picture hands something to the next shot: the window, the direction, the colour, the door.
7. Build one city that can be lit for every hour, with the same tower in the same place each time.

They need no dialogue, so they fit between old shots without touching a voice. Two seconds before the first word are enough, one second after the last.

## Clothes and small things

Start each character's sheet with the body: how many arms, legs, fingers and feelers, how tall beside the others, what is the same from behind. That sounds silly until somebody draws a four-armed alien with two arms, as we did, in a whole scene.

**One small construction sheet for each costume before its first picture,** front and back. Without it a costume is a heap of lines, and you see it first at neck, collar and shoulders, where one thing lies over another. Ours stayed unfinished there for several rounds. Five questions:

| Ask | Because |
|---|---|
| Where is it fastened? | A cape that hangs from nothing floats as soon as its owner turns |
| What lies over what? | Otherwise every artist decides again, and the collar changes at the cut |
| How thick is it? | Thick cloth has an edge you can see and stands off from the neck. Thin cloth lies on it |
| Where do folds begin? | At the places that hold or press it: clasp, shoulder, elbow, belt. A fold from nowhere is decoration |
| Where is the body under it? | Draw neck, shoulders and waist with dots. Otherwise the head stands on the cloth and not on a neck |

Then keep a list with the characters, not with the shots: colour codes of each outfit by scene, ring and watch (which hand), pocket square (which side), nails, glasses, parting of the hair, what is in which pocket. Two people who look alike get one colour each, in every place and on every thing they own.
Go through each scene once only for this list. It is a different way of looking, and nobody does it while judging the acting.
