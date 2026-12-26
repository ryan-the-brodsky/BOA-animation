# Rooms and streets from a floor plan

`places.py` builds a place in metres from your floor plan and paints it for any camera, in the light, metres and horizon of the people of `scripts/stage`. It needs numpy, opencv-python, skia-python and, once, a C compiler.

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

x goes right and y away, from the near left corner. z goes up.

```
{"name": "cafe", "kind": "room", "size": [7.2, 5.4, 2.9], "hour": "afternoon", "outside": "street",
 "of": {"floor": "boards", "wall": "8fa39a"}, "walls": {"north": {"low": "wainscot"}},
 "things": [{"window": "west", "at": 3.4, "curtain": true}, {"door": "north", "at": 6.3},
            {"counter": [3.3, 3.7], "with": ["till", "cups"]}, {"shelf": "north", "at": 1.2, "holds": ["jars", "bread"]}],
 "people": {"ann": {"at": [3.0, 4.4], "faces": "ben"}, "ben": {"at": [3.7, 2.8], "faces": "ann"}},
 "views": {"wide": {"from": [3.6, -2.6], "to": [3.4, 3.2], "wide": 6.6}, "ann": {"from": [2.2, 2.2], "to": "ann", "wide": 2.4}}}
```

- **Walls** are north (far), south (near), east, west. A thing hangs on a wall or stands at it (`"at"`: metres along it), or stands free at `[x, y]` with a `"turn"`. Fronts look to the south.
- **People** are marks: `at`, and `faces`: a name, `south`, `north`, `east`, `west`, degrees, or a point `[x, y]`. `"posture": "sits"`. Every painting of the place knows them, so the storyboard can take their `stands` from it.
- **A camera** stands at `from`, looks to `to`, and sees `wide` metres at that distance. `high` is the eye, usually 1.35. Behind a wall it takes the wall away, with everything on it. `"goes": 7` paints seven metres more to the right (-7: left), for a camera that walks along.
- **`kind`** is `room`, `street` (`north` and `south` are rows of houses, `along` is its length) or `open` (`box`, and `beyond` for what closes the view; `"down": 14` makes it a roof above a town). `outside`, behind the windows: street, town, garden, trees, hills.
- **A quiet street:** `{"gap": 12, "with": "lawn"}` is open land, `"ends": {"east": "fields"}` lets the road run out of the town, `"blind": [0]` leaves out a house's first window, for a head before plain wall. Example: `assets/example-film/places/stop.plan.json`.
- **A take that draws its own bench:** put the bench into the plan and into `"hide"` of the view. Only its shadow is painted.
- **Names decide chance.** Another name gives other books and leaves.
- **Hours:** morning, noon, afternoon, sunset, evening, night, grey, rain, snow. The sun comes through the first window, or from `"light": {"from": "west", "high": 30}`.
- **Look:** `FILM/places/style.json` for the whole film, `"style": {...}` in a plan for one place.
  - `"drawing"`: `line` ink, thin, bold or none. `linedark` .66: how dark. `wobble` 1.3: how edges waver (0: ruler). `brush` 1: brush marks (0: even paint). `stones` 1: how much they differ. `joints` 1: lines between them, `lost` .35: how often they fade. `tones` 3: hard steps of shade (0: soft).
  - A flat cel look: `{"drawing": {"line": "thin", "brush": 0, "stones": 0.3, "joints": 0.4, "wobble": 0.4}}`.
  - `"hours"`: `shade_strength` and `lamp_strength` are how bright they are, `"sunny": false` takes the sun away, `sky` are its colours from the top down. A brighter evening: `{"hours": {"evening": {"shade_strength": 1.6, "lamp_strength": 1.2}}}`.
  - `"paint"`: one material: `{"paint": {"brick": {"col": "7a4a44"}}}`.

## What comes out

`NAME_VIEW.json` with one picture for each layer, ready for the film machine. Board: `"place": "cafe", "painting": "cafe_ann"`. Film table: `"place": "cafe_ann"`. Everything that stands before a person is a layer of its own. The grey people are only in `places/looks`. `ledges` are tables, counters and sills, `high` their metres over the floor. `marks` tells where each person stands: copy `stands` and `away` into the shot, `in_front_of` too if it is there, and `seen` (`looks`, `high`, `away`) into the chart of `scripts/stage`.

## What lives in it

You write nothing. Trees, grass, cloth and water are painted in phases, each a new drawing. Smoke, steam, fire, clocks, birds and far cars move too, leaves run if the plan has `"leaves": 0.5`. One wind, calm with a gust every few seconds, blows for all. Behind a face that speaks it keeps still.

- **Calmer or stronger:** `"wind"`, 0 to 1, in the plan or a shot (usual 0.5, in a room 0.3; a plan also takes `{"from": "west", "force": 0.5}`). `"still": true` stops it. In a storyboard: `"state": {"wind": 0.2}`.
- **Your own thing** lives inside `with m.lives('bush', fork=0, top=1.2, r=0.6):`, see `places_life.py`.

## What to look at

1. **`views` first.** Choose cameras there and copy what you like into `views`. All cameras of one talk stay on one side of the two people.
2. **Every LOOK line.** It covers a face, or is restless behind a head: move the camera, the mark or the thing. `"hide": ["lamppost"]` in a view comes last.
3. **The picture in `places/looks`, large.** Is the lightest thing what the scene is about?
4. **Is it lived in?** Three things only these people would have say more than ten from any room.

## Limits

Cameras are level. For a machine or a boat write a function `NAME(m, t, R)` in `places_things.py` and add the name to `ROOM` at its end. A door that opens is a second plan (`"open": 60`). Signs carry pictures, never words.
