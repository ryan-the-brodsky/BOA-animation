# The drawing kit of anime-elegant

Code that draws people in ink: heads in three views with speaking mouths, and posed people from head to foot, with necks, hands and two sets of clothes of about 1800. Stills are drawn with it as shown here; the [film machine](../film/README.md) calls the same code for every shot. No picture of anybody is in here, and no 3D picture is ever shown: the posable figure of the main plugin (`scripts/stage` of its `cel-animation` skill) only says where things are, the pen draws over it.

```
python3 demo.py heads.png             heads: a gentleman and a lady, three more mouths, and bare heads on one ruler
python3 demo_people.py people.png     a lady and a gentleman: three-quarter view, from behind, sitting, with a gesture; long gloves and a fan
```

`python3 ../rulers/look.py demo_people.py` asks the [rulers](../rulers/README.md) about any such file. Look at the two sheets before you read any code. The first pose of a person takes some seconds, afterwards it is remembered.

## A person is what is different

The lady and the gentleman have nobody's face. Somebody of your own begins as one of them, and says only what is different:

```python
from ladies import *                                  # the whole of cast/anna.py
HER = other(SHE, M=dict(mouth=(60, 190, 852)), lines=("194,656 222,670 262,670", "188,760 208,792 214,828"))
M, BASE, draw, posed, behind = person('anna', HER, dict(LADY, hair=['#8d8a88', '#625e60', '#454145', '#252228']), age=60, height=1.60)
```

That is her portrait, her neck, her body, her dress and her back. From the front she needs one line more, in `cast/anna_front.py`: `M, BASE, draw = person_front('anna')`. Places are thousandths of the head: 0 is the top of the hair, 1000 the chin. The first lines of `skull.py` say what each number is. Everything for which blind judges paid happens in there by itself: features that turn with the skull, an outline with brow, socket and cheekbone, hair in few large locks out of one parting, a jaw that runs out before the ear. `headcheck.py` asks every portrait of a film.

## A posed person is a pose, a palette and one call

```python
from figures import *

pose = {'pose': 'contrapposto', 'side': 'left', 'face': -28, 'head': dict(turn=-6),
        'left hand': dict(to=('own', .42, .16, 1.16), at='wrist', shape='relaxed', palm=(.05, -.62, .78), fingers=(.93, -.28, .22), elbow='down back'),
        'right hand': dict(to=('own', -.22, .06, .84), at='wrist', shape='relaxed', palm='in', fingers='down', elbow='down back')}
res = poses(dict(fingers=True, camera=dict(at=(0, -5.2, 1.0), to=(0, 0, .88), lens=50), light=dict(sun='left front', height=45), people=[dict(who='lady', **pose)]))
b, P = Body(res, 'lady'), Pal(ladies.LADY, 'room')
still([lambda c: lady(c, b, P, mouth='half')], 'her.png')
```

**[A whole person in the picture](standing.md)** says what each step was worth. The words of a pose are those of `Stage.md` in the main skill. `human.py` cures a pose that no person can take, or nobody takes, before anything is drawn. `human.LEFT` says what it could not cure.

## Clothes lie in layers

A cape, an apron, an open coat is drawn **over** a dress, and the dress goes on underneath it, from the shoulder to the floor. Paint the whole dress first, then lay the other garment on it. Never leave out what "nobody sees": the pose of the next shot shows it. One cape was painted without a dress under it, and in the film it floated above its skirt, with the wall between them. The gate of a film refuses that (`holes`); of a still nobody asks it.

## The files

| File | What it holds |
|---|---|
| `where.py` | the only file that knows a path: finds the main plugin and says its version, keeps finished poses |
| `pen.py`, `parts.py`, `whole.py` | the pen and its law for the line, with the measured cuts of the main plugin (`cutsafe.py`); units, palettes, eye, brow, nose; one skin is one shape |
| `face34.py`, `facefront.py`, `faceside.py`, `mouths.py`, `small.py` | the head in three views, the speaking mouths as one set; and the other drawing of all of them for a head under 90 points, which takes its place by itself |
| `skull.py` | **the head of a portrait and of a posed body**, built from the skull: `person`, `other`, locks of hair |
| `ladies.py`, `gentlemen.py` | a lady and a gentleman with nobody's face: `SHE` and `HE` are all their numbers |
| `people.py`, `stand.py`, `human.py`, `living.py` | bodies; the figure poses and this measures; no pose that a person cannot take. `living.py` is the time sheet of this style: few drawings, then rest. Only a film needs it |
| `body.py` | one person in one picture: joints, rings, shadows, where the head sits |
| `shade.py` | the light of a shot as one shape with a hard edge, on the wall and on the people. In a still: `with on_people(c, light, (0, 0), [b]):` round the figures |
| `labels.py` | every colour has a name, so a drawing can say itself what is skin, hair or cloth in it. The rulers for portraits and the gate of a film read this |
| `tube.py`, `throat.py` | the bare neck, on posed bodies and in portraits. Do not change it without `rulers/neckcheck.py` |
| `wear.py`, `sewn.py`, `skirt.py`, `dress.py` | gowns, bare and gloved arms, puffed sleeves that are sewn on, the quiet skirt of whoever stands, a skirt on somebody who sits |
| `coats.py`, `cravat.py` | a tail coat with waistcoat and breeches, and the neckcloth at its throat |
| `cloth.py` | a sleeve, a fold, an outline of cloth over a few points of a drawing in which nobody is posed: `Drawn`, `fold`, `hewn` |
| `behind.py`, `seat.py`, `floor.py` | people from behind, against the light; a chair; the shade under everybody who stands, which lays itself (`open=True` in a shot: open ground in the sun) |
| `streamer.py` | cloth that streams behind a run or in the wind: the ends of a sash, a hair ribbon, a sword knot, a pennant |
| `give.py`, `inked.py`, `handwork.py`, `grasp.py`, `grown.py`, `hands.py`, `fan.py` | how a hand gets to the end of an arm, and six ways to draw one |
| `figures.py` | whole people in the order in which their parts have to be painted. Begin here |

## What you should know about this code

- **It was written for a film and copied, not rewritten.** Lines are long, and the many comments say which fault a line cures.
- **The drawn hands** (`handwork.py`, `grasp.py`): their proportions were read off fourteen hands in television anime under a grid; to be drawn anew before this is offered to others. The first choice is always `inked`, the hand of the posed body itself.
- **The switches.** `BOA_LOOK=2` is the newest hand and the default. The names in `OLD` (`parts.py`) are parts that lost in blind rounds and stay off; `BOA_OLD=name,name` switches others off, to compare (`blades`: the finer hair instead of few large locks). We kept them, because a part that lost for one face may win for yours.
- **Heads look left.** Whoever looks right is posed with `Body(..., mirror=True)` and drawn inside `with mirrored(c)`.
- Front and side views are weaker than three-quarter: fewer stills to measure them on.
