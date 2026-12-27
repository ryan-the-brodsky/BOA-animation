# 5 Place and light

**Guarantees:** one place looks like one place from every side, people belong into it, and light tells the hour. **Form:** one file for each place, with a scale, ledges and one light. **Program:** `night.py sheet` and `check`.

## The quick way: a floor plan

`places.py new cafe shop FILM` copies one of fifteen finished plans (shop, kitchen, living room, bedroom, office, classroom, hospital, corridor, workshop, train, street, square, park, village, roof) into your film. You move walls, things and people in metres, and one plan gives **every direction of the camera**, with the same door, scale and light, at nine hours of the day:

`places.py plan cafe FILM` (from above) → `views` (eight cameras, small) → `paint cafe wide FILM` → in the board `"place": "cafe", "painting": "cafe_ann"`.

![Floor plan, four of its cameras, and one painting with two people from the line test in it](pictures/5-from-a-floor-plan.jpg)

It prints for each painting where each person stands (`marks`): `stands`, `away` and `in_front_of` go into the row of the person in the storyboard, `seen` into the chart. Another direction of the camera needs another drawing of the person. Page with all words: `scripts/places/Places.md`. Then make it a place of THIS story: colours in `places/style.json`, and three things only these people would have.

## By hand: a program for each picture

For a view the plans cannot give (from above, a machine, a landscape). One function for each layer, from far to near, and a few facts:

| Fact | Says |
|---|---|
| `SIZE` | the painting is larger than the picture: 3840 x 2160 at least, so that the camera can go near |
| `HEAD` | how high a head of a grown-up is where people stand. Every size follows from it |
| `EYE` | height of the horizon in the painting. Takes are seen from the same height; `check` compares |
| `LAYERS` | [["sky", 6], ["street", 1.5], ["ground", 1]]: name and distance. People stand at 1 |
| `LEDGES` | where things and people can stand |
| `LIGHT` | `warm`, `cold`, `angle` (0 lamp on the left, 90 above, 180 right), `strength`. One table for all shots of this hour |

How: `scripts/night/Night.md`, in gouache `scripts/toon/Toon.md`. Finished: `assets/templates/place-by-hand.py`.

**The usual scale,** also of the grey stand-in room: `SIZE` 3840 x 2160, `HEAD` 230, `EYE` 600, feet on 1950. Then one metre is 1000 points and the eye is 1.35 m high; charts say `"high": 1.35`. A camera [1960, 1070, 3420] shows everybody from head to foot, a width of 1400 shows one person to the belt. `chart.py` says how many points a walk goes.

![One place, three cameras: the sign keeps its side of each person](pictures/5-one-place-three-cameras.jpg)

## The order

1. **Floor plan** with the marks of the people, furniture and the line, the same one as in the storyboard.
2. **Grey layers in the right sizes.** Print the sheet of all shots. Now you see whether heads have room and whether nothing grows out of them.
3. **Fixed points:** choose three or four things that everybody recognises (door, lamp, sign). They keep their order, left to right, in every set-up.
4. **Paint.** Three planes: something near at the edge; the plane where people act, calm behind their heads; far away paler, with less contrast. Flat tones with hard edges, thin lines a step darker than the surface. The black outline belongs to people.
5. **Traces of use** where water, feet and hands leave them. No two windows alike. Spread evenly they are a pattern again.
6. **The other sides** come by themselves from a plan. By hand, one painting for each direction of the camera: the wide picture, and what lies behind each person who gets a picture alone. The same scale, hour and fixed points (the sign stays on Ben's left). In the board: `"place": "stop", "painting": "stop_ben"`. Two people who talk need at least two paintings.

## Light

- One main light for a place and hour. The shade on people falls on the same side as on walls; chart and place both know the side.
- Shade is one calm shape with one edge, never spots.
- A scene has a colour of its own, and the next scene differs in it: one sees the change of place before one understands it.
- People are the lightest or darkest thing in the picture. Squint, or make the picture small and grey: who is it about?
- `"light"` in a set-up changes the light for that shot. A change needs a cause: a lamp, a door, a cloud.

**Weather and air** are `effects` of the shot: rain, snow, falling leaves (each with `"area"`: where one sees them, [x0, y0, x1, y1]), dust, sparks, bits that are brushed off a sleeve. List and fields: `scripts/night/Night.md`. What lies on a table or on the ground has a flat shadow with a clean edge; a soft halo looks like a computer.

## What the programs find

`horizon` a person is seen from another height than the place · `grows` something grows out of a head · `scale`, `hovers` · `edge` the painting ends inside the picture · `covered` something lies over a face · `empty`.

## What you must look at yourself

1. Do feet stand ON the ground, with a shadow that touches them? Do room and people share one eye level? A room seen from above behind people seen from the front looks tilted.
2. Cover the people. Is it a place somebody has lived in, or a stage?
3. All shots of the place side by side: same door, same colours, same light?
4. The first picture of the scene without a word: do we know where and when we are?

An hour spent on a place counts for all its shots. Two or three are enough for five minutes.

Longer: `scripts/places/Places.md` (floor plans), `references/places.md` (your own houses and streets in 3D), `references/look.md` (choosing a style), `references/look-study.md` ("like that series").
