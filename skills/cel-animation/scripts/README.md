# The programs

What is known to be missing or wrong: `references/open-points.md`.

**Once:** `python3 scripts/start.py machine setup FILM` makes `FILM/.venv` with a Python that is not too new and the packages `numpy`, `scipy`, `skia-python`, `opencv-python-headless`. After that it does not matter with which Python you call a program: it looks for that folder beside the files you name and where you stand, and goes on with it. `start.py machine` says whether everything is here, also `ffmpeg` with `ffprobe` (or their places in the variables `FFMPEG` and `FFPROBE`).

**Memory:** on a Mac every program here starts itself again once with `MallocLargeCache=0`, otherwise the system keeps every large picture it has let go, and drawing grows above 1 GB. For your own scripts that draw: `MallocLargeCache=0 python3 …`.

## The chain: they make the film

| Command | One line |
|---|---|
| `start.py film FOLDER "Title"`, `where FOLDER` | Begins a film; says what it has and what comes next. It also writes `FOLDER/cel`, the short way to every program here: `FOLDER/cel chart test …`, `cel board check FOLDER`, `cel night sheet FOLDER` |
| `mode.py FILM [sketch, normal, high-res]` | How good the film must be now: which helpers, how much swarm and critics, how wide the print, what may still change. Table: `assets/modes.json`. Page: `references/modes.md` |
| `highres.py begin FILM`, `plan`, `pair`, `judge`, `keep`, `report` | A second pass over an approved film, in a copy beside it. Old and new are judged blind, the loser is kept, and checksums prove that the film was not touched. Its test, with the modes and the clock: `selftest_modes.py`, about a minute |
| `wait_turn.py [--job=SHOT] [--nap] PROGRAM ...` | Waits for a free place on the computer, then runs the program. In front of everything that draws or prints when more than one helper is at work. With `--job` it says how many of the 45 minutes for a shot are used. One place for every 3 GB of memory, and one thread for each program when the computer is full. It says how many are before it; `STAGE_FIRST=1` goes before most, `STAGE_LAST=1` after all. With `--nap` a long test sleeps while somebody else wants its place. All copies of this skill on a computer stand in one line. A program that loads `toon.pen` waits by itself. Test: `stage/test_turn.py` |
| `board.py new SCENE FILM`, `check FILE …`, `plan FILE`, `set FILM CHANGES.json` | The storyboard of a scene: an empty form, the rules of cutting, of staging (nobody stands in a row) and of continuity, the scene as a text to read aloud. `check FILM` looks at all scenes and counts what the drawings will cost, `check FILM 3-market` at one scene. `set`: a list of changes for finished storyboards, each with the value that stood there, so that two people can repair one scene. `systems/1-cut.md`, `systems/2-state.md` |
| `board.py marks FILM [PLACE …] [movie=FILM.mp4]` | What broke stays broken: all shots of one place side by side, with what has to be seen under each, for one look and one question to a reader. `check` compares the marks with names of drawings, states and paintings. `systems/2-state.md` |
| `owed.py FILM [SCENE …]` | What the storyboard still owes to whoever draws: the one place that gets the drawing, what pulls the folds and what stays empty (`detail.py` defines it, for the kits too), for whom a hand moves, hands, key poses, necks, models of old hair styles, light, floor plans, the people of a crowd. Says for every hand which side of it one sees. The gates of the plan ask it by themselves, and `line.py` writes it into the orders. Test: `selftest_owed.py` |
| `board.py film FILM` | All storyboards become the table of the film, `film.json`, and are compared with what is really drawn. If a storyboard is newer than the table, the film machine says so |
| `boardtime.py words FILE`, `fit FILE`, `gap`, `drop`, `stretch FILE …`, `resolve SOURCE FILE`, `moves FILM ROWS.json OUT.md` | The time of a finished storyboard changes: the recordings are there, a shot goes or comes. Moves everything in it at once, puts gestures on spoken words, and writes the list of movements for those who draw. Its test: `selftest_boardtime.py`, two seconds |
| `expressions.py check FILM`, `put FILM`, `line FILM 3.5`, `words FILM`, `lips FILM` | All faces of a film in one place, on their words. Puts them into the storyboards, again after every rebuild. `lips` holds the mouths against the recordings (`references/voices.md`). Test: `selftest_expressions.py`, four seconds |
| `chart.py kinds`, `new KIND NAME WHO FILM`, `check FILE`, `sheet FILE` | The timing chart of a movement, or of several in a row (`set_down+24+reach_take`). Hands are sent to things by name (`stage/spots.py`). Limits: `chart-limits.csv`, usual lengths and spacing: `movement-table.csv`. `systems/4-movement.md` |
| `bend.py` | Called by `chart.py` for the kind `bend`: a small movement out of a finished drawing, in a second (`references/chart-words.md`) |
| `chart.py test FILE …` | The line test: a grey figure, strip and clip, in seconds |
| `chart.py make FILE …` | The real drawings with clothes, hair, shade and ink. 3 to 4 seconds for each on a free computer. Finished ones are kept |
| `chart.py take FILE …` | The take alone, without strip and clip. The strip is for looking, the film needs only the bones: whoever is drawn by your own code is not painted for it, 48 drawings in 4 seconds instead of 3 minutes |
| `story.py desk FILM [SCENE …]`, `page FILM`, `say FILM SHOT good "WORDS"`, `decided FILM` | The story as cards for a person who wants to decide: a picture of each shot, what happens, who speaks, why we look there. What they want otherwise goes to the planner with the next round (gate `client`). `references/plan-proof.md` |
| `desk.py` | No command of its own: the page on this computer that `story.py` and `proof.py` open. It saves every answer at once, and only this computer can reach it |
| `proof.py film FILE …`, `use FILE PLAN` | Does the plan of a movement work? The grey body moves only on the planned drawings, beside the same movement on fewer and on more: one film and the numbers, about ten seconds each, nothing is drawn. `use` takes a better plan into the chart. `references/plan-proof.md` |
| `proof.py desk FILM`, `page FILM`, `decided FILM` | For a person who wants to decide before anything is drawn: a page on this computer with all movements, the worst first. Answers are saved at once and come back as orders |
| `proof.py ask FILM [--send]` | Without a person: a model that can watch a film judges every plan blind (`critics.json`) |
| `chart.py large FILE [PICTURE …]` | A drawing as on a desk: person, head, both hands. Before anybody says that it is good |
| `living.py FILM [SHOT or TAKE …]`, `TABLE.csv`, `CLIP.mp4` | Everybody beside recordings of real people: too little, like people, too much, and what to change in the chart. A film of this skill from its joints, any table of joints, and on a Mac any movie. With `spring()`, `calm()`, `budget()` for your own drawing code. Page: `references/living.md`. Its test, a minute: `selftest_living.py` |
| `movement.py FILM FIRST LAST head=PIXELS [chart= from= strip=]` | After the print: is this movement drawn, or only pushed? Does it lie where the chart says? It finds suspects, it does not judge |
| `places/places.py shelf`, `new NAME LIKE FILM`, `plan`, `views`, `paint NAME VIEW FILM [HOUR]`, `words` | Rooms and streets from a floor plan in metres, painted for every camera. Page: `places/Places.md`. Its test: `selftest_places.py` |
| `night/night.py moves FILM` | Measures every movement of the printed film with `movement.py` and lays out the strips of the doubtful ones |
| `night/night.py sheet`, `frame`, `clip`, `check`, `print`, `gate` | The film machine, below and in `night/Night.md` |
| `night/soundkit.py list [NAME]`, `film FILM`, `write OUT.wav WORDS`, `tape OUT.wav`, `sheet OUT.png`, `test` | Noises, rooms and music made by code: their names, the sound of a film without a print, one sound as a file, everything once for a listener, pictures of them, the self test |
| `selftest_alive.py` | People who talk and listen (`"lives"`, `night/alive.py`): measures the example shot of two people, and plants cut-out figures. About a minute |
| `recordings.py measure SOUND …`, `measure SHEET`, `cut SHEET [LINE …]`, `reel SHEET FOLDER`, `heard SHEET FOLDER` | Recorded lines, from the take to the film: how each take is said in numbers, beside the ones the client liked; every line cut out, equally loud, with the time of each word; one file for each scene to listen to; a transcript against the text. `references/voices.md` |
| `night/megaphone.py IN.wav OUT.wav [--how cone, electric, telephone, radio, wall] [--much .55] [--room .28] [--echo .8]` | A recorded line through something, as loud as before |
| `night/orchestra.py tune` | Only after a player of the cartoon orchestra was changed: measures anew how loud each of them is |
| `night/players.py fit FILM [CUE ...]`, `play MOOD or CUE.py OUT.wav`, `midi MOOD or CUE.py OUT.mid`, `fonts` | Real instruments: the film's own music (`FILM/sounds/cues`) is played out of a sound font, cut to the storyboard; or its notes go on as a MIDI file |
| `night/aftermix.py words FILM MIX.wav [NEW.wav] [leave=A-B]`, `scene FILM MIX.wav FIRST STOP NEW.wav`, `changed FILM TABLE.json`, `drawings FILM [SHOT ...]`, `test` | After the mix, without mixing everything again: how far every single word stands over the rest, and a mix in which the rest goes down under the soft ones; one scene mixed again and set in; whether anything that sounds has changed; every noise beside the drawing it falls on |
| `selftest_drawing.py` | The gates for one drawing of one person (`gates/doing.py`, `seam.py`, `cuff.py`, `twolegs.py`, `feeling.py`, `samelook.py`, `tracedlook.py`): plants faults, makes the cards of the example film. No checkers, no tokens |
| `selftest_hands.py [OUT.jpg]` | Draws the hand at rest from eight sides for three bodies and counts tips that run into a spike and fingers that stand alone. After every change of the hands |
| `selftest_boards.py [draw]` | Plants faults in storyboards and charts, and proves that they are found. With `draw` it also draws a movement |
| `selftest_motion.py` | Plants jumps, machine-like ways, swivelling shoulders, sliding feet and too much movement at once into takes, and proves that the gates of the station motion find them. It also makes the exam cards of `shelf` and `meal`. Half a minute |
| `selftest_who.py` | Reads the printed example film as if nobody knew it, with a played checker: boxes, finding people again, their names, cards, the swarm |

