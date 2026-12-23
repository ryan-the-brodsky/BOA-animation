# The soft look: whole painted figures, and joints without seams

Read when a film should look painted on paper (soft cloth, one flat shadow, a brush line that swells and dries), or when somebody says "I can see where the parts meet". Program: `scripts/soft/`.

## When to take it

| | Ink look (`scripts/stage`) | Soft look (`scripts/soft`) |
|---|---|---|
| Picture | thin even lines, clear flat colour | paper grain, brush outline, warm light along shoulder and sleeve |
| Body | the 3D body, dressed and traced | trunk, shoulders, arms and trousers become ONE form before the first line is drawn. No part has an end that one could see |
| Clothes | all that `wardrobe.py` can sew, skirts too | shirt, blouse, pullover, tie, jacket, coat, uniform, trousers, shoes |
| Good for | many people, any view, action | talk, close and medium shots, people at a table |

Both take the same pose and the same `cast/NAME.json`. Choose one look for a film.

## The five commands

```
python3 scripts/soft/soft.py sheet OUT.jpg                    two people, and three joints before and after. Look at this first
python3 scripts/soft/soft.py draw cast/ANN.json POSE OUT.png  one person, 1920 x 1080. POSE: "stands, one hand on the hip", {"pose": "sit", ...} or a file
python3 scripts/soft/soft.py seams OUT.jpg                    only the three joints, large
python3 scripts/soft/soft.py time                             seconds and memory on this computer
python3 scripts/soft/selftest_soft.py                         20 checks, 15 to 20 seconds
```
`draw` also takes `--looks 20` (to which side of the picture), `--high`, `--away`, `--tall` (metres), `--light right`, `--face smile`, `--head plain` or `none`.

## In a scene

```python
import soft                                                   # scripts/soft on the path
b = soft.posed(look, pose, camera=dict(at=..., to=..., lens=...))    # the camera of your set, or looks= high= away= tall=
s, c = soft.sheet()                                           # or any skia canvas, or the Canvas of scripts/night
with soft.layer(c, 0, 0, 2):                                  # the drawing is 960 units wide, the picture 1920
    ann = soft.figure(c, b, look, head=soft.cast_head(b, look, 'smile'), late=('left', 'right'))
    soft.fill(c, 'M-20 415 L980 415 L980 560 L-20 560Z', '8a6242')     # your table
    ann.hand(c, 'left'); ann.hand(c, 'right')                 # now the hands lie on it
```
- **Head:** any function `head(c)`. `cast_head` takes the head of the cast file, `plain_head` is a short example to copy and make your own. For speech keep one `cast_head` as long as head and camera are still, and call `head.look(('calm', 'A'))` for each mouth or blink: 0.1 s instead of 2. The words are those of `FACE` and `EXPRESSIONS` in `scripts/stage/wardrobe.py`.
- **Hands** are those of the pose. `hands=dict(left=my_hand)` puts your own drawing on the wrist, False leaves it away.
- `ann.T.at((x, h))` gives any place on the chest, `ann.joints['left']` shoulder, elbow and wrist: for a badge, a strap, a glass.

## Closing the seams of anything you draw

```python
with soft.whole(c, 'skin') as c:                              # 'skin' or 'cloth'. "as c" is needed
    forearm(c); palm(c); thumb(c)                             # fills, outlines and shadows as you drew them before
cuff(c)                                                       # another surface, so outside
```
The fills of one colour become one form. One line runs round it, the ends inside are gone, a short crease stays where a thumb or an arm sits on at an angle, open lines run out in points, and the shadow is joined, cut to the form and painted once. One block is one surface. A forearm that passes before the chest with air between them is another surface: give it a block of its own. 
- The first opaque fill says which colour the surface has. If something else is painted first, name the surface: `bases=('e8b896',)`. Two colours named there become one surface. A part in any other colour is no surface: it stays whole, on top.
- `crease=0` takes the short lines away, `soft=.6` rounds the joints more, `w=` and `line=` set the outline.

It cannot repair a wrong drawing. Settle pose, grip and what lies in front first (`clean-up.md`).

## What it cannot do

- T-shirts, short sleeves, shorts, skirts, dresses: refused in plain words. Aprons, watches, stripes and things in the hand are left away, and `draw` says so. A coat ends at the hip like a long jacket.
- People seen from behind: refused. A full side view works, with little detail on the chest.
- Knees before the chest, and two people who hold each other: trousers are painted under the jacket, and everybody is one drawing.
- It cannot save an impossible pose. When `LOOK, a joint cannot do this` is printed, change the pose: arms then grow out of the chest. Forearms that cross before the body work. Hands tucked under the upper arms were not tried.
- Tried on single drawings, on twelve and on 24 drawings of a moving arm (`scripts/strobe.py` found no jumping paper and no pumping light). No walk and no whole shot has been printed in it. Print a short test first and watch it.

## Seconds and memory, one picture of 1920 x 1080 on an Apple M3

| Pose | Head from the cast file | Another face on it | Figure and paper | One `whole()` | Most memory |
|---|---|---|---|---|---|
| 0.4 to 0.6 s | 1.5 to 2.5 s | 0.01 to 0.15 s | 0.2 to 0.3 s | 0.2 s | 640 MB |

The larger numbers are from a busy computer. The first picture of each person takes 4 to 12 s, because the person is dressed then. 24 drawings of a moving arm, written to a film: 26 s with a held head, 118 s with the head made new each time.
`soft.c` compiles itself on first use. Without a compiler numpy draws the same picture: figure and paper 0.6 to 1.3 s, the first one 3 s, up to 710 MB.
