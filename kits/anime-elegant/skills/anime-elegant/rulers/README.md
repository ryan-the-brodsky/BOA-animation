# The rulers

Programs that look over the pen's shoulder while a picture is painted, measure what was really drawn, and refuse what no professional of this style draws. Every one of them exists because a person saw a fault that no program had found.

```
python3 look.py ../kit/demo_people.py                  everything at once; one line for each fault; ends with 1 if a ruler refuses
python3 look.py MINE.py "her name" --json out.json -v  one picture of your own file, the answer as JSON, and all numbers
python3 neckcheck.py MINE.py                           one ruler alone
python3 look.py proof                                  planted faults and four that were really drawn once must be refused, right drawings must pass; about a minute
```

`MINE.py` holds `PICTURES = {name: f}`, and `f(c)` paints one picture with the code of `../kit`. `kit/demo_people.py` is such a file.

| Ruler | What it asks | Why it exists |
|---|---|---|
| `neckcheck.py`, `neckruler.py` | width, foot and corner of a bare neck, no hump; and how its two lines run: the throat straight down from behind the chin, the nape only wider and never in again, no knee. `neckcheck.py men`: how far a man's nape stands behind the chin | necks that bulge at the back |
| `limbcheck.py`, `limbruler.py` | how wide an arm is at four places, no steps and humps, an elbow with a corner, no arm that begins with a cut in the middle of the gown | arms like ribbons |
| `shouldercheck.py` | a sleeve begins at the strap and rises from the line of the shoulder; a coat has one line from the collar into the arm, with a corner | sleeves that look tacked on |
| `handside.py` | palm or back, thumb on the right side, pointing where the posed hand points | hands that looked wrong, and nobody could say why |
| `seamcheck.py` | lines across a limb, steps, double outlines, gaps between line and paint, a bite out of the line at a wrist, holes, one looks through somebody | joints that show that they were put together |
| `would.py` | does anybody hold an arm like that? Asked of 55,000 recorded moments of real people | an elbow that points where nobody carries it, although the joint allows it |
| `facefree.py` | nobody's arm lies across the face of somebody else | a sleeve before a lady's mouth, passed by all others |
| `look.py` | draws each picture once and asks all of them, and the joints of the posable figure | |

**Where the ranges come from.** 17 necks, 9 arms, 9 puffed sleeves and 19 coat shoulders of real frames, traced by hand under a grid. The traced lines are not in here, only what they allow: `../outlines.json`. Necks and arms are measured with `scripts/stylekit/outlines.py` of the main plugin; what stands here is only what a painted neck or arm needs besides. With so few frames every seventh new real neck would lie outside, too. So a ruler refuses only what lies a quarter of the range beyond its end; what is nearer it calls `near`.

**What they cannot.**

- They ask only what was painted with the shared functions of `../kit`. Everything else is NOT ASKED, never "fine".
- `handside.py` asks hands that come from a sheet (`handwork.py`, `grasp.py`). Hands inked from their own joints cannot be on the wrong side.
- A figure from head to foot hides small faults from `seamcheck.py`. Ask an arm nearer, as its proof does. A fold that curls round is only found where no other fold crosses it.
- `would.py` does not ask an arm that is nearly straight, or one that nobody was recorded with.
- They go over pictures. Movement is asked by `scripts/stylekit/stylekit.py film` of the main plugin.
- None of them knows whether it is a good drawing. Look at it large.
