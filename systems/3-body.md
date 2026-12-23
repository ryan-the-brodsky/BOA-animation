# 3 Body

**Guarantees:** true proportions, whole arms, real hands, one outline, the same person in every drawing. **Form:** one file for each person, and poses by aims. **Program:** the stage refuses joints that cannot do it; `chart.py` prints what is too far; the hand form finds wrong hands.

Bodies are never drawn from memory. A 3D figure with fixed bones is posed, dressed and then drawn.

## A person: `cast/ann.json`

```json
{"body": {"who": "woman"}, "skin": "e6b48f", "eyes": "3f5a4a",
 "hair": {"style": "bob", "colour": "5a3524"},
 "top": {"kind": "pullover", "colour": "c4623f", "sleeve": "long", "neck": "round"},
 "bottom": {"kind": "trousers", "colour": "3d4a63"}, "shoes": {"kind": "shoe", "colour": "2f2a2c"}}
```

| Field | Words |
|---|---|
| `body` | `who`: man, slim man, tall slim man, strong man, heavy man, old man, old heavy man, woman, tall slim woman, strong woman, heavy woman, old woman, boy, girl, boy of 6, girl of 6, boy of 14, girl of 14, black man. Or measures: `sex` (f, m), `age`, `height` in metres, `kg`, `build` (-1 slight, 0 normal, 1 broad, or a word: slim, strong, heavy ...), also added to a `who`: `{"who": "old woman", "height": 1.58}` |
| `hair` | `style`: short, bob, long, tail, bun, curls, rim, none; `colour`, `length`, `parting` |
| `top` | `kind`: shirt, blouse, pullover, tshirt, dress; `sleeve`: long, short, none; `neck`: round, v, high, collar |
| `bottom` | `kind`: trousers, shorts, skirt (`length` in metres below the waist, usual .56). With a dress: `null` |
| `coat`, `tie`, `shoes` | coat `kind`: jacket, coat, uniform; `open`: true or false; `length`: .30 jacket, .75 coat. `tie` is only a colour and needs a shirt. shoes `kind`: shoe, pump, boot, trainer |
| `face` | `jaw`: normal, square, narrow, round, long, pointed, strong, weak; `nose`: normal, small, long, hooked, broad, upturned, straight, snub; `brows`: normal, thick, heavy, thin, arched, straight, bushy; `eyes`: normal, large, small, narrow, round, hooded; `lips`: normal, thin, full, wide, narrow; `cheek`: normal, hollow, high, full; `lines`: 0 to 1 |
| `apron`, `watch` | `{"colour": "3f5a4a", "bib": true, "length": 0.56}`; `{"side": "left", "colour": "4a3428"}`. A `top` can have `stripes`: `{"colour": "2f4a6b", "wide": 0.024, "gap": 0.030, "way": "across"}` (or `down`) |
| `holds` | what stays in the hand for the WHOLE take, with fingers that close round it: `{"right": {"kind": "cup"}}` (cup, glass, phone, folder, book) needs the hand shape in the pose: `"right hand": {"to": [..], "shape": "round a cup"}` (`round a phone`, `on a folder`, `on a book`). What is taken or put down is a thing of the film instead (`held`, page 2) |
| `beard`, `glasses`, `hat`, `belt` | beard `style`: full, moustache, stubble; glasses `style`: round, square; hat `kind`: cap, knitted; each with a `colour`. `belt` is only a colour |

Costumes to copy from: `assets/costumes/`.

Choose one or two face words that differ from everybody else in the film.

**Not yet seen in a whole walk:** coat, skirt, dress. Try it first.

Colours are one value; the shade is made from it. **Make a sheet first:** `chart.py new pose ann-sheet ann FILM`, then `chart.py make` and `chart.py large` (person, head, both hands). Look, repair, and get the client's yes before a shot is drawn. Two people of one film differ in height, outline and main colour, so that one knows them as black shapes.

![Six people made from cast files](pictures/3-six-people.jpg)

## Drawn, not traced

A 3D model lies under every person, and nobody may see it. Arms like tubes, cloth like a skin, thin slivers of shade and folds that start nowhere give it away. So the stage draws an arm with its muscle and a corner at the elbow, sleeves that hang, a third of the person in a few large pieces of shade, folds from where cloth pulls. How strongly: `"drawn"` in the person file, from 0 (the bare model) to 1 (usual). `chart.py large` measures it and warns: LOOKS TRACED.

![Three people, each twice: the bare model with a line round it, and drawn](pictures/3-drawn-not-traced.jpg)

## A pose

A held pose in a shot is a chart of its own (`chart.py new pose ben-waits ben FILM`). `"seen": {"looks": -50}`: to which side of the screen the person looks, minus is left.

**Rest must look like rest.** Take a pose from the shelf by its name and change what you need: `{"pose": "sits, one hand on the seat", "head": {"turn": 26}}`. There are: sits, hands on the thighs; sits, one hand on the seat; sits, hands between the knees; sits, leans back; stands, weight on one leg; stands, one hand on the hip; stands, hands folded in front. Both hands should be seen, the arms not parallel.

![People at rest, all from the shelf](pictures/3-rests.jpg)

Say what the body DOES, not its angles: this hand lies there, the eyes look there, the weight is on that leg.

```json
{"pose": "sit", "on": 0.45, "spine": {"bend": 14, "twist": 6}, "head": {"nod": 20, "turn": -10},
 "left hand": {"to": "left knee", "off": [0, 0.1, 0.02]}, "right arm": {"front": 4, "out": 8, "bend": 18}}
```

`pose` is one of: stand, contrapposto, walk, sit, kneel, crouch, all fours, lie on the back, lie on the side, lean back, lean side. Hands: relaxed, flat, spread, fist, point, pinch, cup, claw, or `hold` with a diameter. All words: `scripts/stage/Stage.md`; `python scripts/stage/stage.py names` lists them. Left and right are always the person's own.

- The whole person makes a gesture. The trunk helps, one shoulder is higher, the weight is on one leg.
- A hand does not reach? Then the person leans, steps or sits nearer. Bones never stretch.
- How do people do it? `python scripts/natural.py show GESTURE`: from recordings.

## The five questions for every hand

A reader answers them from the picture, without saying "good" or "bad": **Whose hand is it? Left or right? Do we see back or palm? Where does the thumb point? What does it hold, and what carries the weight?** Then the answers are compared with what was ordered (`assets/templates/hand-reader.md`). Ask two readers of different make.

## Look at it, large

![chart.py large: the person, the head, both hands](pictures/3-large.jpg)

`chart.py large FILE [PICTURE ...]` shows head and hands bigger than your own. Neck between jaw and collar? Both eyes at the same point? Five fingers, thumb on the right side? Sleeve grows out of the shoulder? A repair goes into the pose or the person file, never over the picture.

**Not possible yet:** two people who hold each other. For a hug, choose a view in which one covers the other, or draw it by hand.

More: `references/arms-and-hands.md`, `references/bodies-in-3d.md`, `references/natural-poses.md`. Tests: `scripts/stage/test_body.py`.
