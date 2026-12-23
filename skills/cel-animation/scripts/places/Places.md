# Rooms and streets from a floor plan

`places.py` builds a place in metres and paints it for any camera. You write the floor plan. Every camera sees the same door at the same spot, in the same light, metres and horizon as the people of `scripts/stage`. It needs numpy, opencv-python, skia-python and, once, a C compiler.

```
places.py shelf                          fifteen ready plans
places.py new cafe shop FILM             copies one:  FILM/places/cafe.plan.json
places.py plan cafe FILM                 the floor from above, with marks and cameras
places.py views cafe FILM                eight cameras, small and grey
places.py paint cafe wide FILM           one painting in layers (`all`: every view of the plan)
places.py paint cafe wide FILM night     the same picture at another hour
places.py words                          every thing, material and hour
```

## What to write

x goes to the right, y goes away, both from the corner on the left in front. z goes up.

```
{"name": "cafe", "kind": "room", "size": [7.2, 5.4, 2.9], "hour": "afternoon", "outside": "street",
 "of": {"floor": "boards", "wall": "8fa39a"}, "walls": {"north": {"low": "wainscot"}},
 "things": [{"window": "west", "at": 3.4, "curtain": true}, {"door": "north", "at": 6.3},
            {"counter": [3.3, 3.7], "with": ["till", "cups"]}, {"shelf": "north", "at": 1.2, "holds": ["jars", "bread"]}],
 "people": {"ann": {"at": [3.0, 4.4], "faces": "ben"}, "ben": {"at": [3.7, 2.8], "faces": "ann"}},
 "views": {"wide": {"from": [3.6, -2.6], "to": [3.4, 3.2], "wide": 6.6}, "ann": {"from": [2.2, 2.2], "to": "ann", "wide": 2.4}}}
```

- **Walls** are north (far), south (near), east, west. A thing hangs on a wall or stands at it (`"at"`: metres along it), or stands free at `[x, y]` with a `"turn"`. Fronts look to the south.
- **A camera** stands at `from`, looks to `to`, and sees `wide` metres at that distance. `high` is the eye, usually 1.35. A camera behind a wall takes that wall away, with everything on it.
- **`kind`** is `room`, `street` (`north` and `south` are rows of houses, `along` is its length) or `open` (`box`, and `beyond` for what closes the view; `"down": 14` makes it a roof above a town). Copy `street`, `park` or `roof`. `outside`, behind the windows: street, town, garden, trees, hills.
- **A quiet street:** `{"gap": 12, "with": "lawn"}` is open land instead of a house, `"ends": {"east": "fields"}` lets the road run out of the town, `"blind": [0]` leaves the first window of a house out, for a head before plain wall. See `assets/example-film/places/stop.plan.json`.
- **A take that draws its own bench** needs only the shadow: put the bench into the plan and into `"hide"` of the view. What is hidden still throws its shadow.
- **Names decide chance.** Books and leaves stay the same in every shot; another name gives another shelf.
- **Hours:** morning, noon, afternoon, sunset, evening, night, grey, rain, snow. The sun comes through the first window, or from `"light": {"from": "west", "high": 30}`.
- **Look:** `FILM/places/style.json` is for the whole film, `"style": {...}` in a plan for one place.
  - `"drawing"`: `line` ink, thin, bold or none. `linedark` .66: how dark it is. `wobble` 1.3: how far edges waver (0: ruler). `brush` 1: brush marks and stains (0: even paint). `stones` 1: how much one stone or board differs from the next. `joints` 1: the lines between them, `lost` .35: how often they fade out. `tones` 3: hard steps of shade in corners (0: soft).
  - A flat cel look: `{"drawing": {"line": "thin", "brush": 0, "stones": 0.3, "joints": 0.4, "wobble": 0.4}}`.
  - `"hours"`: `shade_strength` is how bright the shade is, `lamp_strength` the lamps, `"sunny": false` takes the sun away, `sky` are its colours from the top down. The usual evening is dark in a room. Brighter: `{"hours": {"evening": {"shade_strength": 1.6, "lamp_strength": 1.2}}}`.
  - `"paint"`: one material, for example `{"paint": {"brick": {"col": "7a4a44"}}}`.

## What comes out

`NAME_VIEW.json` with one picture for each layer, as the film machine reads it. In the board write `"place": "cafe", "painting": "cafe_ann"`, in the film table `"place": "cafe_ann"`. Everything that stands before a person is a layer of its own. The grey people are only in `places/looks`. `ledges` are tables, counters and sills. `high` says how many metres each of them is over the floor. Rain and snow fall by themselves. `NAME_VIEW.life0.webp` and so on are the phases of what lives, `NAME_VIEW.back.alive.png` is the layer without it. `marks` tells for each person where they stand in this painting: copy `stands` and `away` into the shot, `in_front_of` too if it is there, and `seen` (`looks`, `high`, `away`) into the chart of `scripts/stage`.

## What lives in it

You write nothing for this: a wide picture is never dead. Trees, grass, awnings, washing, curtains and water are painted in several phases, each one a new drawing, and the film machine plays them. One wind goes through the place. It is calm, and every few seconds a gust comes, which reaches first what stands on the side it comes from. A chimney smokes, a cup on a table steams, candles and a fire burn when the lamps are on, and the edge of the firelight moves. A clock has a second hand, birds cross an open sky, now and then a car passes where a street ends, and leaves run over the ground if the plan has `"leaves"`. Behind a face that speaks, trees, cloth, water and cars keep still.

- **Calmer or stronger:** `"wind": 0.2` in the plan or in a shot (0: no gust, 1: rough; usual 0.5, in a room 0.3). `"wind": {"from": "west", "force": 0.5}` in the plan also says from where. `"still": true` stops everything, for a held breath. In a storyboard both stand in `state`: `"state": {"wind": 0.2}`.
- **Somebody walks and the camera goes along:** `"goes": 7` in a view paints the place seven metres longer to the right (-7: to the left). `from` and `to` are the picture at the beginning of the way.
- **Your own thing** lives if you build it inside `with m.lives('bush', fork=0, top=1.2, r=0.6):`. It steams or smokes with `m.spot('steam', x, y, z)`. How each kind bends stands in `places_life.py`.
- **Look at a strip of twelve pictures.** Does one still see the person first? If not, give the shot less wind.

## What to look at

1. **`views` first.** Choose cameras there, when a change costs one line. Copy a guess that you like into `views`. All cameras of one talk stay on one side of the line between the two people.
2. **Every LOOK line.** Something covers a face, or it is restless behind a head. Move the camera, the mark or the thing. `"hide": ["lamppost"]` in a view is the last way out.
3. **The picture in `places/looks`, large.** Is one thing the lightest, and is it what the scene is about?
4. **Is it lived in?** Three things that only these people would have say more than ten that any room has.

## Limits

Cameras are level: no look from above or below. Things are plain furniture and houses. For a machine or a boat write a function `NAME(m, t, R)` in `places_things.py` and add the name to `ROOM` at its end. Doors, cars that stand and furniture do not move: a door that opens is a second plan (`"open": 60`). Signs carry pictures, never words.
