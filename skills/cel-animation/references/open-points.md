# Open points

Read when you extend this plugin, or when a tool does something strange and you want to know whether that is known. Most of it was met by thirty agents who made one cartoon of five and a half minutes. Not every point was measured again. Whoever cures one takes its line away in the same commit.

Contents: [hands and arms](#hands-and-arms) · [charts](#charts) · [held things, and who is in front](#held-things-and-who-is-in-front) · [storyboards](#storyboards) · [the film machine](#the-film-machine) · [the cartoon look](#the-cartoon-look) · [faces](#faces) · [checks that are still missing](#checks-that-are-still-missing) · [what a drawing says about itself](#what-a-drawing-says-about-itself) · [many helpers](#many-helpers) · [self-tests that are red](#self-tests-that-are-red)

## Hands and arms

- `SHAPES` in `stage/pose.py` has no folded hands, and no hand with two or three raised fingers.
- Two hands that hold each other drift apart between two keys (`arm` in `stage/move.py`).
- Two hands on one thing: the left one is worked out first, the right one has to follow (`stage/pose.py`).
- A tool in two hands does not exist as a thing in a chart. Each hand looks for its own grip, and between two keys they leave the handle. Until then: lay out the path of the tool first, work out both hands from it on every drawing, and give the storyboard the same path.
- A straight arm can turn its elbow to the other side from one drawing to the next.
- `palm` or `fingers` beside `along` count for nothing, and nothing says so. A hand on a held thing can turn over between two drawings.
- `stage/types_sheet.py` shows nobody with the larger head of a film (`film_head`): it never sets `stage.SOLID`, as `chart.py` does.
- When a pose is brought nearer to what the joints allow, the first thing that goes is the elbow that the chart has given (`gentler` in `stage/limits.py`).
- `kneel` with tucked feet floats 14 cm above the floor. `sit` seen from the front reads as standing.

## Charts

- `chart.py check` passes poses that `make` refuses: only the body knows its joints. The gates `body`, `natural` and `movement` of the studio line ask it before anything is drawn (`references/line.md`).
- A gesture that touches nothing comes 2 to 4 pictures late (`free` in `chart.py`).
- `begins` takes over the end of a walk or of a path, not the end of a chart made of poses. It says so.
- `share` cannot steer the turn of a head alone.
- The small last step of a walk is missing in `lands`, or comes too early, so "feet of NAME" has no sound for it: a foot counts only if it was lifted more than 3 cm (`_landings()` in `chart.py`).
- A goal on the body of another person knows only the first pose of that person.
- The strip shows no held things, and it paints two people in the order of the chart. The film paints them in the order of the set-up.
- Nobody answers "which angles bring the hand to this place of the picture?". Wanted: `chart.py aim NAME PICTURE X Y`.
- There is no quick look without ink. Flat bodies in the paint order of the film showed us at once who covers whom.

## Held things, and who is in front

- `covers` is judged for every drawing alone, so it can jump. It does not find a thing that is below the edge of a counter, and two small strokes can stay where the sleeve is cut.
- `arms_over` counts for the whole shot.
- In a painting from a floor plan the metres decide whether a hand is over the table and which cup stands before the sleeve (`high()` and `nearer()` in `night/film.py`). In any other painting the height of the hand alone decides: somebody who comes up from behind a desk, hand above the edge and elbow still below it, gets the whole arm as a stump on the desk. Until then: three rows for one movement, the middle one with `"arms_over": []`.
- A held thing has the angle of the hand, never one of its own.
- A thing is held at one point, and its own file says which (`c.grip`). For a sheet of paper that was its lower edge, so it stood on the fist instead of being in it. Wanted: `"grip": [x, y]` in its row. Until then: a `path` beside `hand`.
- While a body turns, its far hand goes behind it, and what this hand holds stays in front for these pictures, held by nobody. The machine knows which hand is hidden. Until then: a row of its own for these pictures, with `path` and `behind`, without `hand`.
- A held sheet falls behind the counter as soon as the hand sinks below the edge, and the arms stay in front of it. `night.py check` does not name the drawing.
- `behind` and `in_front_of` count for nothing while a hand holds the thing (`arrange()` in `night/film.py` asks the holder first), and nothing says so.
- There is no word for "in front of this person". Only the order in the set-up decides.
- When `in_front_of` changes, nobody asks whether the figure still touches that layer. So somebody can step through a door frame.

## Storyboards

- `owed.py` knows six directions for a palm and for the fingers. A hand that is turned half way between two of them gets the side of the nearer one, and no reader's answer is compared with it yet.
- The ranking of the shots (`rank.py`) was made in another form for one film of 75 shots, with 304 looks beside finished films, and found a badly painted room at once. How well four looks agree among the shots of one film alone nobody has measured.
- `state` in the row of a shot replaces the whole state of the set-up, it does not add to it.
- `board.py check` follows the state of people over the cuts and into the next scene, never the state of a thing or a place (`over_the_cuts()` in `board.py`). A wheel that had lost its hubcap had it back two scenes later. Wanted: such a state holds for the whole film, until a storyboard says otherwise.
- A drawing that is shown as a mistake needs its name on the sheet, and no page says so. Cut out of its scene, a wrong handshake is a correct hand: two readers saw it large, and neither could say what was wrong. Wanted: a sentence in `systems/2-state.md`.
- One cannot try a row without changing the storyboard. Wanted: `board.py try SHOT PICTURES`.
- Two helpers cannot write into one storyboard at the same time: whoever saves last wins.
- `board.py film` measures the whole film in one process, nearly 1 GB for 57 shots. One process for each scene would do.

## The film machine

- `night.py sheet` and `alive` still hold a whole film in one program. The check did that too and passed 1 GB at the sixth large shot; it goes through `press.through` now (`night/press.py`), and these two can as well.
- After a repair of shared drawing code every strip counts as old, also where not one line has moved. Wanted: paint a few pictures of each with the code of now, compare them with the strip, and give the strip a new note where nothing is different. Until then: `--anyway` (`printing.md`).
- Whoever is drawn by your own code gets a head at rest, and it is thrown away for the one with the right face. Only for people with `lives` it is left out.
- `night.py alive` does not see the clip on a drawn screen: a shot in which only the clip moves counts as a still one.
- The music gives way to a whole line, not to each word (`gains()` in `night/sound.py`). `night/aftermix.py words` puts that right in the finished mix; the mix itself could do it.
- A smear comes from the distance alone. A hand that is raised calmly gets one too: `"smear": "off"`.
- A hand that stays nearer than about two palms to its own shoulder holds this shoulder back too (`Go.arm()` in `night/rubber.py`). The body stretches and the shoulder does not, so a splinter of cloth can look out above the sleeve.
- On a full disk Skia saves nothing and says nothing. `board.py marks` writes its sheets itself and names the reason. `swarm.py`, `chart.py`, `night/night.py`, `night/soundtest.py` and `soft/soft.py` still trust `.save()`, so a checker can be asked about a picture that is not there.

## The cartoon look

- A ring can still go off for some pictures while a hand turns, because every drawing is asked alone (`ring_at` in `toon/hands.py`). In one film with 37 shots of a ringed hand it happened 51 times, before 85. A drawing would have to know its neighbours.
- Sleeves cannot be pushed up.

## Faces

- Both lids move together. Nobody can open one eye alone.

## Checks that are still missing

Each of them was made by hand, or by eye, for one film. Most need no painting, only the bones of the finished takes, and a second or two for all of them.

- A held thing covers the face. For arms and hands there is `toon/handcheck.py`.
- `swarm.py new` paints its pictures anew. Wanted: the same pages out of a printed film, as `board.py marks FILM movie=FILM.mp4` has them.
- The hand has another shape than the thing it holds needs.
- A thing jumps when it goes from a hand to a path of its own.
- A flinch comes before or after the blow that causes it.
- An arm ends in the air beside its shoulder. `toon/one_piece.py` asks whether a person is one piece, not whether each arm begins at the trunk. One goal for an elbow, a third of a metre too far forward, had turned the arm over for two pictures.
- Two painted views of one place do not agree. In the wide one a sign hung on the right, in the near one on the left, because two people had painted them. The lettering of all views could be compared by its side.
- A figure's hand lies on the picture of a sheet that has to be read. A glove held a drawing exactly where the drawn sleeve ended, and looked like the hand of that arm. Every finger was right, so no check for hands said anything, and two readers could not see what was wrong with the drawing. Wanted: `board.py check` asks about it.

## What a drawing says about itself

A sleeve can be missing, hand and cuff float, and a check that measures where the drawing says its sleeve is passes it. A check may believe the finished picture only. These still believe a report:

| Check | Believes | What it would take |
|---|---|---|
| `limbs` | the points of `c.arm`. Since then also the paint between shoulder and wrist (`gap()` in `register.py`), but an arm before its own body has paint under it in any case | the paint of the arm by itself (`ownlimbs` has it) against that of the trunk |
| `limbs`, `visible`, `chance`, `patches` in a film with a machine of its own | its register | `"alone"` in the register, a picture of each person alone, is asked by `limbs`; the others could use it too |
| `handform` | the block `c.hand`: the paint of this hand, not whether an arm carries it | a way of paint of the same person from the hand to the trunk |
| `handflip`, the length of forearm and neck in `swarm.py` | reported joints | once for each take: does skin lie where the wrist is said to be? |
| `body`, `natural`, `movement`, `jump`, `path`, `swing`, `living`, `rotoscope`, `busy` | the bones of the take | `gap()` on the paint of the stage, once for each drawing. It asks the bones because it asks about bones; that the ink follows them nobody measures |
| `cloth` | paint, but only against the drawings beside it: a sleeve that is missing in all of them passes | the same |
| `world`, `itself`, `goeson`, `arrive` | the storyboard and the metres of its plan | a look at the print: `stillthere` for films made here too |
| `things_seen` | the box of a thing and not its paint | the masks of the register |
| `unfound` | `joints.json` against the register, two reports | a finder of people on the print |
| `ownlimbs` | that `c.arm`, `c.neck` and `lies` stand where the limb is painted; where an arm bends by more than 40 degrees it follows only the outer edge | the crook of the elbow |

`ownlimbs` measures drawings of your own only. The neck of the people of the stage from behind has no ruler, `unruled` waits for a sentence there. Hands of the stage between two sampled pictures are not looked at one by one: a hand that goes on by a third of a head is another moment, what lies between is not.

## Many helpers

- A question that needs a yes or a no gets lost in the last line of a long message. A finished repair lay unanswered for three hours. Wanted, in `team.md`: one file of open questions, and no film is called finished while a line in it is open.
- `wait_turn.py` has a place for every 3 GB of memory, but each program takes one, a print of 1.1 GB like a small test. A print and two self-tests ran at once, the swap file grew, and for a moment the disk was full: no program could even start. Wanted: it counts the memory of what is already running, and starts no test while a print holds a place.

## Self-tests that are red

- `selftest_motion.py`, seen on one Mac with OpenCV 5.1.0: two pictures of one shot are repaired, and other shots count as new too. There OpenCV writes the small film of the test about 1.8 grey levels darker everywhere, and that is more than the comparison allows.