## The checks: they look at any film

These read only finished pictures and sound, so it does not matter which program drew the film.

**SOURCE** is a movie, or a folder of numbered pictures. Movies count from frame 0. Folders use the numbers in the file names.
**How to read an answer.** The first word says it all: `OK` (nothing found, ends with 0), `LOOK` (somebody has to look, ends with 1), `CANNOT RUN` (nothing was checked, ends with 2). The line `This cannot tell` is part of the answer. Pass it on.

| Command | One line |
|---|---|
| `filmcheck.py all SOURCE OUTDIR` | For a clip you see for the first time, up to 5 minutes: every check but `focus` once, the pictures, and a form to fill in: every cut, every hand, every movement |
| `filmcheck.py sheet SOURCE OUT.jpg FRAMES` | Pictures side by side, each with its exact frame number. Use this most |
| `filmcheck.py drawings SOURCE [SHOTS.csv] OUT.jpg [from= to= least=1 only=]` | Every new drawing once, in order, with the time it stays. For reading a movement like a text. `only=changed.csv` shows nothing but what `changed` has found |
| `filmcheck.py pops SOURCE [SHOTS.csv] OUT.csv OUT.jpg` | Things that are there for one or two drawings and then gone, the most surprising first |
| `filmcheck.py steps SOURCE [SHOTS.csv] OUT.csv OUT.jpg [from= to= old=]` | Things that stood still and are gone, suddenly there, somewhere else, or mirrored, from one drawing to the next, and stay like that |
| `filmcheck.py slides SOURCE [SHOTS.csv] OUT.csv OUT.jpg [top=12]` | Things that travel across the picture as one unchanged drawing. A car may do that. A person may not |
| `filmcheck.py stiff SOURCE [SHOTS.csv] OUT.csv OUT.jpg [top=12 from= to=]` | People who glide, rise, sink or come towards us as ONE stiff piece while only the mouth or the legs move. The most important check for figures. About 9 seconds for 300 pictures |
| `filmcheck.py life SOURCE [SHOTS.csv] OUT.jpg [w=480 cols=4 rows=5]` | One picture for each shot: in colour what changes in it, dark and grey what never does. Look for people in the grey |
| `filmcheck.py shots SOURCE OUT.csv` | Finds the cuts |
| `filmcheck.py joins SOURCE SHOTS.csv OUT.jpg` | Last and first picture round every cut |
| `filmcheck.py movie FILE [frames= size= loud= peak= …]` | Is the finished file whole, and what it should be? |
| `filmcheck.py blind SOURCE OUTDIR FRAMES` | Pictures for a reader who must know nothing, and a key that is kept away from them |
| `filmcheck.py first SOURCE OUTDIR [words=FILE about=TEXT ask=MINE.txt]` | A rough scene for somebody who has never seen it: pages with two pictures a second and the words under them, a page of questions, and a key that you fill in before (`references/checking.md`, "The first viewer") |
| `captions.py FILM OUT.srt [--shots A B] [--names]` | What is said in a film of the film machine, as captions that break where the sentence breathes. `OUT.vtt` for web pages, `OUT.csv` word by word for `filmcheck.py first`. Test: `selftest_captions.py`, one second |
| `filmcheck.py flicker SOURCE [SHOTS.csv]` | Dangerous flashes, light that goes up and down, lines that tremble |
| `filmcheck.py focus SOURCE [SHOTS.csv] OUT.csv OUT.jpg [box= from= to=]` | A part of the picture that turns soft, or sharp, for some pictures and comes back although nothing moves there: a layer that is shown from two different copies. On a sheet that is made smaller one does not see it. For the finished print. About a minute for each minute of film, so `all` leaves it out |
| `filmcheck.py holds SOURCE [SHOTS.csv] [min=2]` | Long stretches in which nothing moves |
| `flashtest.py FILM [FILM ...]` | Flashes that can harm people with photosensitive epilepsy: more than three a second over a quarter of the picture. For every film with blows, lightning or alarms |
| `filmstats.py FILM --name X --out FOLDER [--sheet]` | Cuts, camera, drawings and steps of any film in 37 numbers, beside seven professional films. A range is no target, but somebody must know why a number lies outside it. Look at the sheet: flashes and whip pans are sometimes taken for cuts |
| `line.py round FILM free station=scene` | The same measurements for any film, but by shot and cut, with the picture: what stands still, too few drawings (both by the numbers of the film's style, if about.json names one), too much at once, cuts to nearly the same picture, pushed pieces, stray and black pictures, flashes, and the fewest shots that must change until the film is in the range (`gates/printed.py`, `gates/measured.py`; before printing `gates/asked.py`). A minute of film takes half a minute to a minute the first time, on half of the processors; after that only the shots that are new. `gates/measured.py FILM` measures alone and tells the time. Its test: `selftest_late.py` |
| `rank.py FILM`, `make`, `run` | Which shots are the weakest? One picture of each in blind pairs, the best of an earlier film as the measure. A round makes it by itself after the print. Page: `references/line.md`. Test: `selftest_rank.py` |
| `viewers.py make FILM`, `run`, `list` | Viewers with fresh eyes and no list say what threw them out of the story: the last look before the client, the first at somebody else's film. About 180,000 tokens for each two to three minutes. `make FILM faces`: one reader for each person, who sees only this face through the film; about 120,000 tokens for 22 minutes. Page: `references/line.md`. Test: `selftest_viewers.py`, half a minute, no tokens |
| `strobe.py FILM [sheet=OUT.jpg]` | Two faults that no single picture shows: light that pumps in one part of the room, and paper whose grain jumps behind people who stand still. Quick, so run it on every print |
| `filmcheck.py accents SOUND [LINES.csv] [OUT.csv] [fps=24 from= to=]` | The frames on which the voices are loudest, line by line. For the drawing that has to land on a word |
| `filmcheck.py same FILE PART PART …` | Does the film show the parts it was made from, in order, none missing? |
| `filmcheck.py changed OLD NEW [SHOTS.csv] OUT.csv OUT.jpg [from= to=]` | Two versions of one film: which shots look different, on how many pictures, and old and new side by side. `near=yes` for one shot after a repair: every picture that differs, the box, and the largest changes cut out. What was not ordered is seen there |
| `filmcheck.py pair A B OUT.jpg FRAMES [offset=0]` | Two films at the same frames, A above B |
| `reading.py CLIP.mp4 [more] --out FOLDER [--shots CSV --first N --story FILE]` | Everything two readers of a hand-in need: nine drawings, one drawing enlarged and the three largest steps of each shot, and two pages to hand out. 2 to 3 seconds for each scene. Its test: `selftest_reading.py` |
| `reading.py critics init`, `check`, `plan`, `run`, `report` | Critics of several makers within a budget, a second look that tries to refute, and what happens when a quota is empty. `exam` and `mark` try a model on 15 pictures. Page: `references/critics.md`. Its test calls no model: `selftest_critics.py` |
| `who.py make FILM`, `run`, `read`, `names FILM`, `show FILM OUT.jpg`, `swarm FILM` | Any film: a checker reads the box, the head and the clothes of everybody off a ruler, one picture a shot; a program follows them from there. `names` asks who is who. Then every question about people, and the swarm, can look at it |
| `swarm.py film FILM [SHOT …]`, `run FILM`, `judge FILM` | Every arm, hand and neck of every person, cut out and shown to small checkers who did not draw them; they answer with letters, the program judges. Levels `light`, `normal`, `full`, `off`, and a limit in tokens; it says the cost first. It also looks where an arm comes into the picture, where it goes out, and in the middle of its movements. `only=neck` asks about one kind alone, `again` asks once more. The necks go to a stronger reader who compares them with eight drawings (`assets/neck-examples.jpg`, drawn by `neck_examples.py`). For other films: `new` (with `between` it finds the pictures itself), `points`, `make`. Page: `references/joint-swarm.md`. `judge` also measures the length and width of every neck it knows. Its test calls no model: `selftest_swarm.py` |
| `faults.py before "ACTION", `find "WHAT YOU SEE"`, `show NAME`, `ask GROUP …` | The library of faults, a few lines at a time. `exam` and `mark` test how good a reader is, `add` takes your own case with its picture. Its own test: `selftest_faults.py`, a minute; it also measures the arms and legs in the good half of every picture (`assets/faults/draw/plates.py measure`) |
| `stage/stage.py SCENE.py --out FOLDER` | True human bodies in the room of the shot, posed by aims: joints, outlines, shadow, warnings. Page: `stage/Stage.md`. Tests: `stage/test_fast.py`, `stage/test_body.py`, `stage/test_necks.py` (the necks of `stage/necks.py`; `necks.py sheet OUT.jpg` shows them from eight sides) |
| `night/night.py sheet FILM [SHOT]`, `frame FILM SHOT FRAME`, `clip FILM SHOT [LAST]` | The film machine: one table of shots (`film.json`) becomes pictures. What is not drawn yet gets a grey stand-in. Page: `night/Night.md`. A finished example: `assets/example-film` |
| `limited.py check MOVIE FILM`, `shots FILM [SHOT ...]`, `plan FILM`, `rules STYLE` | Only for a film whose style has measured its own movement: does it move like that, or does it glide? An exposure sheet of every shot, what is refused, what to do. Asked by `board.py`, `chart.py`, the joining and the hook. Page: `references/limited.md`. Its test: `selftest_limited.py`, a quarter of a minute |
| `night/night.py alive FILM [SHOT ...]` | Before printing: new drawings a second and how long nothing moves, for every shot and the film, beside professional films and the heat of the scene (`heat.py`: quiet, talk, tense, wild; also `filmstats.py --heat`, `movement.py heat=`). It names everybody who is seen for longer than two seconds with fewer than 8 new drawings a second of their own; `"lives": true` helps (`night/alive.py`) |
| `night/night.py check FILM [SHOT ...]` | Before printing: a face cut by the frame, a wrong size, something that hovers, grows out of a head or vanishes at a cut, nearly the same picture after a cut, a movement that is cut off, with shot and picture number |
| `night/night.py hear FILM` | Mixes the sound and measures it: pauses that are dead silence, blows beside the voices, voices without distance, movements that nobody hears. Page: `references/sound.md`. Its test: `selftest_sound.py`, half a minute |
| `outside.py FILM.mp4 [SHOTS.csv]`, `ab A.mp4 B.mp4`, `ask FOLDER [--send]`, `page FOLDER` | A viewer who knows nothing and can hear: pieces of half a minute with their prompts, two versions in both orders, the answers on one page. Sends nothing without `--send`. Page: `references/outside-viewer.md`. Its test asks no model: `selftest_outside.py` |
| `ears.py`, `selftest_ears.py` | What a program hears in a recording: loudness, whisper, echo, peaks that are cut off, speed, pitch, whose voice it is. The gates `voice`, `words`, `heard`, `music`, `mix`, `outsider` and the questions `speaks`, `stands_where`, `wants`, `clearer` use it. The self test plants their faults, about two minutes |
| `night/night.py print FILM [SHOT ...]`, `join FILM [--sound FILE.wav]` | Prints the shots that have changed and says why, each in a program of its own (`--hands 2`: two at once), and waits by itself while disk or memory are nearly full. Joins them with the sound, refuses what is missing, half written or too short, and keeps the film of before until the new one is counted. Then it puts every cut on a sheet beside the film and makes the page for the client. `--why` only says what is old. Its test: `selftest_press.py`, under two minutes |
| `night/night.py gate FILM NAME`, `faces`, `yes`, `no FILM NAME "why"` | A held drawing whose face acts: 21 faces on one sheet and the faults that can be measured. Then somebody looks and answers; a yes against a measured fault needs its reason. The test of the whole machine: `selftest_night.py`, under a minute |
| `natural.py list`, `show GESTURE`, `find "words"`, `POSE.json [--as GESTURE] [--picture OUT.jpg]` | How recorded people make a gesture, and whether anybody would stand like a given pose. Names the hand that scoops before the belly (`scoop.py`; `chart.py` asks the same of a movement). Not a picture check: it reads joints in space. `references/natural-poses.md` |
| `screening.py desk FILM`, `calls`, `notes`, `answer FILM ID done "WORDS"`; `MASTER OUTDIR FILM.json` for any film | The page on which the client watches the film and writes what is wrong, for a phone and a desk. The film machine makes it after every whole print. Below: "The screening page". Its test: `selftest_screening.py`, a minute and a half |
| `line.py verdict FILM GATE KEY yes`, `worth FILM [FILM2 …]` | Was a claim right, and which check is worth its tokens (`worth.py`)? Page: `references/line.md`. Its test calls no model: `selftest_worth.py`, a few seconds |
| `night/worn.py` | What somebody wears on the head: glasses pushed up into the hair, a hat, a flower. A place on the head is written like a hand, `"rose hair"`; the head turns and tilts it. A pair of glasses to copy: `assets/kit/worn-glasses.py` |
| `gates/ownlimbs.py` (nobody calls it) | Neck and arms of somebody whom a file of the film draws, measured on the paint: steps, hooks, second outlines, which lies in front, the neck also from behind, what is gone between two poses, colours that change with the head. Test: `selftest_ownlimbs.py`, a minute: every fault planted once, beside it the same drawn well |
| `sharp.py` (nobody calls it) | How sharp the eyes are that judge a film: `swarm.py` and `cards.py` lay one picture twice and a few planted faults into every larger round, and `line.py` says three numbers together: confirmed faults per 100, planted faults found, people nobody was asked about |
| `register.py FILM [SHOT ...]` | What is in each shot, by name: who and what, who draws it, where it stands in metres, how much of it one sees, how large, for how long, whose arms are not told. The gates `visible`, `world`, `itself`, `chance`, `patches`, `limbs` (`gates/registered.py`) and `handform` take their list from it. Page: `systems/0-elements.md` |
| `evals.py try`, `table`, `selftest_evals.py` | Every kind of fault of a real film, put into the example film once (`attempts.py`), and beside it the same told properly: the first has to be stopped, the second has to pass. A minute and a half, no checker is asked. `table`: what can go wrong with what (`assets/elements.json`), how often it did, who stops it. The test repeats a few and takes gates away: then the faults have to get through |
| `line.py hints FILM` | The hints that nobody has answered, as a table to fill in. A film is not finished before |
| `guard.py log FILM` | The hooks of the plugin call this program by themselves: they keep the order draw, measure, let others look, repair, look again, print. `log` counts how often it has spoken and was right. `references/guard.md` |
| `selftest.py`, `selftest_measure.py` | Test the tools themselves, a minute and ten seconds |
| `soft/soft.py sheet OUT.jpg`, `draw cast/ANN.json POSE OUT.png`, `seams OUT.jpg`, `time` | The seam pass and the soft renderer: joints that become one shape, whole figures as if painted on paper (`references/soft-renderer.md`) |
| `soft/selftest_soft.py` | 20 checks of both, 20 seconds |
| `toon/toon.py sheet OUT.png bench`, `letters`, `gouache`, `cloth`, `brush`, `hands`, `figure`, `FILM NAME`, `FILM NAME faces` | The cartoon look, drawn by your own code with a brush. `FILM NAME`: your own person in every pose, or the head with every face. `bench`: seventeen poses of the stage to try a figure on; `toon/rig.py` gives their joints as points of the picture, `toon/make_bench.py` makes more of them out of the words of a chart, `toon/sheet.py` lays drawings side by side. `letters`: every letter of `toon/letters.py`, for signs, notes and titles. `gouache`: every tool of `toon/gouache.py`, for painted places. `cloth`: `toon/cloth.py`, more of them: curtains, strips of paper, grain, chalk, dust in a beam of light. `brush`: every stroke of `toon/brush.py`, for what people hold, use or push. `hands`: `toon/hands.py`, three fingers and a thumb out of the finger joints, bare or in a glove, open or round a thing. `figure`: a plain person made with `toon/figure.py`: limbs, trunk, folds, and lines that stop behind something nearer |
| `toon/screen.py --film FILM --shot 12 CLIP.mp4 --look tv` | A real film file on a drawn screen: television, cinema, monitor, a print on a wall. The camera may move, and what stands before the screen stays before it. `--stills 0,40 SHEET.png` only looks. In a storyboard: the word `clip` of a shot. Page: `toon/Toon.md` |
| `toon/selftest_screen.py [PART …]` | Does it lie exactly on the screen, keep its colours, begin and end where it was told? `corners` alone takes 15 seconds, everything two to four minutes |
| `toon/thingsheet.py FILM --used [NAME …]`, `FILM hat 'sign:{"text": "NO"}'` | Before printing: every thing in every state the storyboards ask for, once, in ink on one sheet, some tenths of a second each. Names a state that cannot be drawn, a word of `state` that the drawing never reads (with the shot), a thing that changes its size because it is higher in the state a row begins with, and slow ones. Test: `toon/selftest_thingsheet.py` |
| `toon/selftest_toon.py [PART …]` | Every module of it alone, or some of them: `selftest_toon.py rig sheet`. Together under a minute |
| `toon/selftest_hands.py` | The hands alone: thumbs, grips, what lies in front of what. Half a minute |
| `toon/one_piece.py FILM ANN [TAKE …] [--show OUT.png]` | Is a person whom your code draws in one piece, in every drawing of every take? Torn clothes, holes, an outline that breaks off, lines in the air, arms that run through the large head. Half a second for a drawing; `--bones` asks only for the arms, without painting, a thousand drawings in forty seconds |
| `toon/handcheck.py FILM [TAKE …] [--numbers]` | Are the hands of such a person right in the finished takes? A palm that turns over and back, a hand or an elbow that leaps for one drawing, a wrist bent too far, a forearm that points at us, two arms that change places, a hand on the nose. From the bones, without painting, half a second for a take. A finding is a question |
| `selftest_proof.py [KEEPDIR]` | The proof of a plan: a thin plan is named and a better one helps, whoever stands has a foot on his shadow, the desk saves and refuses, the viewer is asked blind. A minute |
| `selftest_desk.py [KEEPDIR]` | The cards of the story: they show what happens, the desk saves and refuses, "Change it" reaches the planner and is gone when the storyboard was changed. Half a minute |
| `selftest_by.py [--keep FOLDER]` | People whom a file of the film draws (`"by"` in the cast file, `toon/Toon.md`): the same figure in a chart, a bend, the film machine, the storyboard and the swarm. A minute |
| `selftest_rubber.py [--keep FOLDER]` | Squash and stretch, the head that comes late, smears (`"rubber"` in the cast file, `night/rubber.py`, `toon/Toon.md`): volume, feet, holds, the thing in the hand, the same twice, and that without the word not one byte changes. Two minutes |
| `selftest_puffs.py` | Dust, bits and gust painted with the brush in a painted film (`night/puffs.py`): which films get it, the same twice, it ends softly, it sits on its surface, paper blows out of a door. Ten seconds |
| `lookcheck.py line`, `tones`, `share PICTURE …`, `compare OURS STILL …` | How a picture is drawn, in numbers: width of the pen at 1920, step from light to shadow, share of shadow and of black. `references/look-study.md` says how to use them. Its tests: `lookcheck.py selftest` (exact lines) and `selftest_look.py` (planted wrong looks), a minute |
| `stylekit/stylekit.py new NAME [FOLDER]`, `where KIT`, `measure KIT`, `show KIT`, `compare KIT KIT`, `check KIT`, `pack KIT PLUGIN` | A whole style as measured numbers: begins an empty kit, says which of the 14 steps comes next, reads its stills and clips, lays two styles side by side, packs a kit into a plugin of your own. Page: `styles/README.md` |
| `stylekit/stylekit.py still KIT PICTURE …`, `film KIT MOVIE [FIRST LAST] [--json OUT] [--meant ID "why"]`, `moments KIT LIST.csv` | The gate of a style. Ends with 1 when pictures or a film fall out of it, or when more than half of all numbers lie outside |
| `stylekit/bodyshare.py MOVIE`, `stylekit/mouth.py`, `stylekit/stills.py` | The rulers behind it, for any movie or picture: does a body move, only a face, only the camera or nothing; how mouths open and shut; line, edge, grain, colour, light |
| `stylekit/heads.py grid`, `store`, `ranges`, `check`, `stylekit/outlines.py` | Places in a face as shares of the head, read off a grid; widths, humps and corners of necks and arms. Yours against the real ones |
| `stylekit/votes.py page KIT`, `read KIT PICKS.json` | The client picks the stills that count: a page with three keys |
| `stylekit/handforms.py ranges KIT`, `check KIT`, `leave KIT`, `proof`, `stylekit/handproof.py`, `selftest_handform.py` | Hands in numbers: fingers against the back, how narrow they get, a comb, light on the knuckles, what is held and not touched. The ranges come from stills of the style (`KIT/bench/hands.json`, small grey maps) and lie in its `hands.json`. The gate `handform` (`gates/handform.py`) asks them of every hand that an own drawing names with `c.hand(...)`; the film names its style in `about.json`, `"style"`. `handproof.py` draws right and spoilt hands for the test |
| `stylekit/blind.py ab KIT ROUND OLD NEW [MORE ...]`, `cue`, `place`, `pair`, `exam` | Strangers judge yours among real frames in random order, all versions of a picture among the same ones: the difference and its error. A new judge sits an exam by himself, and when a quota is empty the next one takes over. Page: `styles/study-a-picture.md` |
| `selftest_pages.py [NAMES]` | Follows every link in the pages of the skill, counts words, and looks for paths and for names that must not be there |

`filmcheck.py` without words lists every option. A one-minute film takes 15 to 25 seconds for each command, a 20-minute film two to four minutes.

## The order for a new version

Before the fine drawings: `first`, scene by scene, from the rough print. What a first viewer does not understand is cheapest to change now.

1. `shots`, then `joins`. Open the sheet and look at every pair.
2. `pops`. Open the sheet. For each row say "meant" or "fault", with the frame number. Then `steps`, the same way: first the rows that say `is gone`, `is suddenly there` or `is the same drawing mirrored`, then the strongest others.
3. `sheet` for every gesture, with **every** frame or every second one, large (`w=640 cols=3`).
4. `drawings`, and read it with the form in `assets/templates/movement-reader.md`: one line for every shot, what moves, how it starts, how it ends.
   `slides` and `life` first: they show in one look who is pushed along, and who is a single drawing from the first frame to the last.
5. `blind` for every picture with hands in it. Give the folder to somebody who has not seen the film or your notes.
6. `flicker` and `holds`. On the finished print `focus` too, which `all` leaves out.
7. After joining: `same`, then `movie` with the numbers you wanted.
8. From the second version on: `changed`, old against new. Did somebody work on every shot it names? Then give exactly these shots to a last reader: `drawings NEW last.jpg only=changed.csv`.
   And `steps` with `old=` and the list of the version before: it shows only the places that are new. That is where a repair breaks something.
9. `screening.py`: the page for the client. Open it on a phone once.

## Examples (small test films, real answers)

Frames are `120`, `130-160` (last one included), `200-400/10` or `all`. More than 24 pictures go on several sheets: OUT-1.jpg, OUT-2.jpg.
`box=left,top,width,height` cuts out a close-up, in pixels of the film.

```
$ filmcheck.py all take-2.mp4 look
LOOK: the pictures and the form are in look. Open look.md and fill it in, table by table.
  4 shots, 3 cuts, 16 sheets. 4 of the 8 checks found something.
  Not among them, because it takes a minute for each minute of film and wants the finished print: filmcheck.py focus, a layer that turns soft for a moment.
This cannot tell: whether anything is wrong. It only makes sure that you look at every cut, every hand and every movement.
[ends with 1]
```

```
$ filmcheck.py sheet film.mp4 sheet.jpg 40-60/4 cols=6
OK: 6 pictures on sheet.jpg.
This cannot tell: anything between the frames shown. A hand can jump there.
[ends with 0]
```

```
$ filmcheck.py drawings walk.mp4 walk.jpg
OK: 21 drawings in 60 frames, on walk.jpg.
  Read it like a text. Number on the left: the frame on which the drawing appears; on the right: how many frames it stays, if it is 5 or more; red bar: a new shot.
This cannot tell: changes smaller than 1 per cent of the picture: a mouth in a wide shot, a blink. Take least=0.3 for those. A camera move gives a new picture every second frame.
[ends with 0]
```

```
$ filmcheck.py pops take-2.mp4 shots.csv pops.csv pops.jpg
LOOK: 1 place where something is there for a moment only. It is on pops.jpg: before, during, after.
  1. frame 60 (0:02.5), 1 frame, comes and goes, at x 480 y 270, strength 4202
This cannot tell: a fault from something meant. Blinks, sparks, lightning, impacts and shaking look the same to it. It misses things that vanish and stay away (that is what steps is for), lines thinner than about 5 pixels of a 1920 wide picture, and faults inside a fast zoom.
[ends with 1]
```

```
$ filmcheck.py steps scene-2.mp4 steps.csv steps.jpg
LOOK: 1 time something stood still, changed within one drawing, and stood still again. It is on steps.jpg: before and after.
  1. frame 66 (0:02.8), is gone, at x 457 y 250, strength 3833
This cannot tell: a fault from something meant. A glance, a lamp that goes on, a stamp and a cut inside a picture look the same to it. Ask at every pair: did somebody do this? It sees nothing while the camera moves or while something passes in front.
[ends with 1]
```

A long film goes in parts, several at once: `steps film.mp4 shots.csv a.csv a.jpg from=0 to=5000`, then `from=5000 to=10000`, and so on. The shot list has to be there first.

```
$ filmcheck.py shots film.mp4 shots.csv
OK: 4 shots in 168 frames, written to shots.csv.
First frames: 0, 40, 88, 130
This cannot tell: a dissolve, a wipe or a camera move that ends in another place from one long shot; and a cut between two nearly equal pictures. Correct the list by hand: columns first and stop are enough.
[ends with 0]
```

A list made by hand works everywhere too: a csv with the columns `first,stop`, where stop is the frame **after** the last one. A column `last` is understood as well.

```
$ filmcheck.py joins film.mp4 shots.csv joins.jpg
OK: 3 joins on joins.jpg. Left: last picture of a shot. Right: first picture of the next.
  light goes from 71% to 31% at 39 | 40, shot 1 to 2: meant?
  light goes from 31% to 55% at 87 | 88, shot 2 to 3: meant?
This cannot tell: whether people, doors and glasses are in the right place. Look at every pair and ask: same clothes, same side, same time of day?
[ends with 0]
```

```
$ filmcheck.py movie master.mp4 frames=168 loud=-16
LOOK: 3 things to look at in master.mp4.
  LOOK  sound ends 1.50 s before the picture
  LOOK  loudness -27.8 LUFS, -16 wanted (1 up or down is fine)
  LOOK  black for 1 frame, frames 100-100 (0:04.2): a hole in the film?
  ok    decodes to the end without errors
  ok    168 pictures, as wanted
  ok    every picture is shown equally long
  ok    24 pictures a second
  ok    size 640x360
  ok    picture code h264 yuv420p
  ok    colour tags: matrix bt709, primaries bt709, transfer bt709, range tv
  ok    highest peak -22.3 dBTP
  ok    no captions in the file
This cannot tell: whether the pictures are the right ones (use 'same'), whether sound and picture are in step, or how it looks and sounds. Watch it once.
[ends with 1]
```

```
$ filmcheck.py blind film.mp4 out/set-1 58 60 62
OK: 3 pictures, 1.jpg to 3.jpg, in out/set-1.
  the key is out/KEEP-AWAY-set-1.csv. The reader must not see it.
This cannot tell: whether a picture gives itself away: a title, a caption or a sign inside it. Open every picture once. The reader also sees the path of the folder; if it names the film or the question, copy the folder elsewhere. Ask the reader open questions, for example: whose hands are these?
[ends with 0]
```

```
$ filmcheck.py flicker wall.mp4
LOOK: 1 place where something flickers or trembles.
  trembling in shot 1 for about 3 s, worst in frames 24-47, box=427,107,187,160, strength 96
To see the first trembling place: filmcheck.py sheet wall.mp4 look.jpg 24-35 box=427,107,187,160
Busiest second: 0 big light changes; up to 6 (three flashes) counts as safe.
This cannot tell: whether a part is meant to be still. Rain, smoke, water, a talking mouth and hand-made line boil also tremble. It is no certified test for photosensitive viewers: red flashes and fine stripes are not measured.
[ends with 1]
```

```
$ filmcheck.py focus hall.mp4 focus.csv focus.jpg
LOOK: 1 part of the picture turns soft or sharp for a moment and back, although nothing moves there. On focus.jpg: before, during, after, twice as large as in the film.
  1. shot 1, softer for a moment, 2 times: frames 20-21, 44-47 (first at 0:00.8), box=0,0,300,360, its fine lines have 39% of their strength there
This cannot tell: a part that is soft or sharp all the time, one that changes slowly or stays changed, and one in which something moves or the light changes at the same moment. Thin rays, rain and sparks that are there for one drawing look to it like a part that turns sharp. Parts smaller than about 1% of the picture are left out; box= looks closer. Give it the print: a small copy that was squeezed hard turns soft like this by itself.
[ends with 1]
```

```
$ filmcheck.py accents voices.wav lines.csv
OK: 2 lines of speech.
  6-29: strongest 24, stressed 24  well well
  30-47: strongest 36, stressed 36  quite
This cannot tell: which word matters. The loudest word is often the one, but the meaning decides. Music and noise under the voices count as voice.
[ends with 0]
```

```
$ filmcheck.py holds scene-4.mp4
LOOK: 1 stretch of 2 s or more in which nothing moves, longest first.
  2.5 s: frames 50-110 (0:02.1)
168 different drawings in 228 frames.
This cannot tell: whether a hold is meant. A held pose under a line of speech can be right; a frozen picture is not. Movement smaller than about 8 pixels of a 1920 wide picture may count as still.
[ends with 1]
```

```
$ filmcheck.py same joined.mp4 reel-1.mp4 reel-2.mp4 reel-3.mp4
LOOK: 3 things do not fit.
  the film has 167 pictures, the parts have 168 together: 1 missing
  part 2 (reel-2.mp4) is in step until film frame 76, then the film is 1 picture early: something is missing there
  part 3 (reel-3.mp4) starts at film frame 119, but should start at 120
This cannot tell: two held pictures that changed places, or changes smaller than about 20 pixels of a 1920 wide picture. It does not listen to the sound.
[ends with 1]
```

```
$ filmcheck.py changed version-1.mp4 version-2.mp4 shots.csv changed.csv changed.jpg
LOOK: 1 of 4 shots looks different: 26 of 168 pictures. It is on changed.jpg: old and new.
  40-87: 26 pictures, 40 to 65, most at 40, x 454 y 240
This cannot tell: whether a change is better, and whether it was meant. Ask at every shot: did somebody work on it? If nobody did, a shared part has changed. It misses changes smaller than about 30 pixels of a 1920 wide picture, and it does not listen to the sound.
[ends with 1]
```
On our film the second and the third version differed in 119 of 365 shots. Those 119 went to four last readers, and nobody had to read the other 246 again.
If something was put in or taken out, both versions fit only up to that place. Behind it, give `offset=` (new number minus old number) and the part with `from=` and `to=`.

```
$ filmcheck.py pair film.mp4 take-2.mp4 pair.jpg 59-61
OK: 3 pairs on pair.jpg. A is above, B below.
  2 of them look the same in A and B: 59, 61
This cannot tell: which of the two is better. It only puts them next to each other.
[ends with 0]
```

The film machine, on a copy of its test film in which the sack stops too high in shot 04 and was forgotten in shot 08:

```
$ night/night.py check take
LOOK shot 04, picture 29 [hovers]: the sack ends 240 points above the table (y 1600 to 1760)
LOOK shot 08, picture 0 [gone]: the sack was there in the shots before. This picture shows the spot, and it is empty. Put the sack in, or say who left: "gone": ["sack"]
This cannot tell: whether a drawing is good, whether a story is clear, what a thing means, and faults inside one drawing. Look at the sheet.
[ends with 1]
```

## Two readers for a hand-in

```
$ reading.py lift.mp4 --out read --story who.txt
OK: 2 scenes for two readers in read. Hand out task-strip.txt and task-large.txt.
  lift-01: frames 0 to 77, large drawing 13, largest steps into 50 (13%), 24 (4%), 56 (3%)
  lift-02: frames 78 to 117, large drawing 98, largest steps into 80 (4%), 100 (4%), 116 (4%)
  lift: cuts at 78. If one of them is no cut but a jump of a figure, say where the cuts are with --shots
This cannot tell: whether anything is wrong. A movement without a jump can still be stiff: run filmcheck.py stiff as well. What lies between the pictures shown is seen by nobody.
[ends with 0]
```

- The per cent say how much of the picture is different after light and camera have been taken out. They only sort. A large step is not yet a fault: a blow is one too.
- A clip out of the middle of the film: `scene.mp4=2204`, or `--first 2204` for a single one. Then all numbers are frames of the film, and `--shots` may be the list of the whole film.
- `who.txt`: a line `lift: she calls the next patient` goes to that clip, `lift-02: he answers` to its second shot, all other lines to the top. A clip with several shots needs a line for each: our first reader was told about a woman and saw a man. Say who is who by what one sees.
- The reader sees the names of the files. If a clip is called `arm-repaired.mp4`, give it another name first.
- Reader 1 writes a line for every pair, with grade 0 when all is well. Leave these out when you count faults.

## Is that the wanted look?

```
$ lookcheck.py compare ours.png still1.png still2.png still3.png
ours.png against 3 reference picture(s)
                                             ours      references   in words
line, middle width (px)                       2.0     4.7 to   7.0   too thin
contour / inner line                         3.46    1.88 to  2.64   contour too heavy
ink, brightness                                10      31 to    36   blacker
nearly black, whole picture (%)               9.6     0.1 to   0.2   too much
what to change first: nearly black, whole picture (%): from 9.6 into the range 0.1 to 0.2
[some rows left out here]
```

- Here the two looks of the drawing kit are compared: `noir` as ours, `warm` as the stills.
- Put a box with the same material behind each name (`ours.png@590,160,300,400`), and light and shadow are compared too.

## The screening page

The client watches the film on it, stops anywhere, taps a word ("Hand", "Sound") or writes a line, and you get the note with its second, its shot and a full picture of that moment. Under the film lies a small picture of every shot, with a bright edge when it has been watched.

**For a film of this skill nobody has to call anything.** `night.py print` and `join` make the page in `FILM/out/screening`, and only the parts of the film that have changed are made again. The last line says how to show it:

| Who works with the client | Command | The way of a note |
|---|---|---|
| Claude | `cel screening calls FILM` | It prints the calls that publish the page as an artifact on claude.ai, in uploads below 60 MB, and the two things to declare. Each note comes to you at once as a message. `cel screening notes FILM "the message"` makes its picture and lets the line know of it |
| everybody else (Codex has no artifacts) | `cel screening desk FILM` | It prints an address that only this computer can open. Give it to the client and leave the command running in the background: it says each note at once and writes it into `out/screening/notes.json` |
| nobody: the page was sent as a folder | open `index.html` | The notes stay in the browser until the client presses "Save my notes". `notes`, `line round` and `line done` find the file in the folder for downloads by themselves |

```
$ cel screening notes bus
2 notes taken in from ~/Downloads/notes-the-last-stop.json. The file stays there
The last stop: 2 notes, 2 wait for an answer
nmy54l5s7qk  0:10.88  shot 102, picture 93 of it  [new]  Hand: the thumb is on the wrong side
    it shows: Ben, to the belt, and the road that runs out into the fields. The watch, he speaks, he looks up. Ben: "The last bus was yesterday."
    picture: bus/out/screening/notes/nmy54l5s7qk.jpg
[the second note is left out here; ends with 1: somebody waits]

$ cel screening answer bus nmy54l5s7qk done "the hand is drawn anew"
OK nmy54l5s7qk is "done" now. 1 note still waits for an answer. The page on this computer shows it.
[ends with 0]
```

- **A note is a fault until it has an answer.** The gate `notes` keeps `line done` from saying OK, and the word that was tapped decides who gets the order: a hand goes to the drawer, a sound to the sound maker. Once the shot is changed the note waits for the print (it never holds up a print), and once that is there the line asks you to look and to answer. `read` and `work` tell the client where you are. `done` and `meant` close the note and want a sentence, because the client reads it on the page. No verdict and no waiver talks a note away.
- In a new version a note goes with its shot, also when the shots have other numbers. What the client has watched stays marked, and a shot that was drawn anew is open again and says "New".
- What stands on the page of a film: `about.json`, `"screening": {"line": "...", "changes": [...], "unsure": [...]}`, in the form of `../assets/screening/example.json`. `"screening": "no, and why"`: no page.

**Any other finished film:** copy the example, write your own words into it, then:

```
$ screening.py film.mp4 page ferry.json limit=2 height=360
  film-5dde7132.mp4: frames 0-478, 20.0 s, 0.7 MB
  film-b68626b3.mp4: frames 479-959, 20.1 s, 0.7 MB
  film-49bf9bd1.mp4: frames 960-1438, 20.0 s, 0.7 MB
OK: page/index.html with film parts: 3, shots: 4, chapters: 3, captions: 0, changes: 2, open questions: 1.
Note: there are no captions.
This cannot tell: whether the page works on the viewer's phone. Open it there once, play, jump to a shot, write a note.
Show it. Claude: ... calls page     Everybody else: ... desk page
[ends with 0]
```

- Times are seconds (`83.5`), minutes (`"1:23.5"`) or frames (`"f2004"`). `limit=` is the largest size of one movie part in MB. Parts begin where a scene begins and the sound is quiet, if that is possible.
- `shots=` is a film folder, or a csv or json with second, name and what one sees. Without it the shots come from the film folder in which the master lies, or else the cuts are found.
- Captions come from `captions=FILE.srt` (`captions.py` writes it), or else from the master. Chapters come from `chapters=FILE.csv` (columns `at,name`), or else from the JSON, the storyboards or the master. Only the words changed? Add `page=only`.
- `colours`, `texts` and `kinds` (the words for one tap) change the look and every word, for another language too. The names of the texts are at the top of `screening.py`.
- The page asks for nothing from outside. Publish only what `calls` names: `notes.json`, `notes.js`, `made.json` and the folder `notes` are for this computer.
- Its test runs the page in Apple's engine or in Chrome, with all three ways of a note: `selftest_screening.py`, a minute and a half. "Full screen" and a real phone it cannot try.

## What a pass does not prove

**No tool here knows what is drawn.** None of them can see a third arm, a hand without an owner, a wrong face, or a door on the wrong side, if it stays for more than a moment. Only a pair of eyes finds that.

| Command | An `OK` does not mean |
|---|---|
| `sheet` | that the frames in between are good |
| `pops` | that nothing jumps. It misses what vanishes **and stays away**, thin lines, and faults inside a fast zoom |
| `steps` | that nothing vanishes. It is blind while the camera moves or something passes in front, and it does not see what vanishes at a cut. `mirrored` can be chance, or a head that turns properly |
| `slides` | that everybody walks. It is blind while the camera moves, and a figure that bobs a little while it slides escapes it |
| `life` | It never judges. A grey person may be asleep, and one with a coloured eye may still be a puppet |
| `all` | It never says `OK`. It has judged nothing; the empty form is the work that is left |
| `shots` | that there are no dissolves or wipes, or cuts between two nearly equal pictures |
| `joins` | that the two pictures fit together. It measures light and sameness only |
| `movie` | that these are the right pictures, that lips and sound agree, or that it is good |
| `same` | that the sound is right. It does not listen |
| `changed` | that nothing was made worse where it says nothing. It misses a changed finger, and everything in the sound |
| `blind` | that the pictures give nothing away. A title or a sign inside a picture stays there |
| `flicker` | that the film is safe for viewers with epilepsy. It is no certified test. While the camera moves it does not look for trembling lines, and it says for how many seconds |
| `focus` | that the picture is sharp. It is silent about what is soft from the first picture to the last, what turns soft and stays so, and a part in which something moves or the light changes at the same moment. In a small copy that was squeezed hard it finds places that are not in the print, and thin rays or sparks look to it like a part that turns sharp |
| `holds` | that the movement is good, only that there is some |
| `accents` | that the loudest word is the one that matters. Read the line. Music under the voices spoils it |
| `aftermix.py` | how any of it sounds. It knows how far a word stands over the music, not whether one hears the music go down and come back |
| `reading.py` | that anything has been read. It judges nothing. It drops what it takes for a cut, and it cannot show a slow glide as a step |
| `reading.py critics` | that a finding is true, or that a scene without findings is good. It counts words when it puts equal findings together: two of them can still be the same fault |
| `night.py check` | that a drawing is good or a story clear. It knows sizes and places, not what a thing means |
| `night.py gate` | that a hand is right or a person alive. It measures the face and the side of a thumb, if the drawing names it |
| `lookcheck.py` | anatomy, expression, whether a shape is dull. Dark cloth can count as line, enlarged stills read too thick |
| `selftest.py` | that every fault in a real film is found; only one plain fault of each kind |

**And a `LOOK` does not mean there is a fault.** Measured on a finished one-minute film without known faults: `pops` listed 7 places and `flicker` 5, all of them meant (a fast pencil, a shaking clock, a patting hand).
In a 20-minute film full of talk, `pops` listed 220 places. We looked at the 24 strongest: nearly all were mouths, blinks, sparkles and camera flashes, and one was a fist that jerks up for a single frame. So read the sheet, not the whole list.
In the same film `flicker` found a lightning scene with 12 big light changes in one second. That one is real, and unsafe for some viewers.
`focus` named 17 soft moments in two shots of a cartoon, all real: a background that lost its fine lines for two to six pictures whenever it came to rest. A reader had passed both shots, and `pops` and `flicker` did not name the place. After the repair it named one moment in the whole film of 8,006 pictures: thin rays round a blow, meant.
`steps` is the greediest of all: 1,567 places in 21 minutes. We looked at the 350 strongest, before and after next to each other, 20 pairs on a sheet. 348 were meant. Two were real, and nobody had seen them, although about 8,300 large pictures of that film had been read before: the last drawing of a walk was missing, and a hand went from a gesture to the hip without a drawing in between.
When a new version of that film was ready we did not read its 1,630 places again. We compared its list with the one of the version before (`old=`): 39 places were new, and one of them was a fault that a repair had caused.
14 places carried the words `is the same drawing mirrored`. In 4 of them a whole body flipped over while the head turned, and no reader had noticed. The other 10 were proper turns by way of the front, or chance.
`slides` named 68 things in the same film: fence posts, clouds, a ship, lights that run along a sign. One was real: a man who sits down like a lift.
We then planted 7 faults in the one-minute film. `pops` put 6 of them among its first 7 places: a wrong patch, a missing half of a figure, a hand on a wall, an older drawing, two small blobs. It missed a thin line that was there for one frame. In another copy we planted a trembling patch of wall, light that jumps by a twentieth, and four dark flashes in a second; `flicker` found all three.

## Traps

- **Do not report a `LOOK` as a fault, or an `OK` as "checked".** Open the sheet, look, and say what you saw at which frame.
- Never say "no pops" when the answer was `CANNOT RUN`.
- Frame numbers of a folder that starts at 1 are one higher than those of the movie made from it. Use `offset=1` in `pair`.
- `stop` in a shot list is the first frame of the next shot, not the last one of this shot.
- `strength` only sorts the list. It is no measure of how bad something is, and cannot be compared between two films.
- A sheet with one picture a second shows whether a scene is right. It never shows whether a movement is right.
- The person who drew it cannot do the blind reading, and neither can anybody who has read the key.
