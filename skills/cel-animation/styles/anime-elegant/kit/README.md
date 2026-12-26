# The drawing kit of anime-elegant

Heads, in code: three views, six to eight mouths, brows, lids, hair, two finished gentlemen with the upper part of their coats. **No bodies, no hands, no clothes below the chest.** Those of our film hang on that film. Bodies come from the posed figure of this skill (`scripts/stage`).

```
python3 demo.py kit.png
```

draws a sheet: two people, four mouths, and six bare heads hung on the same ruler. Look at it before you read any code.

| File | What it holds |
|---|---|
| `pen.py` | the pen: rows of points, `!` for a corner, one stroke that swells and tapers. With `PAPER = True` a line keeps its measured width whatever the size of the head |
| `parts.py` | units, palettes with their shadow tones, eye, brow, nose, shadow on the neck |
| `face34.py`, `facefront.py`, `faceside.py` | the head in three views, each with a `MAN` and a `WOMAN` |
| `mouths.py` | the speaking mouths as one set: the open one is drawn first, shut and half come out of it |
| `locks.py` | hair as tufts with forked points, one connected shadow, few clusters of shine |
| `gentlemen.py` | a thin diplomat and an old general, as two people made from the same head |

## A person is a list of numbers

A head is a set of places in thousandths of its height: 0 is the top of the hair, 1000 the chin. `axis()` puts eyes, nose, mouth and chin on one line that turns with the head.

```python
import skia
import pen
from parts import Pal
from face34 import face34, axis, MAN
import gentlemen

person = axis(dict(MAN, mouth=(-54, 88, 866), fold=5.6), 'man', far=110)      # everybody else keeps the numbers of MAN
s = skia.Surface.MakeRasterN32Premul(960, 960); c = s.getCanvas(); c.clear(pen.col('#cfc6bb'))
c.translate(480, 440); c.scale(2, 2); pen.PAPER = True
face34(c, Pal(gentlemen.DIPLOMAT, 'salon'), person, open=.8, mouth='half', look=(.2, 0))
```

Start a new person from `gentlemen.py`: change the numbers, never the construction. Then ask `heads.py check` with twelve marks on your drawing, and look at it large.

## What you should know about this code

- **The switches.** `parts.py` holds two generations of the look. `BOA_LOOK=2` is the one we use, and `demo.py` sets it; the names in `OLD` are parts of the second generation that lost against the first in blind rounds and stay off. We kept them, because a part that lost for one face may win for yours.
- It was written fast, by several helpers, for one film. Lines are long, and comments speak of that film.
- The front and side views are weaker than three-quarter: fewer stills to measure them on.
- Heads look left. For the other way mirror the canvas and move the light with it.
