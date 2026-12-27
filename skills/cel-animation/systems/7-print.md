# 7 Print and hand over

**Guarantees:** what was checked is what is delivered, and the report is true. **Form:** the list of approvals and the report. **Programs:** `night.py print`, `filmcheck.py`, `reading.py`.

## The order

1. `night.py sheet FILM`: the film as one picture for each shot. Read it like a comic.
2. `night.py check FILM`: at most five unusual questions first, the rest one line for each kind, and one sheet with all of them (`out/questions.jpg`). None may stay without an answer. Repair it, or write the reason into `meant` in the storyboard.
3. **The swarm.** `swarm.py film FILM`, then `run`, then `judge`: every arm, hand and neck of every person is looked at by small checkers who did not draw them. It says first what that costs; level and limit stand in `about.json`. A `FAULT` is drawn anew from a true pose, never mended. Again after every redraw: only what has changed is asked. `references/joint-swarm.md`.
4. `night.py print FILM` (1920 x 1080; `cel mode FILM sketch` prints 960 wide): only shots that have changed are made anew, and it says why each one is old (`--why` says only that). Two at once if the computer has room: `--hands 2`. The whole film is not printed or joined while film.json is older than a storyboard, a strip is out of date or a gate of the studio line stands on FAULT; `--anyway "why"` goes on, and the reason stands in the report. The version you hand over: `--final`, then no old strip and no grey stand-in gets in. Your own mix: `--sound FILE.wav`.
5. Look at the **printed file**, not at the preview: `filmcheck.py all OUT/film.mp4` runs every test but one, measures every movement, makes the sheets and the form. That one takes a minute for each minute of film: `filmcheck.py focus`, a layer that turns soft for a moment. Flashes that harm people with epilepsy, light that pumps and the numbers of a studio are in it. **Where** it lies says `line.py round FILM free station=scene`: the shots that stand still, the cuts to nearly the same picture, a picture that belongs to another shot, each with its picture. It audits any film: a folder with `about.json`, `{"movie": "film.mp4"}`.
6. Two readers of different make, with different pictures (below).
7. Repair at the source (board, chart, cast, place), never on top of the picture. Print again. Compare the two versions: `filmcheck.py changed`.
8. Hand over. A better version overnight, in a copy: `references/modes.md`.

## A tool that says OK has not looked

Nearly every fault of our films was found in a picture, none in a program. So for every hand-in, look yourself, large:

| Picture | Ask |
|---|---|
| Sheet of all shots | Is it one film? Does every cut show a new picture? |
| First and last picture of every cut, side by side (`join` makes it: `out/TITLE_1920-cuts.jpg`) | What was left behind? Who jumped? |
| Every hand and face, enlarged | the five questions for hands (page 3); both eyes |
| Strip of every movement, in its order, never one drawing alone | which part is ahead? where is the weight? Did an arm change from before the body to behind it between two good drawings? |
| Both sides of a join that nobody should see (the picture goes on) | do beams, clouds or grain jump? Give the second shot the same start number |
| Last held drawing and first new one, mouth shut | the same size? (ours was 5 percent larger) the same collar, hair, colour? |

## Readers

Whoever made it no longer sees it. "Better than before" passes nothing.

- **The stranger** gets the pictures and no explanation, and tells what happens (`filmcheck.py first`). What the stranger gets wrong is your list of work.
- **Two critics** of different make: one gets nine small pictures, one gets one large picture at a time. Two of the same model overlook the same things. One reader finds a little more than half.
- Ask narrow questions with a form (whose hand? what is ahead?). "Is it good?" gets "yes".
- `reading.py` makes pages and pictures. `critics.py` knows several makers and a budget. Nobody else around? Read it again yourself an hour later from the pictures alone, and say so in the report.

`references/judging.md` before you accept the first drawing. `references/critics.md` for what each kind of reader can see.

## Show early

Ten finished seconds in the first hour. Then the sheets of the people, for the client's yes. Then the film with rough movements, all of it. Then the finished one. After every whole print the client's page lies in `out/screening`: Claude publishes it (`cel screening calls FILM`), everybody else opens it with `cel screening desk FILM`. A note there is a fault until `cel screening answer` has closed it.

## The computer

A printed picture of 1080p takes 3 to 5 MB. Print short pieces, turn them into film, delete the pictures. With helpers, everything that draws or prints waits in one queue: `scripts/wait_turn.py PROGRAM ...`. Without it 25 programs once shared 8 cores, and each took four times as long. A film of five minutes needs about 2 GB of free room and less than 1 GB of memory. The print waits by itself while there is too little, and goes on when there is room (`scripts/night/Night.md`, "A long print"). Never touch the jobs of others.

## The report

`assets/templates/report.md`: where to watch it; what is new; what was checked, and how; what is not good yet, with time; **what nobody has watched or heard**; what it cost. No test is claimed that did not run on the final file.

Longer: `references/printing.md` (joining, colour tags, phone), `references/checking.md` (every test and what it overlooks), `references/one-night.md` and `references/team.md` (many shots with helpers).
